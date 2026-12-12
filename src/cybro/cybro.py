"""Asynchronous Python client for Cybro scgi server."""

from __future__ import annotations

import asyncio
import functools
import json
import random
import socket
from collections.abc import AsyncIterator
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Iterator
from itertools import islice
from typing import Any
from typing import ParamSpec
from typing import TypeVar
from typing import cast
from urllib.parse import quote
from xml.parsers.expat import ExpatError

import aiohttp
import xmltodict
from yarl import URL

from .exceptions import CybroConnectionError
from .exceptions import CybroConnectionTimeoutError
from .exceptions import CybroEmptyResponseError
from .exceptions import CybroError
from .models import Device
from .models import VarType

VAR_CHUNK_SIZE: int = 25

RETRY_ATTEMPTS: int = 3

_P = ParamSpec("_P")
_R = TypeVar("_R")

# error and state variables of the HIQ-controller program, read by update()
_HIQ_TAGS: tuple[str, ...] = (
    *(f"lc{i:02}_general_error" for i in range(8)),
    *(f"ld{i:02}_general_error" for i in range(10)),
    *(f"ld{i:02}_rgb_mode" for i in range(10)),
    *(f"ld{i:02}_rgb_mode_2" for i in range(10)),
    *(f"bc{i:02}_general_error" for i in range(6)),
    *(f"sc{i:02}_general_error" for i in range(4)),
    *(
        f"th{i:02}_{name}"
        for name in ("general_error", "window_enable", "fan_limit", "demand_enable")
        for i in range(10)
    ),
    *(f"fc{i:02}_general_error" for i in range(6)),
    "power_meter_error",
    "outdoor_temperature_enable",
    "wall_temperature_enable",
    "water_temperature_enable",
    "auxilary_temperature_enable",
    "hvac_mode",
)


def _retry_wait(attempt: int) -> float:
    """Return the seconds to wait after a failed attempt (1, 2, ...).

    Exponential with full jitter: a random time up to 1 s, then up to 2 s.
    """
    return random.uniform(0, 2 ** (attempt - 1))  # noqa: S311 - not for security


def _is_retryable(err: Exception) -> bool:
    """Return whether a failed request is worth retrying.

    Connection errors, timeouts and server errors (HTTP 5xx) may be temporary.
    Client errors (HTTP 4xx) will fail again.

    Args:
        err: The exception raised by the request.

    Returns:
        True if the request should be retried.
    """
    if isinstance(err, CybroConnectionError):
        return True
    status = err.args[0] if err.args else None
    return isinstance(status, int) and status >= 500


def _retry(
    exception: type[Exception],
    retryable: Callable[[Exception], bool] = lambda _err: True,
) -> Callable[[Callable[_P, Awaitable[_R]]], Callable[_P, Awaitable[_R]]]:
    """Retry a coroutine function up to RETRY_ATTEMPTS times.

    Args:
        exception: The exception that causes a retry.
        retryable: Returns False for an exception that will fail again.

    Returns:
        The decorator.
    """

    def decorator(func: Callable[_P, Awaitable[_R]]) -> Callable[_P, Awaitable[_R]]:
        @functools.wraps(func)
        async def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
            attempt = 1
            while True:
                try:
                    return await func(*args, **kwargs)
                except exception as err:
                    if attempt >= RETRY_ATTEMPTS or not retryable(err):
                        raise
                await asyncio.sleep(_retry_wait(attempt))
                attempt += 1

        return wrapper

    return decorator


class Cybro:
    """Main class for handling connections with Cybro scgi server."""

    host: str
    port: int = 4000
    nad: int = 0
    path: str = ""
    request_timeout: float = 8.0
    session: aiohttp.client.ClientSession | None = None

    _device: Device | None = None
    _close_session: bool = False
    _var_chunk_size = VAR_CHUNK_SIZE  # variables per request

    def __init__(
        self,
        host_str: str,
        port: int = 4000,
        nad: int = 0,
        session: aiohttp.client.ClientSession | None = None,
    ) -> None:
        """Define a new Cybro scgi server session.

        Args:
            host_str: Cybro scgi server connection string, e.g. "192.168.1.10",
                "192.168.1.10:4000" or "http://192.168.1.10:4000/scgi"
            port: Cybro scgi server port, if host_str has none (Default: 4000)
            nad: Cybro PLC NAD (Network address)
            session: optional aiohttp session; it is not closed by disconnect()
        """
        url = _parse_host(host_str)
        self.host = url.host or ""  # none: the first request raises ValueError
        self.path = url.raw_path  # percent-escapes as given, e.g. %2F
        self.port = url.explicit_port or port
        self.nad = nad
        if session is not None:
            self.session = session

    async def disconnect(self) -> None:
        """Close the session, if it was created by this object."""
        if self.session is not None and self._close_session:
            await self.session.close()
            self.session = None
            self._close_session = False

    @_retry(CybroError, _is_retryable)
    async def request(
        self,
        data: dict[str, Any] | str | None = None,
    ) -> Any:
        """Handle a request to a scgi server.

        A generic method for sending/handling HTTP requests done against
        the scgi server. Connection errors, timeouts and server errors (HTTP 5xx)
        are retried up to three times.

        Args:
            data: string / Dictionary of data to send to the scgi server.

        Returns:
            A Python dictionary with the response from the scgi server.

        Raises:
            CybroConnectionError: An error occurred while communicating with
                the scgi server.
            CybroConnectionTimeoutError: A timeout occurred while communicating
                with the scgi server.
            CybroError: Received an unexpected response from Cybro scgi server.
        """
        base_url = URL.build(scheme="http", host=self.host, port=self.port).with_path(
            self.path, encoded=True
        )
        url = URL(f"{base_url}?{_build_query(data)}", encoded=True)

        headers = {
            "Accept": "text/plain, */*",
        }

        if self.session is None:
            self.session = aiohttp.client.ClientSession()
            self._close_session = True

        try:
            async with (
                asyncio.timeout(self.request_timeout),
                self.session.get(
                    url=url,
                    allow_redirects=False,
                    ssl=False,
                    headers=headers,
                ) as response,
            ):
                if 400 <= response.status < 600:
                    contents = await response.read()
                    if response.content_type == "application/json":
                        raise CybroError(
                            response.status, json.loads(contents.decode("utf8"))
                        )
                    raise CybroError(
                        response.status, {"message": contents.decode("utf8")}
                    )
                text = await response.text()

        except TimeoutError as exception:
            raise CybroConnectionTimeoutError(
                f"Timeout occurred while connecting to server at {self.host}:{self.port}"
            ) from exception
        except (aiohttp.ClientError, socket.gaierror) as exception:
            raise CybroConnectionError(
                f"Error occurred while communicating with server at {self.host}:{self.port}"
            ) from exception

        try:
            response_data = xmltodict.parse(text)
        except (ExpatError, ValueError) as exception:  # ValueError: an entity
            raise CybroError(
                f"Server at {self.host}:{self.port} returned invalid XML"
            ) from exception
        return response_data.get("data")

    @_retry(CybroEmptyResponseError)
    async def update(
        self, full_update: bool = False, plc_nad: int = 0, device_type: int = 0
    ) -> Device:
        """Get all variables in a single call.

        This method updates all variable information with a single call.

        Args:
            full_update: Force a full update from the device Device.
            plc_nad: Address of the PLC to use if the client has none yet. Read
                on a full update only (the first call or full_update=True), and
                ignored once the client has a NAD.
            device_type: 0 = undefined / generic PLC, 1 = HIQ-controller

        Returns:
            Cybro Device data.

        Raises:
            CybroEmptyResponseError: The Cybro scgi server returned an empty response.
        """
        if self._device is None or full_update:
            # read all relevant server vars
            _vars: dict[str, str] = {
                "sys.server_uptime": "",
                "sys.scgi_request_count": "",
                "sys.push_port_status": "",
                "sys.push_count": "",
                "sys.push_ack_errors": "",
                "sys.push_list_count": "",
                "sys.cache_request": "",
                "sys.cache_valid": "",
                "sys.server_version": "",
                "sys.udp_rx_count": "",
                "sys.udp_tx_count": "",
                "sys.nad_list": "",
            }
            if plc_nad != 0 and self.nad == 0:
                self.nad = plc_nad
            if self.nad != 0:
                # read also specific plc variables
                _controller = "c" + str(self.nad) + "."
                _vars[_controller + "sys.ip_port"] = ""
                _vars[_controller + "sys.timestamp"] = ""
                _vars[_controller + "sys.plc_status"] = ""
                _vars[_controller + "sys.response_time"] = ""
                _vars[_controller + "sys.bytes_transferred"] = ""
                _vars[_controller + "sys.com_error_count"] = ""
                _vars[_controller + "sys.alc_file"] = ""
                _vars[_controller + "sys.variables"] = ""
                # read / prepare specific vars for HIQ-controller
                if device_type == 1:
                    _vars = _add_hiq_tags(_vars, _controller)

            # Update system info in chunks, combined into one "var" list
            _data = []
            async for data in self._request_chunks(_vars, "full update"):
                _data.extend(data["var"])
            if self._device is None:
                self._device = Device({"var": _data}, plc_nad=self.nad)
            else:
                self._device.update_from_dict({"var": _data}, plc_nad=self.nad)
            action = "full update"
        else:
            action = "user update"

        async for data in self._request_chunks(self._device.user_vars, action):
            self._device.update_user_var_from_dict(data=data)

        return self._device

    async def _request_chunks(
        self, variables: dict[str, str], action: str
    ) -> AsyncIterator[Any]:
        """Request variables in chunks, yield the response of each chunk.

        Raises:
            CybroEmptyResponseError: The scgi server returned an empty response.
        """
        for chunk in _get_chunk(variables, self._var_chunk_size):
            if not (data := await self.request(data=chunk)):
                raise CybroEmptyResponseError(
                    f"Cybro scgi server at {self.host}:{self.port} returned an empty"
                    f" response on {action}"
                )
            yield data

    async def write_var(
        self, name: str, value: str, var_type: VarType = VarType.STR
    ) -> str | int | float | bool:
        """Write a single variable to scgi server."""
        device = self._get_device()
        data = await self.request(data={name: value})
        return device.update_var(data, var_type=var_type)

    @_retry(CybroEmptyResponseError)
    async def read_var(
        self, name: str, var_type: VarType = VarType.STR
    ) -> str | int | float | bool:
        """Read a single variable from scgi server."""
        device = self._get_device()
        if not (data := await self.request(data=name)):
            raise CybroEmptyResponseError(
                f"Cybro scgi server at {self.host}:{self.port} returned an empty"
                f" response on read of {name}"
            )
        return device.update_var(data, var_type=var_type)

    async def read_var_int(
        self,
        name: str,
    ) -> int | str:
        """Read a single variable from scgi server as int ("?" if unreadable)."""
        return cast("int | str", await self.read_var(name, VarType.INT))

    async def read_var_float(
        self,
        name: str,
    ) -> float | str:
        """Read a single variable from scgi server as float ("?" if unreadable)."""
        return cast("float | str", await self.read_var(name, VarType.FLOAT))

    async def read_var_bool(
        self,
        name: str,
    ) -> bool | str:
        """Read a single variable from scgi server as bool ("?" if unreadable)."""
        return cast("bool | str", await self.read_var(name, VarType.BOOL))

    def add_var(self, name: str, allow_all: bool = False) -> None:
        """Add a variable into update buffer.

        name: Variable name to read eg: c1000.scan_time
        allow_all: Optionally allow to add also non existing variables
        """
        self._get_device().add_var(name, allow_all=allow_all)

    def remove_var(self, name: str) -> None:
        """Remove a variable from update buffer."""
        self._get_device().remove_var(name)

    def _get_device(self) -> Device:
        """Return the device data read by update().

        Returns:
            The Cybro Device data.

        Raises:
            CybroError: update() has not been called yet.
        """
        if self._device is None:
            raise CybroError("No data from the scgi server yet, call update() first")
        return self._device

    async def __aenter__(self) -> Cybro:
        """Async enter.

        Returns:
            The Cybro object.
        """
        return self

    async def __aexit__(self, *_exc_info: object) -> None:
        """Async exit, closes the session if it was created by this object.

        Args:
            _exc_info: Exec type.
        """
        await self.disconnect()


def _parse_host(host_str: str) -> URL:
    """Parse a host string, e.g. "192.168.1.10:4000/scgi", into a URL.

    A bare IPv6 address ("fe80::1", "fe80::1/scgi") has no port and is put in
    brackets first; with a port it has to be given in brackets ("[fe80::1]:4001").
    """
    # only a "//" with no "/" before it starts the authority; one in the path doesn't
    start = host_str.find("//")
    if start != -1 and "/" not in host_str[:start]:
        prefix, rest = host_str[: start + 2], host_str[start + 2 :]
    else:
        prefix, rest = "//", host_str
    authority, slash, path = rest.partition("/")
    userinfo, at, hostport = authority.rpartition("@")
    if hostport.count(":") > 1 and not hostport.startswith("["):
        hostport = f"[{hostport}]"
    return URL(f"{prefix}{userinfo}{at}{hostport}{slash}{path}")


def _build_query(data: dict[str, Any] | str | None) -> str:
    """Build the query string for a scgi server request.

    The scgi server does not decode variable names, so "[" and "]" of array
    elements (e.g. c1000.dummy_int[28]) must be sent as they are. Variables to
    read are sent without "=", variables to write as "name=value".

    Args:
        data: A query string, or a dictionary of variable names and values
            ("" to read).

    Returns:
        The encoded query string.
    """
    if not data:
        return ""
    if isinstance(data, str):  # a ready query string, e.g. "c1000.a&c1000.b=1"
        return quote(data, safe=".[]=&")
    parts = []
    for name, value in data.items():
        part = quote(name, safe=".[]")
        if value != "":
            part += "=" + quote(str(value), safe="")
        parts.append(part)
    return "&".join(parts)


def _get_chunk(data: dict[str, str], chunk_size: int) -> Iterator[dict[str, str]]:
    """Split dictionary into smaller chunks."""
    data_it = iter(data)
    for _ in range(0, len(data), chunk_size):
        yield {k: data[k] for k in islice(data_it, chunk_size)}


def _add_hiq_tags(
    variables: dict[str, str], controller: str = "c10000."
) -> dict[str, str]:
    """Adds controller specific general error tags.

    Args:
        variables: current list of variables to add to it
        controller: controller prefix (Default: c10000.)

    Returns:
        An updated dictionary of variables that includes HIQ controller specific variables.
    """
    for name in _HIQ_TAGS:
        variables[controller + name] = ""
    return variables

"""Tests for `cybro.Cybro`."""

import unittest
from typing import Any
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from src.cybro import __all__ as cybro_all
from src.cybro.cybro import Cybro
from src.cybro.cybro import _add_hiq_tags
from src.cybro.cybro import _get_chunk
from src.cybro.exceptions import CybroEmptyResponseError
from src.cybro.exceptions import CybroError
from src.cybro.exceptions import CybroPlcNotFoundError
from src.cybro.models import Device
from src.cybro.models import PlcInfo
from src.cybro.models import ServerInfo
from src.cybro.models import Var
from src.cybro.models import VarType


def var_dict() -> dict[str, str]:
    """Return variable values as dictionary."""
    _vars: dict[str, Any] = {
        "sys.server_uptime": "00 days, 01:02:03",
        "sys.scgi_request_count": 23,
        "sys.push_port_status": "inactive",
        "sys.push_count": 13,
        "sys.push_ack_errors": 14,
        "sys.push_list_count": 2,
        "sys.cache_request": 1,
        "sys.cache_valid": 2,
        "sys.server_version": "3.2.6",
        "sys.udp_rx_count": 123,
        "sys.udp_tx_count": 234,
        "sys.nad_list": {"item": [123, 1000]},
        "c1000.sys.ip_port": "127.0.0.1:8442",
        "c1000.sys.timestamp": "2022-08-20 15:52:46",
        "c1000.sys.plc_status": "ok",
        "c1000.sys.response_time": 3,
        "c1000.sys.bytes_transferred": 200,
        "c1000.sys.com_error_count": 22,
        "c1000.sys.alc_file": ";CPU CyBro-2 10000 \n;Addr Id    Array Offset Size Scope  Type  Name                             \n0050  00000 1     0      1    global bit   lc00_general_error               Combined system error (timeout or program error), module is not operational.\n0070  00000 1     0      1    global bit   lc01_general_error               Combined system error (timeout or program error), module is not operational.\n0090  00000 1     0      1    global bit   lc02_general_error               Combined system error (timeout or program error), module is not operational.\n00B0  00000 1     0      1    global bit   lc03_general_error               Combined system error (timeout or program error), module is not operational.\n00D0  00000 1     0      1    global bit   lc04_general_error               Combined system error (timeout or program error), module is not operational.\n00F0  00000 1     0      1    global bit   lc05_general_error               Combined system error (timeout or program error), module is not operational.\n0110  00000 1     0      1    global bit   lc06_general_error               Combined system error (timeout or program error), module is not operational.\n0130  00000 1     0      1    global bit   lc07_general_error               Combined system error (timeout or program error), module is not operational.\n0150  00000 1     0      1    global bit   ld00_general_error               Combined system error (timeout or program error), module is not operational.\n0170  00000 1     0      1    global bit   ld01_general_error               Combined system error (timeout or program error), module is not operational.\n0190  00000 1     0      1    global bit   ld02_general_error               Combined system error (timeout or program error), module is not operational.\n01B0  00000 1     0      1    global bit   ld03_general_error               Combined system error (timeout or program error), module is not operational.\n01D0  00000 1     0      1    global bit   bc00_general_error               Combined system error (timeout or program error), module is not operational.\n01F0  00000 1     0      1    global bit   bc01_general_error               Combined system error (timeout or program error), module is not operational.\n0210  00000 1     0      1    global bit   bc02_general_error               Combined system error (timeout or program error), module is not operational.",
    }
    return _vars


def api_resp() -> dict:
    """Return a full response."""
    _dict = var_dict()
    _all1 = {
        "var": [
            {"name": k, "value": v, "description": "Desc."} for k, v in _dict.items()
        ]
    }
    return _all1


def var_vars() -> dict[str, Var]:
    """Return variable values as Var structure."""
    _dict = var_dict()
    _vars = {k: Var(k, v, "Desc.") for k, v in _dict.items()}
    return _vars


class TestCybro(IsolatedAsyncioTestCase):
    """Test class."""

    def test_server_info_from_dict(self) -> None:
        """Check for ServerInfo.from_dict()."""
        server_info = ServerInfo.from_dict(var_dict())
        self.assertEqual(server_info.server_uptime, "00 days, 01:02:03")
        self.assertEqual(server_info.scgi_request_count, 23)
        self.assertEqual(server_info.push_port_status, "inactive")
        self.assertEqual(server_info.push_count, 13)
        self.assertEqual(server_info.push_ack_errors, 14)
        self.assertEqual(server_info.push_list_count, 2)
        self.assertEqual(server_info.cache_request, 1)
        self.assertEqual(server_info.cache_valid, 2)
        self.assertEqual(server_info.server_version, "3.2.6")
        self.assertEqual(server_info.udp_rx_count, 123)
        self.assertEqual(server_info.udp_tx_count, 234)
        self.assertEqual(server_info.nad_list, [123, 1000])
        self.assertEqual(server_info.push_list, "")
        self.assertEqual(server_info.datalogger_list, "")
        self.assertEqual(server_info.push_list, "")

    def test_server_info_from_vars(self) -> None:
        """Check for ServerInfo.from_vars()."""
        server_info = ServerInfo.from_vars(var_vars())
        self.assertEqual(server_info.server_uptime, "00 days, 01:02:03")
        self.assertEqual(server_info.scgi_request_count, 23)
        self.assertEqual(server_info.push_port_status, "inactive")
        self.assertEqual(server_info.push_count, 13)
        self.assertEqual(server_info.push_ack_errors, 14)
        self.assertEqual(server_info.push_list_count, 2)
        self.assertEqual(server_info.cache_request, 1)
        self.assertEqual(server_info.cache_valid, 2)
        self.assertEqual(server_info.server_version, "3.2.6")
        self.assertEqual(server_info.udp_rx_count, 123)
        self.assertEqual(server_info.udp_tx_count, 234)
        self.assertEqual(server_info.nad_list, [123, 1000])
        self.assertEqual(server_info.push_list, "")
        self.assertEqual(server_info.datalogger_list, "")
        self.assertEqual(server_info.push_list, "")

    def test_server_info_from_dict_exception(self) -> None:
        """Check for ServerInfo.from_vars()."""
        self.assertRaises(
            CybroError,
            ServerInfo.from_dict,
            {},
        )

    def test_server_info_from_vars_exception(self) -> None:
        """Check for ServerInfo.from_vars()."""
        self.assertRaises(
            CybroError,
            ServerInfo.from_vars,
            {},
        )

    def test_plc_info_from_dict(self) -> None:
        """Check for PlcInfo.from_dict()."""
        plc_info = PlcInfo.from_dict(var_dict(), 1000)
        self.assertEqual(plc_info.ip_port, "127.0.0.1:8442")
        self.assertEqual(plc_info.timestamp, "2022-08-20 15:52:46")
        self.assertEqual(plc_info.plc_status, "ok")
        self.assertEqual(plc_info.response_time, 3)
        self.assertEqual(plc_info.bytes_transferred, 200)
        self.assertEqual(plc_info.com_error_count, 22)

    def test_plc_info_from_vars(self) -> None:
        """Check for PlcInfo.from_vars()."""
        plc_info = PlcInfo.from_vars(var_vars(), 1000)
        self.assertEqual(plc_info.ip_port, "127.0.0.1:8442")
        self.assertEqual(plc_info.timestamp, "2022-08-20 15:52:46")
        self.assertEqual(plc_info.plc_status, "ok")
        self.assertEqual(plc_info.response_time, 3)
        self.assertEqual(plc_info.bytes_transferred, 200)
        self.assertEqual(plc_info.com_error_count, 22)

    def test_plc_info_from_dict_exception(self) -> None:
        """Check for ServerInfo.from_dict()."""
        self.assertRaises(CybroPlcNotFoundError, PlcInfo.from_dict, {}, 1)

    def test_plc_info_from_vars_exception(self) -> None:
        """Check for ServerInfo.from_vars()."""
        self.assertRaises(CybroPlcNotFoundError, PlcInfo.from_vars, var_vars(), 1)

    def test_plc_info_parse_alc_file(self) -> None:
        """Check for parsing of alc-file."""
        plc_info = PlcInfo.from_vars(var_vars(), 1000)
        res = plc_info.parse_alc_file()
        self.assertCountEqual(res, plc_info.plc_vars)

    def test_plc_info_parse_alc_file_empty(self) -> None:
        """Check for parsing of alc-file."""
        plc_info = PlcInfo.from_vars(var_vars(), 1000)
        plc_info.alc_file = None
        res = plc_info.parse_alc_file()
        self.assertCountEqual(res, {})

    def test_plc_info_parse_alc_file_raw_text(self) -> None:
        """Parse the raw ALC text of a controller (CRLF, trailing empty line).

        Names that end the line keep their last character.
        """
        plc_info = PlcInfo.from_vars(var_vars(), 1000)
        plc_info.alc_file = (
            ";CPU CyBro-2 1000\r\n"
            ";Addr Id    Array Offset Size Scope  Type  Name\r\n"
            "3218  00004 1     0      4    global real  fPowerTotal\r\n"
            "0B12  00000 1     0      1    main   bit   main.alarm_algo.alarm_indicator_old\r\n"
            "0050  00000 1     0      1    global bit   lc00_general_error               Error.\r\n"
            "\r\n"
        )
        self.assertEqual(
            plc_info.parse_alc_file(),
            {
                "c1000.fPowerTotal": "real",
                "c1000.main.alarm_algo.alarm_indicator_old": "bit",
                "c1000.lc00_general_error": "bit",
            },
        )

    def test_plc_info_parse_alc_file_leading_newline(self) -> None:
        """The scgi server adds a newline before the ALC text: no header entry."""
        plc_info = PlcInfo.from_vars(var_vars(), 1000)
        plc_info.alc_file = (
            "\n;CPU CyBro-2 1000\n"
            ";Addr Id    Array Offset Size Scope  Type  Name\n"
            "0050  00000 1     0      1    global bit   lc00_general_error\n"
        )
        self.assertEqual(plc_info.parse_alc_file(), {"c1000.lc00_general_error": "bit"})

    def test_var_from_dict(self) -> None:
        """Check for Var parsing."""
        var = Var.from_dict(
            {"name": "sys.server_version", "value": "3.2.6", "description": "Desc."}
        )
        self.assertIsInstance(var, Var)

    def test_var_value_string(self) -> None:
        """Get value of Var."""
        var = Var.from_dict(
            {"name": "sys.server_version", "value": "3.2.6", "description": "Desc."}
        )
        value = var.value_string()
        self.assertEqual(value, "3.2.6")

    def test_var_value_int(self) -> None:
        """Get value of Var."""
        var = Var.from_dict(
            {"name": "sys.server_version", "value": "3", "description": "Desc."}
        )
        value = var.value_int()
        self.assertEqual(value, 3)

    def test_var_value_bool(self) -> None:
        """Get value of Var."""
        var = Var.from_dict(
            {"name": "sys.server_version", "value": "1", "description": "Desc."}
        )
        value = var.value_bool()
        self.assertEqual(value, True)

    def test_var_value_float(self) -> None:
        """Get value of Var."""
        var = Var.from_dict(
            {"name": "sys.server_version", "value": "3.3", "description": "Desc."}
        )
        value = var.value_float()
        self.assertEqual(value, 3.3)

    def test_device_empty(self) -> None:
        """Check for empty / None response."""
        self.assertRaises(CybroError, Device, None, 1000)

    def test_device_incomplete(self) -> None:
        """Check for incomplete response."""
        self.assertRaises(CybroError, Device, {}, 1000)

    def test_device(self) -> None:
        """Check for a normal response."""
        device = Device(api_resp(), 1000)
        self.assertIsInstance(device, Device)

    def test_device_update_user_var_from_dict(self) -> None:
        """Update a variable from user var."""
        device = Device(api_resp(), 1000)
        device.update_user_var_from_dict(api_resp())
        self.assertIsInstance(device, Device)

    def test_device_update_user_var_from_dict_one(self) -> None:
        """Update a variable from user var."""
        device = Device(api_resp(), 1000)
        device.update_user_var_from_dict(
            {"var": {"name": "c1000.scan_time", "value": "2", "description": "Desc."}}
        )
        self.assertEqual(device.vars["c1000.scan_time"].value, "2")
        self.assertEqual(device.vars["c1000.scan_time"].name, "c1000.scan_time")

    def test_device_update_from_dict(self) -> None:
        """Update a variable from user var."""
        device = Device(api_resp(), 1000)
        device.update_from_dict(api_resp())
        self.assertIsInstance(device, Device)

    def test_device_update_var_one(self) -> None:
        """Update a single var."""
        device = Device(api_resp(), 1000)
        ret_val = device.update_var(
            {"var": {"name": "c1000.scan_time", "value": "2", "description": "Desc."}}
        )
        self.assertEqual(ret_val, "2")

    def test_device_update_var(self) -> None:
        """Update a single var."""
        device = Device(api_resp(), 1000)
        ret_val = device.update_var(
            {
                "var": [
                    {
                        "name": "c1000.scan_time",
                        "value": "2",
                        "description": "Desc.",
                    },
                    {
                        "name": "c1000.scan_time_max",
                        "value": "5",
                        "description": "Desc.",
                    },
                ]
            }
        )
        self.assertEqual(ret_val, "2")

    def test_device_update_var_typed(self) -> None:
        """update_var converts the value to the requested type."""
        device = Device(api_resp(), 1000)
        cases = [
            (VarType.STR, "12", "12"),
            (VarType.INT, "12", 12),
            (VarType.FLOAT, "12.5", 12.5),
            (VarType.BOOL, "1", True),
            (VarType.BOOL, "0", False),
        ]
        for var_type, raw, expected in cases:
            ret_val = device.update_var(
                {"var": {"name": "c1000.scan_time", "value": raw}}, var_type
            )
            self.assertEqual(ret_val, expected)
            self.assertIs(type(ret_val), type(expected))
            # the stored Var keeps the raw string
            self.assertEqual(device.vars["c1000.scan_time"].value, raw)

    def test_device_update_var_typed_not_convertible(self) -> None:
        """A value that cannot be converted is returned as "?"."""
        device = Device(api_resp(), 1000)
        for var_type in (VarType.INT, VarType.FLOAT, VarType.BOOL):
            ret_val = device.update_var(
                {
                    "var": {
                        "name": "c1000.scan_time",
                        "value": "?",
                        "error_code": "2",
                    }
                },
                var_type,
            )
            self.assertEqual(ret_val, "?")
        for var_type in (VarType.INT, VarType.FLOAT):
            ret_val = device.update_var(
                {"var": {"name": "c1000.scan_time", "value": "abc"}}, var_type
            )
            self.assertEqual(ret_val, "?")

    def test_device_update_var_invalid(self) -> None:
        """Update a single var."""
        device = Device(api_resp(), 1000)
        ret_val = device.update_var({""})
        self.assertEqual(ret_val, "?")

    def test_device_variable_list(self) -> None:
        """Entries of "sys.variables" (no value) only go to var_info."""
        info = {
            "name": "c1000.scan_time",
            "type": "datatype.int",
            "description": "Last scan time [ms].",
        }
        value = {"name": "c1000.scan_time", "value": "2", "description": None}
        unread = {"name": "c1000.cybro_ix00", "type": "datatype.bit"}
        for entries in ([info, value, unread], [value, info, unread]):
            data = api_resp()
            data["var"] = data["var"] + entries
            device = Device(data, 1000)
            self.assertEqual(device.vars["c1000.scan_time"].value, "2")
            self.assertEqual(
                device.vars["c1000.scan_time"].description, "Last scan time [ms]."
            )
            self.assertNotIn("c1000.cybro_ix00", device.vars)
            self.assertEqual(device.var_info["c1000.cybro_ix00"].type, "datatype.bit")
            self.assertIsNone(device.var_info["c1000.cybro_ix00"].description)
            self.assertNotIn("c1000.cybro_ix00", device.vars_types)

    def test_device_add_var(self) -> None:
        """Add a single var."""
        device = Device(api_resp(), 1000)
        device.add_var("c1000.scan_time", 0)
        self.assertIsInstance(device, Device)

    def test_device_vars_not_shared(self) -> None:
        """Each device has its own variable lists."""
        device1 = Device(api_resp(), 1000)
        device2 = Device(api_resp(), 1000)
        device1.add_var("c1000.sys.response_time")
        self.assertIn("c1000.sys.response_time", device1.user_vars)
        self.assertNotIn("c1000.sys.response_time", device2.user_vars)
        self.assertIsNot(device1.vars, device2.vars)
        self.assertIsNot(device1.vars_types, device2.vars_types)

    async def test_full_update_refreshes_plc_info(self) -> None:
        """A full update reads the PLC information again."""
        values = var_dict()

        async def fake_request(data: dict[str, str]) -> dict:
            return {
                "var": [
                    {"name": k, "value": values[k], "description": "Desc."}
                    for k in data
                    if k in values
                ]
            }

        cybro = Cybro("127.0.0.1", 4000, 1000)
        with patch.object(cybro, "request", side_effect=fake_request):
            device = await cybro.update()
            self.assertEqual(device.plc_info.plc_status, "ok")

            values["c1000.sys.plc_status"] = "offline"
            device = await cybro.update(full_update=True)
            self.assertEqual(device.plc_info.plc_status, "offline")

    def test_device_without_nad(self) -> None:
        """A device without NAD has no PLC info and only accepts system variables."""
        device = Device(api_resp())
        self.assertIsNone(device.plc_info)
        device.add_var("c1000.scan_time")
        self.assertNotIn("c1000.scan_time", device.user_vars)
        device.add_var("c1000.sys.response_time")
        self.assertIn("c1000.sys.response_time", device.user_vars)
        device.add_var("c1000.scan_time", allow_all=True)
        self.assertIn("c1000.scan_time", device.user_vars)

    async def test_cybro_requires_update(self) -> None:
        """Variable access before update() raises a clear error without a request."""
        cybro = Cybro("127.0.0.1", 4000, 1000)
        with patch.object(cybro, "request") as request:
            with self.assertRaisesRegex(CybroError, "call update"):
                cybro.add_var("c1000.scan_time")
            with self.assertRaisesRegex(CybroError, "call update"):
                cybro.remove_var("c1000.scan_time")
            with self.assertRaisesRegex(CybroError, "call update"):
                await cybro.read_var("c1000.scan_time")
            with self.assertRaisesRegex(CybroError, "call update"):
                await cybro.write_var("c1000.scan_time", "1")
            request.assert_not_called()

    def test_exceptions(self) -> None:
        """All exceptions derive from CybroError and are exported."""
        self.assertTrue(issubclass(CybroEmptyResponseError, CybroError))
        self.assertTrue(issubclass(CybroPlcNotFoundError, CybroError))
        self.assertIn("CybroEmptyResponseError", cybro_all)
        self.assertIn("CybroPlcNotFoundError", cybro_all)

    def test_exception_chaining(self) -> None:
        """Errors keep the original exception as cause."""
        with self.assertRaises(CybroError) as ctx:
            ServerInfo.from_dict({})
        self.assertIsInstance(ctx.exception.__cause__, KeyError)
        self.assertEqual(ctx.exception.__cause__.args, ("sys.server_uptime",))
        with self.assertRaises(CybroPlcNotFoundError) as ctx:
            PlcInfo.from_vars({}, 1000)
        self.assertIsInstance(ctx.exception.__cause__, KeyError)
        self.assertEqual(ctx.exception.__cause__.args, ("c1000.sys.ip_port",))
        self.assertIsNotNone(ctx.exception.__cause__.__traceback__)

    def test_device_remove_var(self) -> None:
        """Remove a single var."""
        device = Device(api_resp(), 1000)
        device.add_var("c1000.scan_time", 0)
        device.remove_var("c1000.scan_time")
        self.assertIsInstance(device, Device)

    def test_cybro_get_chunk(self) -> None:
        """Get a single chunk."""
        _vars_check = {}
        for dev in range(8):
            _vars_check.update({f"c1.lc{dev:02.0f}_general_error": ""})
        _chunk = _get_chunk(_vars_check, 50)
        for chunk in _chunk:
            self.assertCountEqual(_vars_check, chunk)

    def test_cybro_add_hiq_tags(self) -> None:
        """Check to add hiq-tags."""
        _vars_check = {}
        for dev in range(8):
            _vars_check.update({f"c1.lc{dev:02.0f}_general_error": ""})
        for dev in range(10):
            _vars_check.update({f"c1.ld{dev:02.0f}_general_error": ""})
            _vars_check.update({f"c1.ld{dev:02.0f}_rgb_mode": ""})
            _vars_check.update({f"c1.ld{dev:02.0f}_rgb_mode_2": ""})
        for dev in range(4):
            _vars_check.update({f"c1.sc{dev:02.0f}_general_error": ""})
        for dev in range(6):
            _vars_check.update({f"c1.bc{dev:02.0f}_general_error": ""})
            _vars_check.update({f"c1.fc{dev:02.0f}_general_error": ""})
        for dev in range(10):
            _vars_check.update({f"c1.th{dev:02.0f}_general_error": ""})
            _vars_check.update({f"c1.th{dev:02.0f}_window_enable": ""})
            _vars_check.update({f"c1.th{dev:02.0f}_fan_limit": ""})
            _vars_check.update({f"c1.th{dev:02.0f}_demand_enable": ""})
        _vars_check.update({"c1.power_meter_error": ""})
        _vars_check.update({"c1.outdoor_temperature_enable": ""})
        _vars_check.update({"c1.wall_temperature_enable": ""})
        _vars_check.update({"c1.water_temperature_enable": ""})
        _vars_check.update({"c1.auxilary_temperature_enable": ""})
        _vars_check.update({"c1.hvac_mode": ""})
        _vars = {}
        _vars = _add_hiq_tags(_vars, "c1.")
        self.assertCountEqual(_vars, _vars_check)


class TestUncoveredBehavior(IsolatedAsyncioTestCase):
    """Behavior that the suite did not exercise before."""

    def test_update_user_var_from_dict_ignores_response_without_var(self) -> None:
        """A response without a "var" entry leaves the stored values unchanged."""
        device = Device(api_resp(), 1000)
        before = dict(device.vars)

        for response in ({}, None, {"var": None}):
            result = device.update_user_var_from_dict(response)

            self.assertIs(result, device)
            self.assertEqual(device.vars, before)

    def test_update_var_skips_entry_without_value(self) -> None:
        """An entry without a value is not returned and not added to user_vars."""
        device = Device(api_resp(), 1000)

        ret_val = device.update_var(
            {"var": {"name": "c1000.scan_time", "type": "int", "description": "D."}}
        )

        self.assertEqual(ret_val, "?")
        self.assertNotIn("c1000.scan_time", device.user_vars)
        self.assertNotIn("c1000.scan_time", device.vars)

    def test_update_var_returns_first_entry_with_value(self) -> None:
        """Entries without a value are skipped until one with a value is found."""
        device = Device(api_resp(), 1000)

        ret_val = device.update_var(
            {
                "var": [
                    {"name": "c1000.scan_time", "description": "Listed only."},
                    {"name": "c1000.scan_time_max", "value": "5"},
                ]
            }
        )

        self.assertEqual(ret_val, "5")
        self.assertIn("c1000.scan_time_max", device.user_vars)
        self.assertNotIn("c1000.scan_time", device.user_vars)

    async def test_update_adopts_plc_nad_when_client_has_none(self) -> None:
        """update(plc_nad=...) on a client without NAD reads that PLC's info."""
        values = var_dict()
        requested: list[str] = []

        async def fake_request(data: dict[str, str]) -> dict:
            requested.extend(data)
            return {
                "var": [
                    {"name": k, "value": values[k], "description": "Desc."}
                    for k in data
                    if k in values
                ]
            }

        cybro = Cybro("127.0.0.1", 4000)
        with patch.object(cybro, "request", side_effect=fake_request):
            device = await cybro.update(plc_nad=1000)

        self.assertEqual(cybro.nad, 1000)
        self.assertIn("c1000.sys.plc_status", requested)
        self.assertIsNotNone(device.plc_info)
        self.assertEqual(device.plc_info.plc_status, "ok")

    async def test_update_ignores_plc_nad_when_client_has_nad(self) -> None:
        """update(plc_nad=...) keeps the NAD given to Cybro()."""
        values = var_dict()
        requested: list[str] = []

        async def fake_request(data: dict[str, str]) -> dict:
            requested.extend(data)
            return {
                "var": [
                    {"name": k, "value": values[k], "description": "Desc."}
                    for k in data
                    if k in values
                ]
            }

        cybro = Cybro("127.0.0.1", 4000, 1000)
        with patch.object(cybro, "request", side_effect=fake_request):
            await cybro.update(plc_nad=2000)

        self.assertEqual(cybro.nad, 1000)
        self.assertIn("c1000.sys.plc_status", requested)
        self.assertFalse(any(name.startswith("c2000.") for name in requested))

    async def test_plc_nad_is_read_on_a_later_full_update(self) -> None:
        """plc_nad is ignored on a user update and used on a later full update."""
        values = var_dict()

        async def fake_request(data: dict[str, str]) -> dict:
            return {
                "var": [
                    {"name": k, "value": values[k], "description": "Desc."}
                    for k in data
                    if k in values
                ]
            }

        cybro = Cybro("127.0.0.1", 4000)
        with patch.object(cybro, "request", side_effect=fake_request):
            await cybro.update()
            await cybro.update(plc_nad=1000)
            self.assertEqual(cybro.nad, 0)

            device = await cybro.update(full_update=True, plc_nad=1000)

        self.assertEqual(cybro.nad, 1000)
        self.assertEqual(device.plc_info.plc_status, "ok")


if __name__ == "__main__":
    unittest.main()

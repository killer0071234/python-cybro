# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Updates of development tools and GitHub Actions are not listed one by one; see the
[GitHub releases](https://github.com/killer0071234/python-cybro/releases) for all
merged pull requests.

## [Unreleased]

## [1.3.0] - 2026-12-12

### Added

- The package is typed: it ships a `py.typed` marker (PEP 561), so type checkers
  check code that uses it. The library passes `mypy --strict`, checked in CI. ([#391])
- `AbusClient.find_ip()` returns the IP of the controller, pinged first if it's
  unknown. ([#391])

### Changed

- Type hints match what is returned: `read_var_int()`, `read_var_float()` and
  `read_var_bool()` of `Cybro` return `"?"` (a `str`) for an unreadable value,
  as before, and are annotated so. `Var.description` is `str | None`. ([#391])
- `Var.from_dict()` sets an empty value (`<value/>`) to `""`; before, `Device`
  did that after it. ([#391])

## [1.2.0] - 2026-12-12

### Added

- Python 3.15 is supported and tested in CI. ([#377])

### Changed

- Type hints of the counters in `ServerInfo` (e.g. `scgi_request_count`) and
  `PlcInfo` (`bytes_transferred`, `com_error_count`) say `str`, as the scgi server
  returns them; they said `int` before. The values are unchanged.
- `Cybro` and `CybroDirect` are no longer dataclasses: `dataclasses.asdict()`,
  `fields()` and `replace()` don't work on them any more, and their `repr()` no longer
  lists host, port and NAD.
- `PlcInfo.from_vars` raises `CybroPlcNotFoundError` with the message "Not all PlcInfo
  tags found in data for NAD …" (it was "Cybro PLC with NAD … not found"). The
  exception classes are unchanged.
- The docs of `update()` say when `plc_nad` is used: only on a full update, and only
  while the client has no NAD. ([#389])

### Removed

- The dependency on `cachetools`: it was only imported for an unused cache, and the
  module constant `cybro.cybro.VERSION_CACHE` with it.
- The dependency on `backoff` (no release since 2022; it uses
  `asyncio.iscoroutinefunction`, which Python 3.16 removes). Retries work as before:
  up to three attempts, with a random wait of up to 1 s, then up to 2 s.

### Fixed

- CI installs its dependencies again on Python 3.13 and 3.14: `cffi` (a development
  dependency) updated from 1.16.0 to 2.1.1. ([#377])
- `Cybro` accepts a port in the host string, e.g. `Cybro("192.168.1.10:4001")` or
  `Cybro("http://192.168.1.10:4001/scgi")`; it raised `ValueError` before. A port in
  the host string wins over the `port` argument. An IPv6 address with a port is given
  in brackets (`"[fe80::1]:4001"`); a bare IPv6 address (`"fe80::1"`) works as before.
- A reply of the scgi server that isn't well-formed XML (e.g. a broken HTML page, or an
  empty body) or that declares XML entities raises `CybroError` instead of
  `xml.parsers.expat.ExpatError` or `ValueError`. A well-formed page without a `data`
  root still counts as an empty response.
- `Cybro` and `CybroDirect` objects can be used as dict keys and in sets again. Two
  clients are no longer equal just because they connect to the same host.

## [1.1.0] - 2026-10-26

### Added

- Cybro sockets in direct mode, checked on a real controller:
  - `CybroDirect.add_socket()`, `remove_socket()` and `on_socket()`: received
    socket values update `device.vars` right away and go to callbacks as
    `SocketMessage`. Definitions use the scgi server syntax `id; bits; ints; longs`.
  - `CybroDirect.send_socket(definition, values)` sends values to a receive socket
    of the PLC program; `send_socket_values(socket_id, bits, ints, longs, reals)`
    does the same when only the types are known.
  - `cybro.abus`: `SocketDef`, `SocketMessage`, `decode_socket()`,
    `encode_socket()`, `encode_socket_values()`; `AbusTransport.on_socket()` and
    `send_frame()`; `AbusClient.send_socket()`.
  - `FakeAbusController.receive_sockets` and `sockets` for tests.
  - [examples/sockets.py](examples/sockets.py): live socket values. ([#350])

## [1.0.0] - 2026-10-25

Stable release of 1.0.0b1, no code changes.

## [1.0.0b1] - 2026-10-25

### Added

- `CybroDirect`: the `Cybro` API without scgi server. It talks to the controller
  directly over A-bus (UDP 8442) and returns the same `Device`. All controllers
  share one `cybro.abus.AbusTransport`. Without a static IP, a controller is found
  by broadcast. The ALC is downloaded again after a program change and kept in
  memory otherwise. Values are formatted like the scgi server does.
- `cybro.abus`: frame codec, transport, `AbusClient` (status, program head, code
  memory, ALC, random read/write in frames of max. 1000 bytes), `locate()` and
  `scan()` (READ_STATUS to NAD 0 finds every controller on the LAN). Ported from
  the Cybro Edge Toolkit with the permission of Cybrotech.
- `cybro.testing.FakeAbusController`: a fake controller on UDP for tests. ([#347])

### Fixed

- `PlcInfo.parse_alc_file()` crashed with `IndexError` on the empty last line of
  the raw ALC text, cut the last character of names that end the line
  (`main.alarm_algo.alarm_indicator_old`), and listed the ALC header as
  `c<nad>.Name`. ([#347])

- `read_var_int()`, `read_var_float()` and `read_var_bool()` return `int`, `float`
  and `bool` instead of the raw string. With a `var_type`, `write_var()` returns the
  converted value too. Unknown variables and values that cannot be converted are
  returned as `"?"`. `Device.vars` still holds the raw string. ([#334])

### Changed

- Development tools and GitHub Actions updated; CI runs again on Python 3.11 to
  3.14. ([#330], [#335])

## [0.4.1] - 2026-10-08

### Fixed

- `update()` no longer fills `Device.vars` with `value=None` entries. The scgi server
  answers `c<nad>.sys.variables` with name, type and description of every PLC
  variable, but without a value. These entries replaced values read in the same
  request, e.g. `lc00_general_error`. ([#329])

### Added

- `Device.var_info` holds type and description of every PLC variable as `VarInfo`
  objects. A read variable without description takes it from there. ([#329])

### Changed

- A PLC variable that is listed by the scgi server but was never read is no longer
  in `Device.vars`; look it up in `Device.var_info` instead. ([#329])

## [0.4.0] - 2026-10-07

### Added

- Array elements, e.g. `c1000.dummy_int[28]`, can be read, written and registered
  with `add_var()`. ([#326])
- `Cybro` can be used with `async with`. A session passed to `Cybro()` is not closed
  by `disconnect()`. ([#327])
- `CybroEmptyResponseError` and `CybroPlcNotFoundError` are exported; all exceptions
  derive from `CybroError`. ([#311])
- Tested with scgi server v3.3.1. ([#328])

### Changed

- **Breaking:** Python 3.11 or newer is required (3.11 to 3.14 are supported).
  ([#308])
- Connection errors, timeouts and server errors (HTTP 5xx) are retried up to three
  times; client errors (HTTP 4xx) are not retried. ([#327])
- `add_var()` without NAD only accepts system variables (`c<nad>.sys.*`), unless
  `allow_all=True` is passed. Methods that need data from `update()` raise
  `CybroError` if it was not called yet. ([#311])
- `xmltodict` 1.x is allowed; `async-timeout` is no longer a dependency. ([#327],
  [#328])

### Fixed

- A single variable registered with `add_var()` (or one left in the last chunk of 25) got no value. ([#325])
- JSON error responses with a charset in the `Content-Type` header were not
  recognised. ([#325])
- `ServerInfo.nad_list` is always a list, also with one or no controllers. ([#325])
- Each `Device` has its own variable lists; they were shared between instances.
  A full update refreshes the PLC information. ([#310])

## [0.3.1] - 2025-01-06

### Changed

- Version bump only, no changes to the library. ([#286])

## [0.3.0] - 2025-01-06

### Changed

- **Breaking:** Requires scgi server v3.2.6; earlier versions are not supported.
  ([#279])
- **Breaking:** `ServerInfo`: `scgi_port_status`, `scgi_request_pending`,
  `datalogger_status` and `abus_list` are removed, and `nad_list` is a list.
  `PlcInfo`: `plc_program_status` is renamed to `plc_status` and
  `comm_error_count` to `com_error_count`. ([#279])

## [0.2.0] - 2024-05-16

### Added

- `add_var()` checks that the variable exists in the PLC's ALC file. Pass
  `allow_all=True` to add any name. ([#244])

## [0.1.3] - 2024-03-20

### Changed

- Dependency updates only.

## [0.1.2] - 2023-11-29

### Fixed

- Errors were caught with an exception class that does not derive from
  `BaseException`. ([#164]) This fix was first released as pre-release 0.1.1a.

## [0.1.0] - 2023-11-16

### Added

- HVAC tags for HIQ controllers. ([#146])

### Fixed

- System variables are requested in chunks; too many in one request gave no valid
  result. ([#142])

## [0.0.9] - 2023-05-17

### Added

- RGB mode tags for HIQ controllers. ([#97])

## [0.0.8] - 2022-09-27

### Added

- `power_meter_error` tag for HIQ controllers. ([#35])

### Fixed

- Parsing of `PlcInfo.from_dict()`. ([#22])

## [0.0.7] - 2022-09-15

### Added

- Default tags for HIQ controllers. ([#18])

## [0.0.6] - 2022-08-15

### Changed

- Variables are requested in chunks of 25.

[Unreleased]: https://github.com/killer0071234/python-cybro/compare/v1.3.0...HEAD
[1.3.0]: https://github.com/killer0071234/python-cybro/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/killer0071234/python-cybro/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/killer0071234/python-cybro/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/killer0071234/python-cybro/compare/v1.0.0b1...v1.0.0
[1.0.0b1]: https://github.com/killer0071234/python-cybro/compare/v0.4.1...v1.0.0b1
[0.4.1]: https://github.com/killer0071234/python-cybro/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/killer0071234/python-cybro/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/killer0071234/python-cybro/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/killer0071234/python-cybro/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/killer0071234/python-cybro/compare/v0.1.3...v0.2.0
[0.1.3]: https://github.com/killer0071234/python-cybro/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/killer0071234/python-cybro/compare/v0.1.0...v0.1.2
[0.1.0]: https://github.com/killer0071234/python-cybro/compare/v0.0.9...v0.1.0
[0.0.9]: https://github.com/killer0071234/python-cybro/compare/v0.0.8...v0.0.9
[0.0.8]: https://github.com/killer0071234/python-cybro/compare/v.0.0.7...v0.0.8
[0.0.7]: https://github.com/killer0071234/python-cybro/compare/v0.0.6...v.0.0.7
[0.0.6]: https://github.com/killer0071234/python-cybro/releases/tag/v0.0.6
[#18]: https://github.com/killer0071234/python-cybro/pull/18
[#22]: https://github.com/killer0071234/python-cybro/pull/22
[#35]: https://github.com/killer0071234/python-cybro/pull/35
[#97]: https://github.com/killer0071234/python-cybro/pull/97
[#142]: https://github.com/killer0071234/python-cybro/pull/142
[#146]: https://github.com/killer0071234/python-cybro/pull/146
[#164]: https://github.com/killer0071234/python-cybro/pull/164
[#244]: https://github.com/killer0071234/python-cybro/pull/244
[#279]: https://github.com/killer0071234/python-cybro/pull/279
[#286]: https://github.com/killer0071234/python-cybro/pull/286
[#308]: https://github.com/killer0071234/python-cybro/pull/308
[#310]: https://github.com/killer0071234/python-cybro/pull/310
[#311]: https://github.com/killer0071234/python-cybro/pull/311
[#325]: https://github.com/killer0071234/python-cybro/pull/325
[#326]: https://github.com/killer0071234/python-cybro/pull/326
[#327]: https://github.com/killer0071234/python-cybro/pull/327
[#328]: https://github.com/killer0071234/python-cybro/pull/328
[#329]: https://github.com/killer0071234/python-cybro/pull/329
[#330]: https://github.com/killer0071234/python-cybro/pull/330
[#334]: https://github.com/killer0071234/python-cybro/pull/334
[#335]: https://github.com/killer0071234/python-cybro/pull/335
[#347]: https://github.com/killer0071234/python-cybro/pull/347
[#350]: https://github.com/killer0071234/python-cybro/pull/350
[#377]: https://github.com/killer0071234/python-cybro/pull/377
[#389]: https://github.com/killer0071234/python-cybro/pull/389
[#391]: https://github.com/killer0071234/python-cybro/pull/391

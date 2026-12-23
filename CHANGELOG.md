# GE Home SDK Changelog

## Unreleased

- Added `GeAppliance.get_erd_report_time()`: the per-ERD time SmartHQ sends with every value, which the websocket client previously discarded. Cache replies repeat it unchanged, so it tells a new report from a repeat of the cached value, e.g. for fridges that send `RESOURCE_CUMULATIVE_ENERGY` (0xd007) as the past hour's usage (simbaja/ha_gehome#595). Diagnostics include it as `time`. `update_erd_value()` and `update_erd_values()` take an optional report time; existing callers and event payloads are unchanged

## 2026.12.1

- Fixed extended cooktop status (`0x5522`) decoding in `CooktopStatusExtConverter` to parse the overall status byte and all eight 3-byte burner records (flags, power level, and burner style), preventing absent burners from reporting as on and unset power (`0xFF`) from reporting bogus levels; added `BurnerStyle` enum, optional `Burner.style`, and `center_right_front` / `center_right_rear` properties on `CooktopStatus` (simbaja/ha_gehome#588)

## 2026.12.0

- Added `LAUNDRY_WASHER_SMART_DISPENSE_ADJUSTABILITY_REQUEST` (0x20c1) and write support on `ErdSmartDispenseAdjustabilityOptionConverter` (simbaja/ha_gehome#581)
- Added `CLOCK_TIME` (0x0005) `ErdClockTimeConverter` and configuration entry decoding/encoding 3-byte `HH:MM:SS` payloads as `datetime.time | None`
- Added toaster oven ERDs (0x9200-0x9238), value types, converters, `TOASTER_OVEN_MODE_PARAMETER_ERDS` mapping, and `ToasterOvenModeParameters.to_cook_setting()` helper for supported cook modes, display brightness, door/alarm status, preheat/convection control, add-more-time, push notifications, model type, and per-mode cooking parameter limits
- Fixed `GeWebsocketClient._async_run_client` swallowing task cancellation so `async_run_client()` terminates immediately on owner shutdown instead of sleeping to reconnect (#118)
- Added range/oven accent lighting ERDs and converters (`ACCENT_LIGHT_REQUEST` 0x5023, `ACCENT_LIGHT_STATUS` 0x5024, `ACCENT_LIGHT_CAPABILITIES` 0x5025) for brightness, color temperature, and custom RGB color; power on/off remains physical-button only per GE's API (#68)
- Fixed `ADVANTIUM_KITCHEN_TIME_REMAINING` (0x0050) decoding: the value is whole minutes (per GE's public ERD definitions, "Timer: minutes remaining"), not seconds (#117)
- Added `MICROWAVE_POWER_WATTS` (0x5c12, previously `MICROWAVE_UNKNOWN_5C12`): rated microwave power in watts, decoded as an `int` (#117)
- Added ERD codes and converters for espresso makers (0x901c-0x904b), including brew parameters, per-drink limits, status flags, and little-endian `ESPRESSO_LIFETIME_COFFEE_GROUND` (0x9045) (#115)
- Bounded login/credential HTTP calls with explicit timeouts and moved default SSL context creation off the event loop thread (#113)
- Decoded Warm mode from oven available cook modes (`ErdAvailableCookModeConverter`) (#114)
- Fixed dishwasher user setting (`0x3007`) encoding (#116)
- Fixed `ErdLockedBoolConverter` encoding for user interface lock (`0x0004`), writable ERD encoders, and transient refresh error handling (propagating network/timeout errors without wiping refresh tokens)
- Added Cafe Speciality Grind & Brew ERDs and converters, coffee maker descale cycles, dishwasher leak detection, and split AC self-clean ERDs
- Added water heater tank and outlet temperature ERDs (T1, T2, T6, groundwater)
- Added laundry combo option ERDs and fixed `0x2140` definition
- Added oven door state/control, air fry temperature range, and estimated minutes remaining ERDs
- Added `AGENTS.md`, `docs/standards/`, Python 3.14 target, `pyright`/`ruff`/`.markdownlint.json` configuration, and reorganized `tests/` to mirror `gehomesdk/`
- Modernized codebase to Python 3.14+ standards: replaced legacy `typing` / `# type:` comments, converted logger f-strings to lazy `%s` formatting, replaced non-registry star imports with explicit imports, modernized `asyncio` loop/task usage, and removed unused `requests` and optional `ujson` dependencies

## 2026.8.0

- Added support for newer "REFRIGERATION_V2" fridge door ERDs: `FRIDGE_FRESH_FOOD_DOOR_1_STATUS` (0x120e), `FRIDGE_FREEZER_DOOR_1_STATUS` (0x120f), `FRIDGE_FRESH_FOOD_DOOR_2_STATUS` (0x125c), `FRIDGE_FRESH_FOOD_DOOR_3_STATUS` (0x125b), and `FRIDGE_CONVERTIBLE_COMPARTMENT_DOOR_1_STATUS` (0x125d), each a simple `bool`
- Added `FRIDGE_ALERT_NOTIFICATIONS` (0x122e), decoded to a `FridgeAlertNotifications` namedtuple exposing door, filter, temperature, leak, pitcher, and ice maker full alert flags for V2 fridges
- Added `FRIDGE_UNKNOWN_*` placeholders for additional V2 fridge codes observed on real devices (0x102a, 0x102b, 0x1215, 0x1217, 0x1218, 0x1235, 0x1237, 0x1238, 0x1245, 0x1246, 0x1248, 0x1249, 0x124b, 0x124c, 0x124e, 0x124f, 0x1254, 0x1272, 0x1273, 0x127f, 0x1280, 0x1281, 0x6280-0x6284, 0x628b, 0x628d) so they no longer log as unknown
- Added ERD codes and converters for the fridge Autofill pitcher feature (`FRIDGE_AUTOFILL_PITCHER_STATE` 0x1054, `FRIDGE_AUTOFILL_PITCHER_PRESENT` 0x1055, `FRIDGE_AUTOFILL_PITCHER_FULL` 0x1056)
- Added `FRIDGE_HYDRATION_STATION_TOTAL_CONSUMPTION` (0x1060) cumulative dispensed water ERD, decoded to ounces as a `float`
- `WATER_FILTER_STATUS` now decodes to a `FridgeWaterFilterStatus` namedtuple exposing `percent_remaining`, `days_remaining`, `days_since_expired`, and `dispenses_since_expired`, in addition to the existing filter `status`

## 2026.7.2

- fixed byte conversion issues with some laundry sensors

## 2026.7.1

- fixed toaster oven cook time to be a timer

## 2026.7.0

- Added additional energy ERD
- Added ERD codes and converters for toaster oven appliances
- Native support for the SmartHQ multi-factor authentication (MFA) verification-code challenge via the new `GeSmartHqLogin` class, so applications can complete an emailed/texted code challenge interactively instead of only detecting that MFA is required.
- `GeBaseClient` (and `GeWebsocketClient`) accept an optional `refresh_token` constructor argument, and expose it via a new `refresh_token` property, so applications can persist/seed the OAuth refresh token and avoid repeating a full (possibly MFA) login on every reconnect. `async_get_credentials` now uses a seeded refresh token first, falling back to the full login flow.
- Added `async_exchange_authorization_code` helper (factored out of `async_get_oauth2_token`) for reuse by interactive login flows.

## 2026.5.4

- fixed the units for the cumulative gas erd

## 2026.5.3

- Added resource usage ERD codes for energy (0xd007), water (0xd016-0xd021), and gas (0xd01c-0xd01f) metering across appliances
- Improved authentication error handling and messages for MFA/terms-required login paths (#102)
- Improved handling for unknown oven cook mode values (#100)
- Made bool conversion more tolerant of unexpected raw values (#94)
- Improved personality converter logging for easier diagnostics (#91)

## 2026.5.2

- Added boolify support to gas valve lock status
- Fixed None comparison in Advantium remote cook mode config
- Fixed serial number decoding (#105) (@kadaan)

## 2026.5.1

- Added new cooktop-related ERD codes (gas valve lock request/status)
- Modified cooktop status to omit burner data when not defined

## 2026.5.0

- Fixed Python 3.14 control flow issue (break in finally)
- Fixed linter issue (TypeAlias)
- Fixed OAuth authentication after GE backend changes (#107)
- Added extended Air Fry oven mode variants (#108)
- Fixed AdvantiumCookAction and AdvantiumWarmStatus ValueError on unknown enum values (#110)
- Added `get_raw_erd_value()` for appliance-specific ERD decoding (#111)

## 2026.2.0

- Fixed model number decoding (#105) (@kadaan)
- Added wifi mode enabled (#103) (sgraystar)
- Fixed login process when dealing with MFA/Terms (@Dan1|1-nz)

## 2025.11.5

- Added new light level converter for hoods (old and new had mismatched ordering)
- Fixed off-by-one issue in fan/light level availability

## 2025.11.4

- Fixed water heater mode setting
- Added dishwasher remote command configuration

## 2025.11.3

- Added branding improvements
- Miscellaneous minor bugfixes

## 2025.11.2

- Reduced websocket library requirements to allow for more HA installs to utilize

## 2025.11.1

- Minor Advantium and hood updates

## 2025.11.0

- BREAKING: Removed XMPP Client (unmaintained)
- Advantium support (@ehendrix23)
- Water heater support improvements (@heythisisnate)
- Additional Range hood ERD codes (@jth-67)
- Improved AC support (@dbrand666)
- Cleanup of code to remove pylance and other issues
- Updated websocket client to latest websocket library
- Switched from lxml to Beautiful Soup
- Added initial tests

## 2025.5.0

- Water heater support (@jtbnz)

## 2025.2.0

- Laundry bugfixes and support

## 0.5.30 - 0.5.42

- Additional laundry support (@tdfountain)
- Fridge hot water support (@vincent99)
- Miscellaneous bug and documentation fixes

## 0.5.15 - 0.5.29

- Miscellaneous bug fixes

## 0.5.14

- Support for Dehumidifiers
- Support for new cooktops (new format)
- Fix for missing values on F&P dishwashers
- Added warming drawer to ovens

## 0.5.10

- Added OIM descaling
- Added EcoDry conversion

## 0.5.9

- Fixed issues with Python 3.11
- Fixed dependency issues

## 0.5.8

- Added additional dishwasher functionality (@NickWaterton)
- Added exception handling for ValueErrors (@NickStallman)

## 0.5.5 - 0.5.7

- Added additional fridge codes
- Added geothermal heater codes (@seantibor)
- Added initial dual drawer dishwasher codes
- Bugfix: modified fridge hot water set temp to length = 2

## 0.4.25 - 0.5.0

- Added additional appliance types
- Added gehome-appliance-data application to assist with debugging

## 0.4.23 - 0.4.24

- Updated to fix authentication issues (EU vs US)

## 0.4.13 - 0.4.22

- Opal ice maker support
- Microwave support
- Water softener support
- Coffee maker support
- Data typing enhancements
- Example updates (to prevent common issues)

## 0.4.7 - 0.4.12

- Fridge, oven, and dishwasher enhancements

## 0.4.5 - 0.4.6

- Hood fixes and enhancements

## 0.4.4

- Advantium bug fixes
- Oven extended modes support
- Initial hood support

## 0.4.3

- Fixes for unknown unit types
- Additional A/C support

## 0.4.2

- Initial A/C support
- Additional bugfixes

## 0.4.0

- Additional bugfixes

## 0.3.14 - 0.3.21

- Additional laundry support/bugfixes
- Additional water filter support/bugfixes
- Additional Advantium support/bugfixes
- Enhanced connection debugging
- Enhanced authentication support
- Added feature retrieval support
- Miscellaneous bugfixes

## 0.3.13

- Initial laundry support
- Initial water filter support
- Initial Advantium support

## 0.3.12

- Renamed from gekitchensdk to gehomesdk

## 0.3.0 - 0.3.11

- Major refactoring

## 0.2.19

- Initial tracked version

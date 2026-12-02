# Open questions

Known gaps. Observations from other installations and firmware versions are welcome, see
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Datapoints

- `FilterLaufzeiten`: which weekday bit is which day, and the meaning of the trailing value (`2`).
- `FilterBetriebsart`: values other than `2`.
- `AppAbdeckung`: the large numbers in the open and close commands; whether indices 2 and 4 (moving) are ever set;
  whether a key switch or remote control at the pool is reported.
- `AppLichtBtnFarben`: the first two values; number and names of the scenes (the web app reads
  `s_NameLichtszene1` … `s_NameLichtszene9`, but where the controller provides them is unknown).
- `Halblast`, `SbEin`: exact meaning.

## Commands

- The commands marked ⚠️ in [commands.md](commands.md): dimmer, back to timer program, gutter cleaning,
  acknowledging alarms.
- Whether the controller accepts writes to datapoints the web app never writes, and what happens then.
- Whether the controller ever rejects a write, and how (no error message has been seen).

## Connection

- Whether idle connections without heartbeat are closed, and after how long.
- How many clients can be connected at once.
- Whether the controller checks the `Origin` header.

## Devices

- Differences between firmware versions. Everything here comes from one installation with web app 2.0.0
  (build target `CCS`, March 2023).
- The related models `CPR` and `BC`, whose web app variants have more datapoints (attractions, counter-current
  systems, climate control, pool robots).

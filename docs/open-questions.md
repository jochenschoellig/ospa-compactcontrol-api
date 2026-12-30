# Open questions

Known gaps. Observations from other installations and firmware versions are welcome, see
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Datapoints

- `FilterLaufzeiten`: the meaning of the trailing value (`2`).
- Whether the controller ever pushes a changed timer program, or only sends it with the full state after a login.
- `AppAbdeckung`: the large numbers in the open and close commands; whether indices 2 and 4 (moving) are ever set;
  whether a key switch or remote control at the pool is reported.
- `AppLichtBtnFarben`: the first two values; number and names of the scenes (the web app reads
  `s_NameLichtszene1` … `s_NameLichtszene9`, but where the controller provides them is unknown).
- `Halblast`, `SbEin`: exact meaning. `SbEin` has so far always changed together with `FilteranlageBetrieb`.
- Whether a datapoint shows a running filter backwash; so far only `WasserwerteGueltig` turning `false` for three
  minutes while the pump runs, seen on three Fridays (see [behavior.md](behavior.md#filter-backwash)). Whether
  anything else makes the water values invalid while the pump runs.
- Whether the fresh water refill only runs while the filter pump runs.

## Commands

- The commands marked ⚠️ in [commands.md](commands.md): dimmer, back to timer program, gutter cleaning,
  acknowledging alarms.
- Whether the controller accepts writes to other datapoints the web app never writes (it accepted
  `FilterBetriebsart`), and what happens then.
- Whether the controller ever rejects a write, and how (no error message has been seen).

## Connection

- Whether any message from the client resets the idle timeout, or only the heartbeat.

## Devices

- Differences between firmware versions. Everything here comes from one installation with web app 2.0.0
  (build target `CCS`, March 2023).
- The related models `CPR` and `BC`, whose web app variants have more datapoints (attractions, counter-current
  systems, climate control, pool robots).

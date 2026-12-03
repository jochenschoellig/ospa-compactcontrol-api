# Datapoints

All 77 datapoints the controller sends, grouped by topic. In messages every name carries the prefix `m_`
(`TempIst_1_2` arrives as `m_TempIst_1_2`).

- **Write**: ✅ verified = written on a real controller and confirmed. ⚠️ unverified = the web app writes it, but
  it was never tested. Empty = read-only as far as known. Details and message formats in [commands.md](commands.md).
- *(inferred)* = the meaning comes from the name, the web app code or observation, not from a documented source.
- Example values are from one installation in winter (pump off).

> The tables are generated from [`spec/datapoints.json`](../spec/datapoints.json), which is the machine-readable
> version of this page. Edit the JSON and run `python3 tools/generate.py`; do not edit the tables by hand.

## Water values

The probes only measure while water circulates. While the filter pump is off, `WasserwerteGueltig` is `false` and
the four values are **meaningless**: they reflect the water standing at the probes in the equipment room (20 °C
there while the pool was at 6 °C). The controller still sends changes of them. Show them only while
`WasserwerteGueltig` is `true`, and treat the first minutes after a pump start as provisional
(see [behavior.md](behavior.md#pump-start)).

<!-- generated:water -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `WasserwerteGueltig` | boolean |  |  | Water values are valid. The probes only measure while the filter pump runs; show the four values only while this is true. |
| `TempIst_1_2` | number | °C |  | Actual water temperature, one decimal. |
| `TempSoll_1` | number | °C | ✅ verified | Target water temperature. Range 3–38 °C, step 0.2 °C. |
| `pHIst` | number | pH |  | Actual pH, two decimals. |
| `pHSoll` | number | pH |  | Target pH. |
| `RedoxIst` | integer | mV |  | Actual redox potential (ORP). |
| `RedoxSoll` | integer | mV |  | Target redox potential. The web app shows it only while Redoxregelung is true. |
| `Redoxregelung` | boolean |  |  | Redox control is active. |
| `ChlorIst` | number | mg/l |  | Actual free chlorine, two decimals. |
| `ChlorSoll` | number | mg/l |  | Target free chlorine. |
<!-- /generated -->

## Filter pump, heating, fresh water

<!-- generated:filter -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `FilteranlageBetrieb` | boolean |  |  | Filter pump is running. |
| `SbEin` | boolean |  |  | Pool operation on. Changes together with FilteranlageBetrieb. *(inferred)* |
| `FilterBetriebsart` | integer |  |  | Filter operating mode. 2 = timer program (the only value observed). Temporary on/off is only allowed in mode 2. |
| `FilterLaufzeiten` | integer[] (10) |  |  | Filter timer program: three windows of [start, end, weekday mask] plus one trailing value. See “Filter timer program”. |
| `FilterpumpeVoruebergehendSchalten` | integer |  | ✅ verified | Temporary manual override of the filter pump. The controller resets it to 0 at the next program start. `0` none, follow the timer program, `1` temporarily on, `2` temporarily off. |
| `Halblast` | boolean |  |  | Half-load operation (reduced pump speed). *(inferred)* |
| `HeizungEin` | boolean |  |  | Heating is active. |
| `MvFrischwasser` | boolean |  |  | Fresh water solenoid valve is open: the pool is being refilled. |
| `MitWasserspeicher` | boolean |  |  | The installation has a surge tank. Enables gutter cleaning. |
| `RinneEin` | boolean |  | ⚠️ unverified | Gutter cleaning is running. |
<!-- /generated -->

### Filter timer program

`FilterLaufzeiten` holds three time windows of `[start, end, weekdayMask]`, followed by one trailing value:

```
[ start1, end1, mask1,  start2, end2, mask2,  start3, end3, mask3,  trailing ]
```

- `start`, `end`: seconds since local midnight (`43200` = 12:00, `86400` = 24:00).
- `mask`: weekday bits, **Monday in the highest bit**: bit 7 = Monday, 6 = Tuesday, 5 = Wednesday, 4 = Thursday,
  3 = Friday, 2 = Saturday, 1 = Sunday. Bit 0 is unused. `254` (`0b11111110`) = every day, `128` = Monday only,
  `8` = Friday only, `0` = window disabled. Confirmed by setting single-day windows on the controller's display.
  For an ISO weekday `d` (1 = Monday … 7 = Sunday) the bit is `1 << (8 - d)`.
- `trailing`: always `2` so far, meaning unknown.

Example, confirmed on the controller's display: `[43200, 57600, 254, 46800, 86400, 0, 0, 0, 0, 2]` = the pump runs
**daily 12:00–16:00**; window 2 (13:00–24:00) is disabled by its mask `0`; window 3 is empty. The web app's default
is `[25200, 64800, 254, 0, 0, 0, 0, 0, 0, 2]` (daily 07:00–18:00). The web app does not show the program.

With the program and `FilterpumpeVoruebergehendSchalten` a client can show “running until 16:00” or
“starts at 12:00”, see [client-guide.md](client-guide.md#filter-pump-status).

## Light

<!-- generated:light -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `LichtVorhanden` | boolean |  |  | An underwater light is installed. |
| `LichtDimmbar` | boolean |  |  | The light is dimmable. |
| `DmxLichtsteuerungVorhanden` | boolean |  |  | DMX light control is installed (RGBW color scenes). |
| `Uws1SchwimmbeckenEin` | boolean |  | ✅ verified | Underwater light 1 in the pool is on. Independent of the selected scene. |
| `Uws1SchwimmbeckenDimmer` | integer | % | ⚠️ unverified | Dimmer level, 0–100. With DMX it reads 100 for scene 0 and 0 for other scenes; the web app offers the dimmer only without DMX. |
| `LichtSzene` | integer |  |  | Active light scene, 0-based. 0 is the default scene. |
| `AppLichtSzene` | integer[] (8) |  | ✅ verified | Scene values [scene, operation, red, green, blue, white, speed, mode]. Also the command to select and edit scenes. See “Light scenes”. |
| `AppLichtBtnFarben` | integer[] (38) |  |  | Display colors of the web app's scene buttons: two header values, then six values per scene. See “Light scenes”. |
<!-- /generated -->

### Light scenes

Installations with DMX control (`DmxLichtsteuerungVorhanden`) have RGBW color scenes, including a color change mode.
The web app shows six scenes (0–5); it reads names for up to nine. Switching the light on and off
(`Uws1SchwimmbeckenEin`) is independent of the scene: a scene can be selected while the light is off.

**`AppLichtSzene`**, confirmed by selecting scenes and looking at the pool:

| Index | Meaning |
|---|---|
| 0 | Scene number |
| 1 | Operation. Always `0` in state messages; in commands `0` get, `1` select, `2` preview, `3` save, `4` cancel |
| 2 | Red, 0–255 |
| 3 | Green, 0–255 |
| 4 | Blue, 0–255 |
| 5 | White, 0–255 |
| 6 | Color change speed, 0 (slow) – 255 (fast) |
| 7 | Mode: `0` static color, `1` color change |

Scenes seen on one installation (values differ per installation):

| `AppLichtSzene` | Light in the pool |
|---|---|
| `[0, 0, 0, 51, 255, 255, 0, 0]` | Blue with white (default scene 0, dimmer 100) |
| `[4, 0, 36, 255, 80, 0, 0, 0]` | Green |
| `[5, 0, 238, 0, 255, 255, 177, 1]` | Color change |

**`AppLichtBtnFarben`** has two header values (`255, 1`, meaning unknown), then six values per scene in the order of
`AppLichtSzene[2…7]`: red, green, blue, white, speed, mode. They are the **colors of the web app's buttons**, not the
light's DMX values: the web app paints each button with the first three values and shows a rainbow when the mode is
non-zero. After a scene is saved the controller recalculates them: the light color brightened by its white
channel, each channel at least about 0.875 × white (white 255 → 223). Example: stored `234, 255, 0, W 255` →
button `234, 255, 223, 223`. To know a scene's real values, *get* it (see [commands.md](commands.md#light-scenes)).

## Cover

<!-- generated:cover -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `AbdeckungVorhanden` | boolean |  |  | A motorized cover is installed. |
| `WebAbdeckungSichtbar` | boolean |  |  | Cover control is enabled for the web app. |
| `AppAbdeckung` | integer[] (7) |  | ✅ verified | Last cover button pressed, and the cover command. Reports no movement and no position. See “Cover”. |
<!-- /generated -->

**`AppAbdeckung`** in state messages:

| Index | Meaning |
|---|---|
| 0 | Cover number, `1` on single-cover installations |
| 1 | Operation, `0` in state messages (in commands `2` = move, `1` = stop) |
| 2 | Read by the web app as “opening”, but **never set** in a recorded open/stop/close cycle |
| 3 | `1` = the last button pressed was **open** |
| 4 | Read by the web app as “closing”, but **never set** in a recorded cycle |
| 5 | `1` = the last button pressed was **close** |
| 6 | `0` in state messages; an unexplained number in commands |

What the controller reports, observed while opening, stopping and closing from the web app:

- **Only the last button pressed**, immediately: `[1,0,0,1,0,0,0]` after open, `[1,0,0,0,0,1,0]` after close,
  `[1,0,0,0,0,0,0]` after the web app's stop. Nothing while the cover moves, nothing at the end position,
  **no position**.
- **Every press is its own message**, even when the value does not change (the same button twice).
  A full state also contains `AppAbdeckung`; tell it apart from a press by the other keys in the message
  (a full state also has `AbdeckungVorhanden`).
- **The web app's stop command does not stop the cover.** Pressing the **same direction again** while it moves
  stops it. See [commands.md](commands.md#cover) and [client-guide.md](client-guide.md#cover-state).
- Whether a key switch or remote control at the pool is reported is unknown.

## Faults

The web app shows a red alert for these. `true` = active. `Sammelstoerung` is true while any fault is active.

<!-- generated:fault -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `Sammelstoerung` | boolean |  |  | Collective fault: at least one fault is active. |
| `AlarmLeckageErkannt` | boolean |  | ⚠️ unverified | Leak detected: the Aqua Stop valve was closed because the water meter registered flow while the fresh water valve was closed. Acknowledge by writing false/0. |
| `AbschaltenWegenDurchflussmangel` | boolean |  | ⚠️ unverified | Filter pump switched off due to insufficient flow. Acknowledge by writing 0. |
| `AlarmMaxFrischwasserNachspeisung` | boolean |  | ⚠️ unverified | Maximum fresh water refill amount exceeded. Acknowledge by writing 0. |
| `ErrTestAquaStop1` | boolean |  | ⚠️ unverified | Aqua Stop self-test 1 failed. Acknowledge by writing 0. |
| `ErrTestAquaStop2` | boolean |  | ⚠️ unverified | Aqua Stop self-test 2 failed. Acknowledge by writing 0. |
| `pHMinAlarmEin` | boolean |  |  | pH too low (corrosion hazard). |
| `pHMaxAlarmEin` | boolean |  |  | pH too high (poor disinfection). |
| `RedoxMinAlarmEin` | boolean |  |  | Redox too low. |
| `RedoxMaxAlarmEin` | boolean |  |  | Redox too high. |
| `ChlorMinAlarmEin` | boolean |  |  | Chlorine too low. |
| `ChlorMaxAlarmEin` | boolean |  |  | Chlorine too high. |
| `DurchflussmangelMesswertgeber` | boolean |  |  | Insufficient flow at the measuring cell; control not possible. |
| `DurchflussWaechter` | boolean |  |  | Circulation too low (flow switch); control is switched off. |
| `FilterPpeStoerung` | boolean |  |  | Filter pump fault. |
| `Trockenlaufschutz` | boolean |  |  | Dry-run protection triggered. |
| `SpuelstopExtern` | boolean |  |  | Filter backwash aborted (external stop). |
| `AbdeckungZeitueberschreitung` | boolean |  |  | Cover timeout; the filter pump is off. |
| `TemperaturSicherungChlozAlarm` | boolean |  |  | Water too cold for the salt electrolysis unit (BlueClear/Chlorozon); unit switched off. |
| `ChlorozonAnlageStoerung1` | boolean |  |  | Fault of salt electrolysis unit 1. Datapoints 1–4 exist for units 1–4. |
| `ChlorozonAnlageStoerung2` | boolean |  |  | Fault of salt electrolysis unit 2. |
| `ChlorozonAnlageStoerung3` | boolean |  |  | Fault of salt electrolysis unit 3. |
| `ChlorozonAnlageStoerung4` | boolean |  |  | Fault of salt electrolysis unit 4. |
| `KomFehlerChlorozonAnlage1` | boolean |  |  | Communication error with salt electrolysis unit 1. |
| `KomFehlerChlorozonAnlage2` | boolean |  |  | Communication error with salt electrolysis unit 2. |
| `KomFehlerChlorozonAnlage3` | boolean |  |  | Communication error with salt electrolysis unit 3. |
| `KomFehlerChlorozonAnlage4` | boolean |  |  | Communication error with salt electrolysis unit 4. |
| `KomFehlerAnalogmodul` | boolean |  |  | Communication error with the analog module. |
| `KomFehlerFiltersteuerung` | boolean |  |  | Communication error with the filter control. |
| `KomFehlerAquaStop` | boolean |  |  | Communication error with Aqua Stop. |
| `KomFehlerRolloansteuerung` | boolean |  |  | Communication error with the cover control. Do not operate the cover. |
| `KomFehlerCompactLichtModul` | boolean |  |  | Communication error with the light module. |
<!-- /generated -->

## Warnings

The web app shows an information icon for these. `SammelWarnung` is true while any warning is active.

<!-- generated:warning -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `SammelWarnung` | boolean |  |  | Collective warning: at least one warning is active. |
| `ChlorozonAnlageSalzmangel1` | boolean |  |  | Salt electrolysis unit 1: refill salt. Datapoints 1–4 exist for units 1–4. |
| `ChlorozonAnlageSalzmangel2` | boolean |  |  | Salt electrolysis unit 2: refill salt. |
| `ChlorozonAnlageSalzmangel3` | boolean |  |  | Salt electrolysis unit 3: refill salt. |
| `ChlorozonAnlageSalzmangel4` | boolean |  |  | Salt electrolysis unit 4: refill salt. |
| `DosiermittelReservePhHeben` | boolean |  |  | pH increaser running low. |
| `DosiermittelReservePhSenken` | boolean |  |  | pH reducer running low. |
| `DosiermittelReserveChlor` | boolean |  |  | Chlorine running low. |
| `DosiermittelReserveFlockung` | boolean |  |  | Flocculant running low. |
| `DosiermittelLeerPhHeben` | boolean |  |  | pH increaser empty. |
| `DosiermittelLeerPhSenken` | boolean |  |  | pH reducer empty. |
| `DosiermittelLeerChlor` | boolean |  |  | Chlorine empty. |
<!-- /generated -->

## System

<!-- generated:system -->
| Datapoint | Type | Unit | Write | Meaning |
|---|---|---|---|---|
| `Anlagenname` | string |  |  | Installation name, set on the controller. |
| `SysSprache` | integer |  |  | Display language of the controller. `0` de-DE, `1` en-US, `2` fr, `3` it, `4` es, `5` ru, `6` nl-NL, `7` tr, `8` nl-BE. |
<!-- /generated -->

## Not sent by this controller

The web app is built for three controller models (`CCS`, `CPR`, `BC`). Its default state also names datapoints such
as `TempSoll_2` (second target temperature) and `RaumTempIst` (room temperature), and the other models have
attractions, counter-current systems, climate control and pool robots. The CompactControl Web S (`CCS`) sends
exactly the 77 datapoints above. Ignore unknown keys rather than failing: other firmware versions may add some.

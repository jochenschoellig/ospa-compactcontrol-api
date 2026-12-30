# Commands

> ⚠️ **Commands switch real equipment.** Read [safety.md](safety.md) before sending any of them.
> Test your client against the [simulator](../simulator/) first.

## How writing works

Writing uses the same format as reading: send the datapoint with the `m_` prefix and the new value, as a JSON text
frame on the logged-in connection.

```json
{"m_TempSoll_1": 28.2}
```

- There is **no response message and no error message**. The controller confirms a write by pushing the new value
  to all clients as a normal state message, usually within 0.2–0.3 s.
- A client should therefore wait for the value to come back (5 s is a comfortable timeout) and treat a missing
  confirmation as a failure. See [client-guide.md](client-guide.md#writing-reliably).
- Send one datapoint per message, as the web app does.

## Status

- ✅ **Verified**: sent to a real controller, and the effect and the confirmation were observed.
- ⚠️ **Unverified**: taken from the code of the controller's web app, never sent by the authors.

## Reference

| Action | Message | Status |
|---|---|---|
| Set target temperature | `{"m_TempSoll_1": 28.2}` | ✅ |
| Light on / off | `{"m_Uws1SchwimmbeckenEin": true}` / `false` | ✅ |
| Dim light | `{"m_Uws1SchwimmbeckenDimmer": 70}` | ⚠️ |
| Select light scene | `{"m_AppLichtSzene": [scene, 1, 0, 0, 0, 0, 0, 0]}` | ✅ |
| Get light scene | `{"m_AppLichtSzene": [scene, 0, 0, 0, 0, 0, 0, 0]}` | ✅ |
| Preview light scene | `{"m_AppLichtSzene": [scene, 2, r, g, b, w, speed, mode]}` | ✅ |
| Save light scene | `{"m_AppLichtSzene": [scene, 3, r, g, b, w, speed, mode]}` | ✅ |
| Cancel light scene edit | `{"m_AppLichtSzene": [scene, 4, 0, 0, 0, 0, 0, 0]}` | ✅ |
| Filter mode on / off / timer program | `{"m_FilterBetriebsart": 0}` / `1` / `2` | ✅ not in the web app, see [Filter mode](#filter-mode) |
| Filter pump temporarily on | `{"m_FilterpumpeVoruebergehendSchalten": 1}` | ✅ |
| Filter pump temporarily off | `{"m_FilterpumpeVoruebergehendSchalten": 2}` | ✅ |
| Filter pump back to the timer program | `{"m_FilterpumpeVoruebergehendSchalten": 0}` | ⚠️ |
| **Open cover** ☠️ | `{"m_AppAbdeckung": [1, 2, 1, 0, 0, 0, 15684]}` | ✅ |
| **Close cover** ☠️ | `{"m_AppAbdeckung": [1, 2, 0, 0, 1, 0, 23547861]}` | ✅ |
| Stop cover | `{"m_AppAbdeckung": [1, 1, 0, 0, 0, 0, 0]}` | ✅ **has no effect**, see [Cover](#cover) |
| Start gutter cleaning | `{"m_RinneEin": 1}` | ⚠️ |
| Acknowledge an alarm | `{"m_AlarmLeckageErkannt": 0}` and the others below | ⚠️ |

## Target temperature

```json
{"m_TempSoll_1": 28.2}
```

- Range **3–38 °C**, step **0.2 °C**, as in the web app's settings (another web app dialog uses 8–38 °C).
- Confirmed within about 0.3 s: `{"m_TempSoll_1": 28.2}`. An integer such as `28` is accepted and reported back as
  `28.0`.
- The web app adds steps as floating point numbers and can send `28.200000000000003`. Round to the 0.2 grid and to
  one decimal before sending.
- The web app sends only when the user confirms the dialog, and sends the previous value again on cancel.
  Debounce sliders: send once the user stops changing the value.

## Light

```json
{"m_Uws1SchwimmbeckenEin": true}
```

- On/off is confirmed within about 0.2 s with the same value. It does not change the scene.
- **Dimmer** (`Uws1SchwimmbeckenDimmer`, 0–100): the web app offers it only for `LichtDimmbar` installations
  **without** DMX. Unverified.

### Light scenes

Only with `DmxLichtsteuerungVorhanden`. All scene commands write `AppLichtSzene`: `[scene, operation, red, green,
blue, white, speed, mode]` (layout in [datapoints.md](datapoints.md#light-scenes)).

| Operation | Name | Values | Controller reports |
|---|---|---|---|
| `1` | select | zeros | `LichtSzene`, `AppLichtSzene` with the scene's values and `Uws1SchwimmbeckenDimmer`, in one message |
| `0` | get | zeros | `AppLichtSzene` with the scene's stored values, within about 0.2 s |
| `2` | preview | new values | `AppLichtSzene` echoing the values (with operation `0`); the light shows them, nothing is stored |
| `3` | save | new values | `AppLichtSzene` with the values; the controller also recalculates `AppLichtBtnFarben` |
| `4` | cancel | zeros | `AppLichtSzene` with the stored values and `Uws1SchwimmbeckenDimmer`; the light returns to them |

- **Selecting a scene does not switch the light on**, and neither does editing or saving. While the light is off,
  only the color for the next switch-on changes. The active scene (`LichtSzene`) does not change by editing.
- The web app's editor: hold a scene button for 300 ms → *get* (repeated until `AppLichtSzene` reports that scene)
  → color wheel and sliders send *preview* while dragging → *save* or *cancel*. Limit previews to a few per second.
- The button colors in `AppLichtBtnFarben` can be far from the stored values (a yellow button stored a green
  light). *Get* a scene before editing it.

## Filter pump

```json
{"m_FilterpumpeVoruebergehendSchalten": 1}
```

- `1` = temporarily on, `2` = temporarily off, `0` = back to the timer program (the web app sends `0` when the user
  presses the active button again).
- Only allowed while `FilterBetriebsart` is `2` (timer program). Otherwise the web app shows
  “Betrieb über Uhr erforderlich” (timer operation required) and sends nothing. A client can switch the
  [filter mode](#filter-mode) to `2` first.
- The controller reports the override at once, the pump state about 2 s later and valid water values after about
  3 s. See [behavior.md](behavior.md#pump-start) for the full sequence.
- **“Temporarily” lasts until the next start of the timer program.** Then the controller resets the override to
  `0` and follows the program again. Switching from on to off goes directly from `1` to `2`.

## Filter mode

```json
{"m_FilterBetriebsart": 0}
```

- `0` = on (the pump runs continuously), `1` = off, `2` = timer program (“Ein”, “Aus”, “Uhrzeit” on the display).
- **The web app never sends this.** It leaves the mode to the controller's display. The controller accepts the write
  anyway: verified on a real controller on 2026-12-30, the display followed.
- Confirmed within about 0.3 s. The pump starts or stops about 2.5–3 s later, as when the mode is changed on the
  display. See [behavior.md](behavior.md#filter-mode).
- *(Inferred from the display:* changing to `1` resets `FilterpumpeVoruebergehendSchalten` to `0`; seen when switching
  on the display, the write was tested with the override already at `0`.)
- “Aus” stops filtering, and the heating only runs while the pump runs. Do not leave a pool in use switched off.

## Cover

> ☠️ **Danger to life.** A moving cover can trap and drown people in the pool. Never send these commands without a
> person who can see the pool confirming it, never from automations, schedules, voice assistants or remote access.
> See [safety.md](safety.md#the-cover).

```json
{"m_AppAbdeckung": [1, 2, 1, 0, 0, 0, 15684]}
{"m_AppAbdeckung": [1, 2, 0, 0, 1, 0, 23547861]}
```

- The first message opens, the second closes. Copy them **verbatim**: they are the web app's frames. Element 0 is
  the cover number (`1…n` on installations with several covers). The meaning of the last number is unknown.
- After sending, the cover moves on its own until its end position. The controller reports only the button
  (`[1,0,0,1,0,0,0]` or `[1,0,0,0,0,1,0]`), at once. It never reports movement, end position or position.
- **To stop, send the same direction again** while the cover moves. The second press is reported as another
  message with the same value.
- **The web app's stop frame `[1, 1, 0, 0, 0, 0, 0]` does not stop the cover.** It only clears the reported button
  (`[1,0,0,0,0,0,0]`). Do not offer it as an emergency stop.
- Do not send while `KomFehlerRolloansteuerung` or `AbdeckungZeitueberschreitung` is active.
- How a client can estimate whether the cover is moving: [client-guide.md](client-guide.md#cover-state).

## Gutter cleaning

```json
{"m_RinneEin": 1}
```

Only with `MitWasserspeicher`. Unverified.

## Acknowledging alarms

The web app's alarm dialog acknowledges these faults by writing `0`. Unverified.

```json
{"m_AlarmLeckageErkannt": 0}
{"m_ErrTestAquaStop1": 0}
{"m_ErrTestAquaStop2": 0}
{"m_AlarmMaxFrischwasserNachspeisung": 0}
{"m_AbschaltenWegenDurchflussmangel": 0}
```

A leak alarm closed the Aqua Stop valve for a reason. Let a person decide to acknowledge it.

## Other datapoints

The web app builds every command as `{"m_" + datapoint: value}`, so the controller might accept writes to datapoints
the web app never writes, such as `pHSoll`, `RedoxSoll`, `ChlorSoll` or `FilterLaufzeiten`. It accepted
[`FilterBetriebsart`](#filter-mode); **the others are untested.** Such writes could change the water chemistry or the filter program, which the web app
deliberately leaves to the controller's own display. Do not try them on a pool people use.

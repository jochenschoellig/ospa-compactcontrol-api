# Behavior and timing

What the controller does over time, observed on one installation. Useful for tests, simulators and for showing
the right state in a client.

## Updates

- After a login: the full state in two messages within about 40 ms, then only changes.
- **Pump off**: few messages. The water temperature still changed by 0.1 °C about every 15 minutes, pH by 0.01
  now and then, although `WasserwerteGueltig` was `false`.
- **Pump running**: water values about every 1–3 seconds each, every message holding only the values that changed.
- **Any login, by any client**, sends the full state to every connected client again.
- Changes made elsewhere (web app, controller display) reach all clients within a second.
- **Exception: the timer program.** Two windows changed on the controller's display were not pushed to a connected
  client. The new `FilterLaufzeiten` only arrived with the next full state, after another login. A client that
  shows the program should reconnect now and then, for example when the app returns to the foreground.

## Pump start

Filter pump switched on temporarily from the web app in winter, cold pool:

| Time | Message |
|---|---|
| +0 s | `{"m_FilterpumpeVoruebergehendSchalten": 1}` |
| +2 s | `{"m_SbEin": true, "m_FilteranlageBetrieb": true}` |
| +3 s | `{"m_TempIst_1_2": 21.0, "m_RedoxIst": 711, "m_pHIst": 6.84, "m_ChlorIst": 0.04, "m_WasserwerteGueltig": true}` |
| then | water values about once per second |

**The values need minutes to settle.** `WasserwerteGueltig` turns `true` after three seconds, but the probes first
measure the water that stood in the pipes and the equipment room. In this recording the temperature fell from
21.0 °C to about 6 °C (the real pool temperature) within about three minutes, pH rose from 6.80 to over 7.2, and
chlorine peaked at 0.49 mg/l before falling. All values were stable after about five minutes.

The same at the timer program's daily start, observed on two days (2026-12-04 and 2026-12-05) with a pool at
about 5.5 °C. The pump started at 12:00:20, the values were valid from 12:00:21:

| Value | At 12:00:21 | Then |
|---|---|---|
| Temperature | 21.0 °C | 0.1 °C about every 3 s at first, then slower; 6.0 °C after about 4 min, the final 5.5 °C after 5 min 30 s |
| pH | 6.77–6.81 | dipped to 6.77, then rose to 7.2 within about 2 min and to 7.24 after about 3 min, then fell slowly to 7.17 |
| Chlorine | 0.05–0.12 mg/l | rose to 0.65–0.69 mg/l within about 15 s, then fell to about 0.4 mg/l within 2 min |
| Redox | 700–709 mV | rose slowly, by about 1 mV a minute |

**Chlorine rises a second time.** About 8 min 10 s after the pump start, on both days, chlorine jumped from about
0.4 to about 0.6 mg/l within 10–20 seconds, then rose slowly to about 0.75 mg/l over the next 20 minutes.
*(Inferred by the installation's owner:* the controller first measures for a while after a pump start and then
doses chlorine.)

A practical rule: treat the values as settled once each stayed within a small band for 30 seconds
(temperature 0.1 °C, pH 0.02, chlorine 0.03 mg/l, redox 3 mV). With this rule the values counted as settled about
4 min 30 s after the pump start, while the temperature still fell from 5.7 to 5.5 °C for another minute, and before
the second chlorine rise. A 60-second window would have waited for the final temperature.

## Pump stop

Filter pump switched off temporarily from the web app:

| Time | Message |
|---|---|
| +0 s | `{"m_FilterpumpeVoruebergehendSchalten": 2}` |
| +2 s | `{"m_ChlorIst": 0.71, "m_SbEin": false, "m_FilteranlageBetrieb": false}` |
| +3 s | `{"m_TempIst_1_2": 5.5, …, "m_WasserwerteGueltig": false}` |
| then | the values keep changing (chlorine falling quickly), although they are no longer valid |

## Temporary override until the next program start

After “temporarily off” (`2`) the override stayed `2` until the timer program's next window started at 12:00.
Then the controller reset it and started the pump:

| Time | Message |
|---|---|
| 12:00:20 | `{"m_FilterpumpeVoruebergehendSchalten": 0}` |
| 12:00:22 | `{"m_SbEin": true, "m_FilteranlageBetrieb": true}` |
| 12:00:23 | `{"m_TempIst_1_2": 17.0, …, "m_WasserwerteGueltig": true}` |

“Temporarily on” (`1`) also stayed until it was changed; switching from on to off went from `1` directly to `2`.

## Filter mode

The filter mode (`FilterBetriebsart`) is set on the controller's display or [by a write](commands.md#filter-mode): “Ein” (`0`), “Aus” (`1`) or “Uhrzeit”
(`2`, timer program). Recorded on 2026-12-08 on a real controller, starting in mode `2` with the pump running
temporarily on (`FilterpumpeVoruebergehendSchalten` `1`), outside the program's windows:

| Time | Display | Message |
|---|---|---|
| 08:54:22 | Aus | `{"m_FilterBetriebsart": 1}` |
| 08:54:23 | | `{"m_FilterpumpeVoruebergehendSchalten": 0}` |
| 08:54:26 | | `{"m_SbEin": false, "m_FilteranlageBetrieb": false}`, then `WasserwerteGueltig` and `HeizungEin` `false` |
| 08:54:40 | Ein | `{"m_FilterBetriebsart": 0}` |
| 08:54:42 | | `{"m_SbEin": true, "m_FilteranlageBetrieb": true}`, valid water values 1 s later |
| 08:55:08 | Aus | `{"m_FilterBetriebsart": 1}`, the pump stops 2 s later |
| 08:55:27 | Uhrzeit | `{"m_FilterBetriebsart": 2}`, the pump stays off (no window active) |

- Every change reached the connected client within a second; the pump followed after 2–4 s.
- **Changing to “Aus” resets the override** to `0`, unasked. It did not return when the mode went back to `2`.
- The water values behave as after any [pump start](#pump-start) or [pump stop](#pump-stop).
- `HeizungEin` turned off together with the pump. After the two other pump starts that morning it turned on again
  after about 1 and 5 minutes; during the 26 s in mode `0` it did not.
  *(Inferred:* the heating only runs while the pump runs.)

Written by a client on 2026-12-30, on a real controller in mode `2` with the pump off (no window active) and the
override at `0`. The display showed each new mode:

| Time | Sent | Reported |
|---|---|---|
| 14:09:05.0 | `{"m_FilterBetriebsart": 0}` | |
| +0.2 s | | `{"m_FilterBetriebsart": 0}` |
| +2.8 s | | `{"m_SbEin": true, "m_FilteranlageBetrieb": true}` |
| +3.5 s | | valid water values |
| 14:09:50.4 | `{"m_FilterBetriebsart": 2}` | |
| +0.2 s | | `{"m_FilterBetriebsart": 2}` |
| +2.5 s | | `{"m_SbEin": false, "m_FilteranlageBetrieb": false}`, then `WasserwerteGueltig` `false` |
| later | `{"m_FilterBetriebsart": 1}` | `{"m_FilterBetriebsart": 1}` after 0.3 s, nothing else (the pump was off; display not checked) |

- The controller reacts to a written mode exactly as to the display.

Not yet recorded: what the controller does with a write of `FilterpumpeVoruebergehendSchalten` in mode `0` or
`1` (the web app does not send one), and whether mode `0` ends by itself.

## Fresh water refill

`MvFrischwasser` is the only sign of a refill; the controller reports no amount.

| Observed | Valve open | Duration |
|---|---|---|
| About 35 minutes after a pump start | `true`, then `false` | 23 s |
| After the timer program's pump start at 12:00:20, two days in a row | 12:01:44–12:03:07 (and about 12:01–12:03 the day before) | about 1.5–2 min |
| Right after the filter backwash (see below), three Fridays | 13:03:18–13:23:13, a week later 13:03:16–13:17:12, another week later 13:03:15–13:23:05 | 19 min 55 s, 13 min 56 s, 19 min 50 s |

*(Inferred:* the controller refills only while the pump runs, so the water lost since the last run is made up
right after the next start.)

## Filter backwash

On this installation the timer runs an automatic backwash on Fridays at 13:00, set on the controller's display.
None of the 77 datapoints holds that schedule. Observed on 2026-12-04, with the pump running since 12:00:

| Time | Message |
|---|---|
| 13:00:19 | `{"m_WasserwerteGueltig": false}` |
| 13:03:18 | `{"m_MvFrischwasser": true}`, closed again at 13:23:13 |
| 13:03:19 | `{"m_WasserwerteGueltig": true}`, the water values continue where they were (no settling) |

`FilteranlageBetrieb` stayed `true` throughout. The recording (a Home Assistant history) holds only some
datapoints, `SbEin` not among them, so whether another datapoint marks the backwash is open.

A week later, on 2026-12-11, the same sequence to within two seconds: `WasserwerteGueltig` `false` at 13:00:17 and
`true` again at 13:03:17, the pump running throughout, the fresh water valve open 13:03:16–13:17:12. No other
datapoint in the Home Assistant history changed.

On 2026-12-18 again: `WasserwerteGueltig` `false` from 13:00:15 to 13:03:15, the pump running throughout, the fresh
water valve open 13:03:15–13:23:05. Water temperature and pH continued at the values from before (5.9 °C, 7.18).
This history comes from the Home Assistant integration and holds every datapoint it shows; apart from these and the
water values, none changed between 12:55 and 13:30, `DurchflussmangelMesswertgeber` and `SpuelstopExtern` included.
`SbEin` is not among them.

*(Inferred:* a client can recognize a running backwash as `WasserwerteGueltig` turning `false` while
`FilteranlageBetrieb` stays `true`, and its end when the values are valid again. The values that follow continue
where they were, so this is no pump start and the water values need not settle. To tell it from a pump start
(the values are invalid before the pump runs) and a pump stop (the pump stops before the values turn invalid),
count it as a backwash only when the pump already ran with valid values before they turned invalid. Insufficient
flow at the measuring cell (`DurchflussmangelMesswertgeber`) also makes the values invalid; that is no backwash.)

## Writes

| Write | Confirmation |
|---|---|
| `TempSoll_1` | the new value, after 0.2–0.3 s |
| `Uws1SchwimmbeckenEin` | the new value, after about 0.2 s |
| `AppLichtSzene` get / preview / cancel | `AppLichtSzene`, after 0.2–0.3 s |
| `FilterpumpeVoruebergehendSchalten` | the new value at once, the pump 2 s later |
| `AppAbdeckung` open / close | the pressed button at once; nothing when the cover arrives |

## Cover timing

The controller does not report the end of a movement. On one installation a full open or close took **2 min 30 s**.
Travel times differ per installation; let users set it if your client estimates the position.

## Connection

- The controller does not answer the heartbeat, but closes a connection after about 5 minutes without any message
  from the client.
- The web app reconnects every 3 seconds after a connection loss, without limit.
- Reconnecting right after closing a connection (a client refreshing its full state once an hour) failed twice in
  about 40 attempts: no answer within 10 seconds. The next attempt, 3 seconds later, succeeded both times.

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

A practical rule: treat the values as settled once each stayed within a small band for 30 seconds
(temperature 0.1 °C, pH 0.02, chlorine 0.03 mg/l, redox 3 mV).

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

## Fresh water refill

`{"m_MvFrischwasser": true}`, 23 seconds later `{"m_MvFrischwasser": false}`, about 35 minutes after the pump
started.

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

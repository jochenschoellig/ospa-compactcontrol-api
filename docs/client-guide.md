# Building a client

Practical advice for apps, integrations and scripts, learned while building [Lido](https://github.com/jochenschoellig/lido-app),
a native app for this controller.

## Checklist

- [ ] Connect to `ws://<ip>:56525/user`.
- [ ] Answer `accessKey` with `SHA1(accessKey + password)` as lowercase hex; support an empty password.
- [ ] On `accessAllowed: false`: stop and ask for the password, no automatic retry.
- [ ] Keep one dictionary of all datapoints, strip `m_`, merge every message.
- [ ] Accept a full state at any time (another client logged in).
- [ ] Send `{"code":200,"msg":"heartbeat"}` every 10 seconds.
- [ ] Reconnect 3 seconds after a connection loss. Keep one connection per client and close it when done: the
      controller accepts only four at once.
- [ ] Show water values only while `WasserwerteGueltig` is `true`.
- [ ] Ignore unknown datapoints and tolerate other value types.
- [ ] Wait for the confirmation of every write; time out after a few seconds.
- [ ] Keep all writes in one closed list; require a deliberate confirmation for the cover.

## State model

```python
state = {}

def on_message(message: dict):
    for key, value in message.items():
        if key.startswith("m_"):
            state[key[2:]] = value
```

Derive everything from this dictionary. Do not keep separate copies that can drift when a full state arrives.

## Connection status

The controller sends nothing while nothing changes, so silence does not mean the connection is lost; the WebSocket
itself tells you when it closes. When it does, keep showing the last values but mark them as stale, with the time
of the last update. Lido greys out everything after 5 seconds without a connection.

## Writing reliably

```
send {"m_TempSoll_1": 28.2}
wait until state["TempSoll_1"] == 28.2   (timeout 5 s)
  → confirmed: show the new value
  → timeout:   show an error, show the value the controller reports
```

- Show the target value immediately (optimistic UI), but mark it as pending until confirmed.
- Compare numbers with a tolerance (`abs(a - b) < 0.05`): `28` comes back as `28.0`.
- Debounce sliders and send once the user stops changing the value.
- Only send while logged in. Queueing commands across reconnects can switch equipment much later than intended.

## Water values

- `WasserwerteGueltig == false` (pump off, e.g. all winter): show “no measurement” instead of numbers.
  The target values (`TempSoll_1` and others) stay meaningful.
- After a pump start, mark the values as settling for a few minutes, see [behavior.md](behavior.md#pump-start).

## Filter pump status

From `FilterBetriebsart`, `FilteranlageBetrieb`, `FilterpumpeVoruebergehendSchalten` and `FilterLaufzeiten`.
Check the mode first: the timer program only applies in mode `2`.

| Mode | Show |
|---|---|
| `0` | “on” (continuous; it ran outside the program's windows) |
| `1` | “off” *(inferred:* the timer program does not start it; not yet seen at a window start) |
| `2` | see the next table |

| Running | Override | Show |
|---|---|---|
| yes | `0` | “running until *end of the current window*” |
| yes | `1` | “temporarily on” |
| no | `0` | “starts at *start of the next window*” |
| no | `2` | “temporarily off, starts at *start of the next window*” (the override ends there) |

A window applies to a day when its weekday bit is set: Monday is bit 7, Sunday bit 1, so for an ISO weekday `d`
test `mask & (1 << (8 - d))` (see [datapoints.md](datapoints.md#filter-timer-program)). Offer the temporary switch only while `FilterBetriebsart` is
`2`; otherwise offer the [filter mode](commands.md#filter-mode) instead.

## Light

- The tile can show on/off from `Uws1SchwimmbeckenEin` and the color of the active scene from
  `AppLichtBtnFarben` (offset `2 + 6 × LichtSzene`).
- With DMX, offer scenes and no dimmer; without DMX but `LichtDimmbar`, offer the dimmer.
- Selecting a scene does not switch the light on. Make that clear in the UI, or switch it on with a second command
  if your users expect it.

## Cover state

The controller reports only the last button pressed, so a client has to estimate the rest:

- Remember the time of every press you see (your own and those of other clients: each press arrives as its own
  message, even with the same value). Ignore `AppAbdeckung` inside a full state, which also contains
  `AbdeckungVorhanden`.
- A press of a direction starts a movement in that direction. Another press of the **same** direction within the
  travel time stops it (“partly open”).
- Without a stop, the movement ends after the travel time (let users set it; 150 s on one installation).
- If your client did not see the last press (it was not connected), you only know the last direction: show
  “open” or “closed” with an unknown time, not a movement.
- After the web app's stop frame (`[1,0,0,0,0,0,0]`), the cover keeps moving: the state is unknown.
- Lock the controls while `KomFehlerRolloansteuerung` or `AbdeckungZeitueberschreitung` is active or while
  disconnected. Never infer that the pool is safe from these estimates.

## Messages

- Faults and warnings are booleans, see [datapoints.md](datapoints.md#faults). Show active ones prominently, with
  the meaning in plain words.
- `Sammelstoerung` and `SammelWarnung` tell you that something is active even if your client does not know the
  datapoint yet.

## Testing

- Run the [simulator](../simulator/) and point your client at `127.0.0.1`.
- Use the recorded messages in [`examples/messages/`](../examples/messages/) as fixtures for parser tests.
- For live tests on a real controller, test one command at a time while watching the equipment, and never the
  cover with people nearby.

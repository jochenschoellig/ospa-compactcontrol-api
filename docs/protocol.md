# Protocol

How to connect to an Ospa-CompactControl® Web S, log in, stay connected and read its messages.
For what the datapoints mean see [datapoints.md](datapoints.md), for writing see [commands.md](commands.md).

## Overview

| Item | Value |
|---|---|
| Device | Ospa-CompactControl Web S (web app build target `CCS`) |
| Web app | `http://<controller-ip>/`: static files only, no REST API |
| API | **WebSocket** `ws://<controller-ip>:56525/user` |
| Encryption | None: plain `ws://` and `http://` |
| Messages | One flat JSON object per text frame |
| Login | Challenge-response with SHA-1; the password may be empty |
| Reading | The controller pushes all datapoints after the login, then only changes |
| Writing | Send a datapoint with its new value; the controller confirms by pushing it back |

Datapoint names are German, taken from the controller firmware (`TempIst_1_2` = actual temperature).
This documentation keeps the original names and explains them.

## Transport

- **Port 56525, path `/user`**: a standard RFC 6455 WebSocket. All data and commands go through it.
  The web app sends `Origin: http://<controller-ip>`. Whether the controller checks it is unknown; send it if your
  library allows.
- **Port 80**: the controller's own web app (`/`, `/assets/*.js`, `/assets/*.css`, `/manifest.json`, `/icons/*`).
  The server identifies as `Server: CPU482` and sends gzip-compressed files even when not asked to
  (use `curl --compressed`). It has no API.
- Closed on the tested installation: 443 (HTTPS), 502 (Modbus TCP), 1883 (MQTT). Modbus TCP reportedly needs a
  separate Ospa gateway.
- The connection is unencrypted. Platforms with transport security need an exception for the local network,
  e.g. `NSAllowsLocalNetworking` and `NSLocalNetworkUsageDescription` on Apple platforms.

## Discovery

The controller announces nothing: no mDNS/Bonjour, no SSDP was observed. Either let the user enter the IP address
(a DHCP reservation keeps it stable) or scan the local network:

1. For every host of the local IPv4 subnet, try a TCP connection to port 56525 (timeout about 1.5 s).
2. On an open port, open the WebSocket on `/user` and wait up to 3 s for the first frame.
3. A controller sends `{"accessKey": "…"}` immediately. Close the connection **without answering**.

This sends nothing to the controller but the handshake. With about 50 parallel attempts a /24 network takes a few
seconds. [`examples/python/ospa.py discover`](../examples/python/ospa.py) implements it.

## Session

```
Client                                      Controller
  |---- WebSocket handshake GET /user -------->|
  |<--- {"accessKey":"848873933"} -------------|  challenge
  |---- {"accessKeyBack":"c4b96d38…"} -------->|  answer
  |<--- {"accessAllowed":true} ----------------|  result
  |<--- {"m_TempIst_1_2":20.2, … 42 keys} -----|  full state, part 1
  |<--- {"m_ChlorozonAnlageStoerung2":…, 35} --|  full state, part 2
  |                                            |
  |---- {"code":200,"msg":"heartbeat"} ------->|  every 10 s, no answer
  |<--- {"m_TempIst_1_2":20.3} ----------------|  changes only
  |---- {"m_TempSoll_1":28} ------------------>|  a write
  |<--- {"m_TempSoll_1":28.0} -----------------|  its confirmation
```

1. Open the WebSocket.
2. The controller sends a challenge `{"accessKey": "<digits as a string>"}`.
3. Answer `{"accessKeyBack": "<hex>"}`, see [Authentication](#authentication).
4. The controller answers `{"accessAllowed": true}` or `{"accessAllowed": false}`.
5. After a successful login it sends the **full state** in two messages (77 datapoints, within about 40 ms).
6. From then on it sends **only changed datapoints**. A message holds one or more keys.

A complete recorded login is in [`examples/messages/login.jsonl`](../examples/messages/login.jsonl).

## Authentication

```
accessKeyBack = lowercase_hex( SHA1( accessKey + password ) )
```

- `accessKey` is the string from the challenge, `password` the controller password. Concatenate both as UTF-8
  strings without a separator.
- **No password set on the controller** (common): use the empty password, `SHA1(accessKey)`. The web app does this
  on page load, which is why most users never see a login.
- Wrong password: `{"accessAllowed": false}`. Stop and ask the user; do not retry in a loop.
- The web app sends its answer twice, 200 ms apart, when the user logs in manually. Once is enough.

Test vectors:

| accessKey | password | accessKeyBack |
|---|---|---|
| `848873933` | *(empty)* | `c4b96d3875475a4d957d1e25e5fb870ed3f6d739` |
| `848873933` | `secret` | `de59e196f6c9511eeaa186aede1b0108688d5bcd` |

The challenge is not random: it rose by about one per second over days, like a clock or uptime counter.
Together with SHA-1 and an unencrypted channel this protects very little; see [safety.md](safety.md#network-security).

## Heartbeat

Send every 10 seconds, like the web app:

```json
{"code":200,"msg":"heartbeat"}
```

The controller does not answer it. Whether it closes idle connections without heartbeat is unknown, so send it.

## Messages

- Every message is a flat JSON object in a text frame.
- **Datapoint keys start with `m_`**: `{"m_TempIst_1_2": 20.2}`. Strip the prefix to get the datapoint name
  (the web app does `key.substring(2)`).
- Keys without the prefix belong to the protocol: `accessKey`, `accessAllowed` (from the controller) and
  `accessKeyBack`, `code`/`msg` (from the client).
- Values are booleans, numbers, strings or arrays of integers. Numbers may arrive as `7.10`, `5.0` or `5`; parse
  them as numbers, not as strings.
- Keep a dictionary of all datapoints and **merge** every message into it. Never replace it with one message.
- A full state can arrive at any time, not only after your own login (see below).

The JSON Schema of a state message is [`spec/state.schema.json`](../spec/state.schema.json), the whole protocol
as AsyncAPI is [`spec/asyncapi.yaml`](../spec/asyncapi.yaml).

## Several clients

- Several clients can be connected at the same time (observed with a script next to the web app and with two scripts).
- **Every login sends the full state to all clients.** When anyone opens the web app or another client connects,
  every connected client receives both full-state messages again.
- **Every change is pushed to all clients**, no matter which client caused it. The controller does not say who
  sent a command.

## Reconnecting

The web app reconnects 3 seconds after a connection loss, without limit. Do the same, but not after
`accessAllowed: false`. After reconnecting you get a fresh full state.

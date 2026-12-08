# Protocol

How to connect to an Ospa-CompactControl Web S, log in, stay connected and read its messages.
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
  The web app sends `Origin: http://<controller-ip>`. The controller does not check it: the login works without an
  `Origin` header and with a foreign one.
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

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Controller
    rect rgba(127, 127, 127, 0.1)
        Note over C,S: Login
        C->>S: WebSocket handshake GET /user
        S->>C: challenge {"accessKey":"848873933"}
        C->>S: answer {"accessKeyBack":"c4b96d38…"}
        S->>C: result {"accessAllowed":true}
    end
    rect rgba(127, 127, 127, 0.1)
        Note over C,S: Full state, two messages within about 40 ms
        S->>C: {"m_TempIst_1_2":20.2, … 42 keys}
        S->>C: {"m_ChlorozonAnlageStoerung2":…, 35 keys}
    end
    loop every 10 s, no answer
        C-)S: {"code":200,"msg":"heartbeat"}
    end
    rect rgba(127, 127, 127, 0.1)
        Note over C,S: Then only changes
        S->>C: {"m_TempIst_1_2":20.3}
        C->>S: write {"m_TempSoll_1":28}
        S->>C: confirmation {"m_TempSoll_1":28.0}
    end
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

The controller does not answer it, but it needs it: **a connection from which the controller receives nothing
for about 5 minutes is closed** (TCP reset). In two tests a connection without heartbeat was closed after
4.6–5.3 minutes, while a connection next to it that sent a heartbeat every 30 s stayed open. Send it every
10 seconds like the web app; anything well below 5 minutes works.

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

- **At most four connections at the same time.** On the tested installation four clients were logged in at once;
  a fifth TCP connection to port 56525 was not accepted and timed out (tested twice). The limit counts every
  connection, including the web app and other apps *(inferred: the limit applies to TCP connections)*. Once a connection closed, a new one worked again at once.
- So **close connections you no longer need**, and do not keep several per client. A client that leaks
  connections can lock out the web app. A network scan (see [Discovery](#discovery)) also holds a connection for a
  moment.
- **Every login sends the full state to all clients.** When anyone opens the web app or another client connects,
  every connected client receives both full-state messages again.
- **Every change is pushed to all clients**, no matter which client caused it. The controller does not say who
  sent a command.

## Reconnecting

The web app reconnects 3 seconds after a connection loss, without limit. Do the same, but not after
`accessAllowed: false`. After reconnecting you get a fresh full state.

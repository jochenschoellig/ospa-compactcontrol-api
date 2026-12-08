# Ospa-CompactControl Web S – Local API

**Unofficial documentation of the local WebSocket API of the Ospa-CompactControl Web S pool controller**, for
everyone who wants to build their own app, Home Assistant integration or script for it.

Water values, messages, target temperature, filter pump, light scenes and cover: everything the controller's own
web app can do goes through one WebSocket on your local network. This repository explains it, with a
machine-readable spec, recorded messages, a dependency-free Python client and a simulator to test against.

> [!IMPORTANT]
> **Unofficial.** Ospa does not publish an API for this controller. Everything here was reverse engineered from the
> controller's built-in web app and from observing one installation. It may be incomplete or change with firmware
> updates. Not made, endorsed or supported by Ospa Schwimmbadtechnik. Ospa and CompactControl are trademarks of
> their respective owners.

> [!WARNING]
> **Commands switch real equipment**, including a motorized pool cover that can trap and drown people.
> Read [docs/safety.md](docs/safety.md) before you send anything.

## The API in one minute

| | |
|---|---|
| Endpoint | `ws://<controller-ip>:56525/user`, unencrypted, no discovery protocol |
| Messages | One flat JSON object per text frame |
| Login | Receive `{"accessKey":"848873933"}`, answer `{"accessKeyBack": sha1_hex(accessKey + password)}`, receive `{"accessAllowed":true}`. The password is often empty. |
| Reading | Then the full state arrives (77 datapoints in two messages), later only changes: `{"m_TempIst_1_2":20.3}`. Strip `m_`, merge into one dictionary. |
| Keep-alive | Send `{"code":200,"msg":"heartbeat"}` every 10 s. No answer, but without it the controller closes the connection after about 5 minutes. |
| Writing | Send a datapoint with its new value: `{"m_TempSoll_1":28.2}`. The controller confirms by pushing the value back to all clients. No error messages. |
| Datapoints | German names from the firmware: `TempIst_1_2` actual temperature, `WasserwerteGueltig` water values valid, `Uws1SchwimmbeckenEin` light on, … Each has a stable English key for your code: `water_temperature`, `water_values_valid`, `light`. |

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant S as Controller
    C->>S: WebSocket handshake GET /user
    S->>C: {"accessKey":"848873933"}
    C->>S: {"accessKeyBack":"c4b96d38…"}
    Note right of C: sha1("848873933" + password)
    S->>C: {"accessAllowed":true}
    S->>C: {"m_TempIst_1_2":20.2, …}
    Note over C,S: full state, 77 datapoints in 2 messages
    loop every 10 s
        C-)S: {"code":200,"msg":"heartbeat"}
    end
    S->>C: {"m_TempIst_1_2":20.3}
    Note over C,S: then only changes
    C->>S: {"m_TempSoll_1":28.2}
    S->>C: {"m_TempSoll_1":28.2}
    Note over C,S: a write, confirmed by the echo
```

## Quickstart

Python 3.9 or later, nothing to install:

```sh
git clone https://github.com/jochenschoellig/ospa-compactcontrol-api.git
cd ospa-compactcontrol-api

python3 examples/python/ospa.py discover            # find the controller on your network
python3 examples/python/ospa.py state 192.0.2.10    # print all datapoints as JSON (--keys: English keys)
python3 examples/python/ospa.py watch 192.0.2.10    # print changes live
```

No controller at hand, or about to test a write? Start the simulator and use `127.0.0.1`:

```sh
python3 simulator/ospa_simulator.py --summer
python3 examples/python/set_target_temperature.py 127.0.0.1 28.2
```

## Documentation

| | |
|---|---|
| [Protocol](docs/protocol.md) | Transport, discovery, login, heartbeat, messages, several clients |
| [Datapoints](docs/datapoints.md) | All 77 datapoints: water values, filter pump and timer program, light scenes, cover, faults, warnings |
| [Commands](docs/commands.md) | Every known write, which are verified, and how the controller confirms them |
| [Behavior](docs/behavior.md) | Timing and sequences: pump start and stop, settling water values, overrides |
| [Building a client](docs/client-guide.md) | Checklist, state model, reliable writes, filter pump status, cover state |
| [Safety](docs/safety.md) | Rules for writes, the cover, AI agents and network security |
| [Open questions](docs/open-questions.md) | What is not known yet |

## Machine-readable

| File | Content |
|---|---|
| [`spec/asyncapi.yaml`](spec/asyncapi.yaml) | The protocol as [AsyncAPI 3.0](https://www.asyncapi.com): messages, operations, commands |
| [`spec/state.schema.json`](spec/state.schema.json) | JSON Schema of a state message, every datapoint with type and meaning |
| [`spec/datapoints.json`](spec/datapoints.json) | The datapoint catalog: German name, English key, group, type, unit, writability, example |
| [`examples/messages/`](examples/messages/) | Recorded and reconstructed message sequences as JSON Lines, ready as test fixtures |
| [`llms.txt`](llms.txt) | Index for AI assistants and coding agents |

## Examples and tools

| | |
|---|---|
| [`examples/python/ospa.py`](examples/python/ospa.py) | Client in about 260 lines of standard library Python: WebSocket, login, heartbeat, state, discovery, confirmed writes |
| [`examples/python/set_target_temperature.py`](examples/python/set_target_temperature.py) | A complete write with confirmation |
| [`simulator/`](simulator/) | A simulated controller that behaves as documented, for tests without a pool |

## Built with this API

- [**Lido**](https://github.com/jochenschoellig/lido-app): native app for iPhone, iPad and Mac (Swift, SwiftUI).
  Its Swift package `OspaKit` is a complete client implementation.
- [**Ospa-CompactControl Web S for Home Assistant**](https://github.com/jochenschoellig/ha-ospa-compactcontrol):
  custom integration for the Home Assistant Marketplace (HACS). Water values, filter pump and mode, heating, faults;
  controls only behind an option.

Built something? Open a pull request to add it.

## Tested with

One Ospa-CompactControl Web S with the built-in web app 2.0.0 (build target `CCS`, March 2023), observed between
November and December 2026. Reports from other installations and firmware versions are very welcome, see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). The license covers this documentation and code. It grants no rights to the names Ospa and
CompactControl.

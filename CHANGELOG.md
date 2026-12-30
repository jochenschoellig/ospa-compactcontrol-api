# Changelog

Changes to the documented API knowledge, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed

- Filter mode write: the display also showed “Aus” after `{"m_FilterBetriebsart": 1}`.

## [0.6.0] - 2026-12-30

### Added

- Command: set the filter mode with `{"m_FilterBetriebsart": 0}` (on), `1` (off) or `2` (timer program), verified on
  a real controller. The web app never sends it; the controller and its display follow as when switching on the
  display. In `commands.md`, `spec/asyncapi.yaml` and the simulator.
- Behavior: a third filter backwash with the same sequence, and the refill after it; no other datapoint shown by the
  Home Assistant integration changed. How a client tells a backwash from a pump start, a pump stop and insufficient
  flow at the measuring cell.

### Changed

- `FilterBetriebsart` is no longer described as display-only; the client guide offers the filter mode when the
  temporary switch is locked.

## [0.5.0] - 2026-12-15

### Added

- Behavior: a second filter backwash a week later, with the same sequence, and how a client can recognize a running
  backwash; the backwash schedule is not among the datapoints.

## [0.4.0] - 2026-12-08

### Added

- Behavior: how the water values settle after the timer program's pump start on two days, including a second
  chlorine rise about 8 minutes after the start; fresh water refills after a pump start and after a filter
  backwash; how a filter backwash shows (`WasserwerteGueltig` false for three minutes while the pump runs); rare
  failures when reconnecting right after closing a connection.
- `FilterBetriebsart` values, observed on a real controller: `0` on (continuous), `1` off, `2` timer program, set on
  the controller's display. Changing to `1` resets `FilterpumpeVoruebergehendSchalten` to `0`. New in
  `spec/datapoints.json` as `enum`, in the behavior and the client guide.
- `HeizungEin` was only seen while the filter pump runs.
- README: link to the Home Assistant integration.

### Changed

- The session in the README and in `docs/protocol.md` is a Mermaid sequence diagram instead of ASCII art.

## [0.3.0] - 2026-12-03

### Added

- Every datapoint has a stable English key in snake_case (`water_temperature`, `target_temperature`, `light`, …)
  for integrations: in `spec/datapoints.json`, as a column in the datapoint tables and as `x-key` in
  `spec/state.schema.json`.
- Python client: `state` and `watch` print English keys with `--keys`.

## [0.2.0] - 2026-12-03

### Added

- The controller accepts at most four connections at the same time; a fifth TCP connection times out.
- The controller does not check the `Origin` header.
- The controller closes a connection after about 5 minutes without a message from the client; the heartbeat keeps
  it open.
- The weekday bits of the filter timer program: bit 7 is Monday, bit 1 is Sunday.
- Changes to the timer program made on the controller's display are not pushed; they arrive with the next full
  state.
- Simulator: at most four connections at once, and closes connections after 5 minutes without a message, like the
  real controller.

## [0.1.0] - 2026-12-02

### Added

- Protocol, datapoints, commands, behavior, client guide, safety and open questions, based on the reference written
  for the [Lido](https://github.com/jochenschoellig/lido-app) app.
- Machine-readable spec: AsyncAPI 3.0, JSON Schema of state messages, datapoint catalog.
- Recorded and reconstructed message sequences as JSON Lines.
- Dependency-free Python client with discovery, and a write example.
- Simulator of the controller for tests without a pool.
- `llms.txt` and `AGENTS.md` for AI assistants and coding agents.

### Verified on a real controller

- Writes: target temperature, light on/off, light scenes (select, get, preview, save, cancel), filter pump
  temporarily on/off, cover open/close. Pressing the same cover direction again stops it; the web app's stop frame
  does not.
- Light scene speed: 0 is slow, 255 is fast.

[Unreleased]: https://github.com/jochenschoellig/ospa-compactcontrol-api/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/jochenschoellig/ospa-compactcontrol-api/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/jochenschoellig/ospa-compactcontrol-api/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/jochenschoellig/ospa-compactcontrol-api/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/jochenschoellig/ospa-compactcontrol-api/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/jochenschoellig/ospa-compactcontrol-api/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/jochenschoellig/ospa-compactcontrol-api/releases/tag/v0.1.0

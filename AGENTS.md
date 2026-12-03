# AGENTS.md

Instructions for AI coding agents. Two cases: you are **using** this API to build a client, or you are
**maintaining** this repository.

## Using the API

- Start with [README.md](README.md) (“The API in one minute”), then [docs/protocol.md](docs/protocol.md),
  [docs/datapoints.md](docs/datapoints.md) and [docs/commands.md](docs/commands.md). The machine-readable
  versions are in [`spec/`](spec/): `asyncapi.yaml`, `state.schema.json`, `datapoints.json`.
- [`examples/python/ospa.py`](examples/python/ospa.py) is a complete, dependency-free reference client. Port it
  rather than guessing the protocol.
- Use [`examples/messages/`](examples/messages/) as test fixtures and [`simulator/`](simulator/) for integration
  tests.
- **Safety rules, not optional** ([docs/safety.md](docs/safety.md)):
  - Connecting, logging in, heartbeats and reading are fine.
  - **Never send an `m_` command to a real controller** unless the person you work for explicitly asked for that
    exact command. Test against the simulator instead.
  - **Never send cover commands (`AppAbdeckung`) on your own**, never expose them as a tool an agent can call
    without a human confirming each use, and never put them in automations. People can drown.
  - Only send commands listed in docs/commands.md, built exactly as documented.

## Maintaining this repository

- Language: English. Plain, short sentences; tables for reference material.
- **One place per fact.** Protocol in `docs/protocol.md`, datapoints in `spec/datapoints.json`, commands in
  `docs/commands.md`, timing in `docs/behavior.md`, client advice in `docs/client-guide.md`, unknowns in
  `docs/open-questions.md`. Link instead of repeating.
- **Datapoint tables and `spec/state.schema.json` are generated** from `spec/datapoints.json`. Edit the JSON, then
  run `python3 tools/generate.py`. CI runs `python3 tools/generate.py --check`.
- **Every datapoint has an English `key`** (snake_case, unique). Integrations use it as an identifier, so a
  published key never changes; renaming one is a MAJOR change. Give a new datapoint a key that says what it means,
  not a translation of the German parts.
- When a datapoint, command or behavior changes, update `spec/asyncapi.yaml` too, and add a line to
  `CHANGELOG.md` under `[Unreleased]`.
- Mark how certain a statement is: verified on a real controller, observed, *(inferred)*, or from the web app code
  only. Never present a guess as a fact. Move answered questions out of `docs/open-questions.md`.
- **No personal data**: no real IP or MAC addresses (use `192.0.2.10`, a documentation address), no serial
  numbers, names, e-mail addresses or raw recordings of a real installation. `captures/` is ignored by Git for
  that reason.
- Examples and tools: Python 3.9+, standard library only. After a change, run the simulator and the examples
  against it (see `.github/workflows/check.yml`).

## Versions and releases

- **Semantic Versioning** for the documented knowledge and the specs, `0.x` for now:
  - **PATCH**: corrections and wording.
  - **MINOR**: new knowledge, e.g. a newly verified command, a clarified datapoint, new examples or tools.
  - **MAJOR**: changes users of the specs must adapt to, e.g. renamed fields in `spec/datapoints.json`, in the
    JSON Schema or in `spec/asyncapi.yaml`.
- Release only for real news, not after every commit. Until then, changes collect under `[Unreleased]` in
  `CHANGELOG.md`.
- **Releasing `X.Y.Z`**: move `[Unreleased]` into `## [X.Y.Z] - <date>` and update the compare links at the
  bottom; set `info.version` in `spec/asyncapi.yaml` to `X.Y.Z` (`tools/generate.py --check` verifies that it
  matches the latest version in the changelog); commit to `main`; then
  `git tag -a vX.Y.Z -m "X.Y.Z"`, `git push origin vX.Y.Z` and
  `gh release create vX.Y.Z --title "X.Y.Z" --notes "$(python3 -I tools/changelog_section.py X.Y.Z)"`.

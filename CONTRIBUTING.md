# Contributing

Everything here comes from one installation. Observations from yours make the documentation better for everyone.

## Reporting an observation

Open an issue with:

- **What you observed**: the messages (as JSON), what you did, what happened at the pool.
- **Your setup**: controller model, the web app version (shown in the web app under “About”/“Über”), which
  equipment is installed (DMX light, cover, salt electrolysis, surge tank …).
- **How certain it is**: seen once, reproducible, confirmed at the pool or on the controller display.

**Remove private data first**: IP and MAC addresses, the installation name if it identifies you, passwords.
Use `192.0.2.10` as the example address.

Especially welcome: answers to the [open questions](docs/open-questions.md), other firmware versions, and the
⚠️ unverified commands in [docs/commands.md](docs/commands.md).

## Recording messages

Reading is safe: `python3 examples/python/ospa.py watch <ip>` prints every message with a timestamp while you use
the web app or the controller display. **Do not experiment with commands on a pool people use**, and never with the
cover. See [docs/safety.md](docs/safety.md).

## Changing the documentation

- Datapoints live in [`spec/datapoints.json`](spec/datapoints.json). Edit it and run `python3 tools/generate.py`;
  the tables in `docs/datapoints.md` and `spec/state.schema.json` are generated. A new datapoint needs an English
  `key` in snake_case; existing keys never change.
- Keep each fact in one place and link to it (see [AGENTS.md](AGENTS.md)).
- Add a line to [CHANGELOG.md](CHANGELOG.md) under `[Unreleased]`.
- Python examples and tools use the standard library only and run on Python 3.9+.

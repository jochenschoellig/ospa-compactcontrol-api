# Safety

The controller switches real equipment: filter pump, heating, fresh water, lights and a **motorized pool cover**.
There is no official API, no error reporting and no undo. Build accordingly.

## Rules for every client

1. **Read first.** Get connecting, logging in and reading working before you write anything.
2. **Test writes against the [simulator](../simulator/)**, not against a pool.
3. **Send only commands from [commands.md](commands.md)**, built exactly as documented. Keep them in one place in
   your code (a closed list), so nothing else can be sent by accident.
4. **Wait for the confirmation** of every write and show a failure if it does not come.
5. **Never write datapoints the web app does not write** (target pH, redox, chlorine, the filter program) on a pool
   people use.
6. **Respect locks**: no filter override unless `FilterBetriebsart` is `2`; no cover command while
   `KomFehlerRolloansteuerung` or `AbdeckungZeitueberschreitung` is active.

## The cover

A moving cover can trap swimmers under it. **People can drown.** The controller's web app shows a warning and asks
for confirmation before it moves the cover.

- **Only on a direct action of a person who can see the pool.** No automations, schedules, scenes, voice
  assistants, widgets, shortcuts, notifications with actions or remote access.
- **Make it hard to trigger by accident**: show a warning, and require a confirmation or a press and hold
  (e.g. 2 seconds) instead of a tap.
- **Know how to stop it**: send the same direction again. The web app's stop frame does **not** stop the cover.
- **The controller does not report whether the cover moves or where it is.** Do not show a position as if it was
  measured.
- Never test cover commands with people in or near the pool.

## AI agents and automation

If you are an AI agent, or build one: you may connect, log in, send heartbeats and read. **Do not send any
`m_` command to a real controller unless the person you work for explicitly asked for that exact command.**
Never send a cover command on your own initiative, and never include cover control in tools an agent can call
without a human confirming each use.

## Network security

- The controller uses unencrypted `ws://` and `http://`, SHA-1 over a predictable challenge, and often no password.
  Anyone on the local network can control it.
- **Never expose ports 80 or 56525 to the internet** (no port forwarding). Use a VPN for remote access.
- Keep the controller in a trusted network or a separate VLAN for IoT devices.
- Store the password in the platform's secure storage (Keychain, Credential Manager), not in plain files.

## Liability

This documentation is unofficial, comes without warranty and may be wrong for your installation or firmware.
You are responsible for what your client sends to your controller.

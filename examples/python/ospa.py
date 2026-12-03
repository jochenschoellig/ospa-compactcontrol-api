#!/usr/bin/env python3
"""Minimal client for the Ospa-CompactControl Web S. Standard library only, Python 3.9+.

    python3 ospa.py discover                 find controllers on the local network
    python3 ospa.py state 192.0.2.10         log in, print the full state as JSON, exit
    python3 ospa.py watch 192.0.2.10         print every change as it arrives (Ctrl-C to stop)

Password: --password or the environment variable OSPA_PASSWORD; empty if neither is set.

The command line tool only reads. Code that imports this module can write with
Connection.write(), see set_target_temperature.py. Read ../../docs/safety.md first.
"""
import argparse
import base64
import concurrent.futures
import hashlib
import ipaddress
import json
import os
import socket
import struct
import sys
import time

PORT = 56525
PATH = "/user"
HEARTBEAT = json.dumps({"code": 200, "msg": "heartbeat"}, separators=(",", ":"))
HEARTBEAT_INTERVAL = 10.0


class LoginRefused(Exception):
    """The controller answered accessAllowed: false (wrong password)."""


# --- WebSocket (RFC 6455), just enough for this controller -------------------------------------------------------

class WebSocket:
    def __init__(self, host, port=PORT, path=PATH, timeout=5.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (
            f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nOrigin: http://{host}\r\n\r\n"
        )
        self.sock.sendall(request.encode())
        self.buffer = b""
        while b"\r\n\r\n" not in self.buffer:
            self._fill()
        head, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
        lines = head.decode(errors="replace").split("\r\n")
        if " 101 " not in lines[0] + " ":
            raise ConnectionError(f"no WebSocket upgrade: {lines[0]}")
        expected = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest())
        headers = {k.strip().lower(): v.strip() for k, _, v in (line.partition(":") for line in lines[1:])}
        if headers.get("sec-websocket-accept", "").encode() != expected:
            raise ConnectionError("invalid Sec-WebSocket-Accept")

    def _fill(self):
        chunk = self.sock.recv(65536)
        if not chunk:
            raise ConnectionError("connection closed")
        self.buffer += chunk

    def _need(self, n):
        while len(self.buffer) < n:
            self._fill()

    def send_text(self, text):
        self._send(0x1, text.encode())

    def _send(self, opcode, payload):
        header = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)  # clients must mask every frame
        self.sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def receive_text(self, timeout):
        """Returns the next text message, or None after `timeout` seconds without one."""
        self.sock.settimeout(timeout)
        message = b""
        try:
            while True:
                self._need(2)
                fin, opcode = self.buffer[0] & 0x80, self.buffer[0] & 0x0F
                n, pos = self.buffer[1] & 0x7F, 2
                if n == 126:
                    self._need(4)
                    n, pos = struct.unpack(">H", self.buffer[2:4])[0], 4
                elif n == 127:
                    self._need(10)
                    n, pos = struct.unpack(">Q", self.buffer[2:10])[0], 10
                self._need(pos + n)  # frames from a server are not masked
                payload, self.buffer = self.buffer[pos:pos + n], self.buffer[pos + n:]
                if opcode == 0x8:
                    raise ConnectionError("closed by the controller")
                if opcode == 0x9:
                    self._send(0xA, payload)
                    continue
                if opcode in (0x0, 0x1):
                    message += payload
                    if fin:
                        return message.decode()
        except socket.timeout:
            return None

    def close(self):
        try:
            self._send(0x8, b"")
        except OSError:
            pass
        self.sock.close()


# --- Ospa protocol ---------------------------------------------------------------------------------------------

def access_key_back(access_key, password=""):
    """The login answer: lowercase hex SHA-1 of the challenge followed by the password."""
    return hashlib.sha1((access_key + password).encode("utf-8")).hexdigest()


class Connection:
    """A logged-in connection. `state` holds every datapoint without the m_ prefix."""

    def __init__(self, host, password=""):
        self.ws = WebSocket(host)
        self.state = {}
        self.last_heartbeat = time.monotonic()
        challenge = json.loads(self.ws.receive_text(timeout=5) or "{}")
        if "accessKey" not in challenge:
            raise ConnectionError(f"no login challenge: {challenge}")
        self.ws.send_text(json.dumps({"accessKeyBack": access_key_back(challenge["accessKey"], password)}))
        while True:
            reply = self.ws.receive_text(timeout=5)
            if reply is None:
                raise ConnectionError("no login result")
            reply = json.loads(reply)
            if "accessAllowed" in reply:
                if not reply["accessAllowed"]:
                    raise LoginRefused("wrong password")
                return

    def messages(self, timeout=None):
        """Yields every state message (a dict with m_ keys) and merges it into `state`. Sends the heartbeat.
        With a timeout, stops after that many seconds without a message."""
        while True:
            wait = max(0.0, self.last_heartbeat + HEARTBEAT_INTERVAL - time.monotonic())
            text = self.ws.receive_text(timeout=min(wait, timeout) if timeout is not None else wait)
            if time.monotonic() - self.last_heartbeat >= HEARTBEAT_INTERVAL:
                self.ws.send_text(HEARTBEAT)
                self.last_heartbeat = time.monotonic()
            if text is None:
                if timeout is not None and wait >= timeout:
                    return
                continue
            message = json.loads(text)
            self.state.update({key[2:]: value for key, value in message.items() if key.startswith("m_")})
            yield message

    def read_full_state(self):
        """Collects the full state that follows the login and returns `state`."""
        for _ in self.messages(timeout=1.0):
            pass
        return self.state

    def write(self, datapoint, value, confirm=lambda reported: True, timeout=5.0):
        """Sends one datapoint and waits until the controller reports a value that `confirm` accepts.
        Returns the reported value, raises TimeoutError otherwise. This switches real equipment."""
        self.ws.send_text(json.dumps({"m_" + datapoint: value}, separators=(",", ":")))
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for message in self.messages(timeout=max(0.01, deadline - time.monotonic())):
                key = "m_" + datapoint
                if key in message and confirm(message[key]):
                    return message[key]
                if time.monotonic() >= deadline:
                    break
        raise TimeoutError(f"{datapoint} was not confirmed within {timeout} s")

    def close(self):
        self.ws.close()


# --- Discovery -------------------------------------------------------------------------------------------------

def local_network():
    """The /24 around this computer's IPv4 address in the local network."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))  # selects a route, sends nothing
        address = probe.getsockname()[0]
    finally:
        probe.close()
    return ipaddress.ip_network(f"{address}/24", strict=False)


def is_controller(host):
    """True if the host sends an Ospa login challenge. Answers nothing."""
    try:
        socket.create_connection((host, PORT), timeout=1.5).close()
        ws = WebSocket(host, timeout=3)
        try:
            text = ws.receive_text(timeout=3)
            return text is not None and "accessKey" in json.loads(text)
        finally:
            ws.close()
    except (OSError, ValueError, ConnectionError):
        return False


def discover(network=None):
    network = network or local_network()
    hosts = [str(h) for h in network.hosts()]
    with concurrent.futures.ThreadPoolExecutor(max_workers=48) as pool:
        return [h for h, found in zip(hosts, pool.map(is_controller, hosts)) if found]


# --- Command line ----------------------------------------------------------------------------------------------

def english(state):
    """Renames the datapoints to the English keys of spec/datapoints.json (unknown names stay as they are)."""
    catalog = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "spec", "datapoints.json")
    with open(catalog, encoding="utf-8") as file:
        keys = {dp["name"]: dp["key"] for dp in json.load(file)["datapoints"]}
    return {keys.get(name, name): value for name, value in state.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("discover", help="find controllers on the local network")
    find.add_argument("--network", help="e.g. 192.168.1.0/24 (default: the /24 of this computer)")
    for name, help_text in (("state", "print the full state as JSON"), ("watch", "print changes as they arrive")):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("host")
        command.add_argument("--password", default=os.environ.get("OSPA_PASSWORD", ""))
        command.add_argument("--keys", action="store_true", help="English keys from spec/datapoints.json")
    args = parser.parse_args()

    if args.command == "discover":
        network = ipaddress.ip_network(args.network, strict=False) if args.network else local_network()
        print(f"searching {network} …", file=sys.stderr)
        found = discover(network)
        print("\n".join(found) if found else "no controller found")
        return

    try:
        connection = Connection(args.host, args.password)
    except LoginRefused:
        sys.exit("login refused: wrong password (use --password or OSPA_PASSWORD)")
    try:
        state = connection.read_full_state()
        if args.command == "state":
            print(json.dumps(english(state) if args.keys else state, indent=2, ensure_ascii=False))
            return
        valid = "valid" if state.get("WasserwerteGueltig") else "not valid, pump off"
        print(f"{state.get('Anlagenname', '?')}: {len(state)} datapoints, water values {valid}", file=sys.stderr)
        for message in connection.messages():
            if args.keys:
                message = english({key[2:]: value for key, value in message.items() if key.startswith("m_")})
            print(time.strftime("%H:%M:%S"), json.dumps(message, ensure_ascii=False), flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        connection.close()


if __name__ == "__main__":
    main()

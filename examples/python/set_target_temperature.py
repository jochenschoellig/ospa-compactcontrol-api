#!/usr/bin/env python3
"""Example of a write: set the pool's target temperature and wait for the controller to confirm it.

    python3 set_target_temperature.py 127.0.0.1 28.2       against the simulator
    python3 set_target_temperature.py 192.0.2.10 28.2      against a real controller (asks first)

This changes a real setting of a real pool. Try it against ../../simulator first.
"""
import argparse
import os
import sys

from ospa import Connection, LoginRefused

STEP = 0.2
RANGE = (3.0, 38.0)


def normalized(value):
    """Clamp to 3–38 °C and round to the 0.2 °C grid without floating point noise (28.200000000000003)."""
    value = min(max(value, RANGE[0]), RANGE[1])
    return round(round(value / STEP) * STEP, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("host")
    parser.add_argument("temperature", type=float)
    parser.add_argument("--password", default=os.environ.get("OSPA_PASSWORD", ""))
    parser.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    args = parser.parse_args()

    target = normalized(args.temperature)
    try:
        connection = Connection(args.host, args.password)
    except LoginRefused:
        sys.exit("login refused: wrong password")
    try:
        state = connection.read_full_state()
        current = state.get("TempSoll_1")
        print(f"{state.get('Anlagenname', args.host)}: target temperature {current} °C → {target} °C")
        if not args.yes and input("Send? [y/N] ").strip().lower() != "y":
            print("nothing sent")
            return
        # int for whole numbers, like the web app's JSON.stringify: 28 rather than 28.0 (both are accepted)
        value = int(target) if target == int(target) else target
        reported = connection.write("TempSoll_1", value, confirm=lambda v: abs(v - target) < 0.05)
        print(f"confirmed: {reported} °C")
    except TimeoutError as error:
        sys.exit(f"not confirmed: {error}. The controller reports {connection.state.get('TempSoll_1')} °C.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()

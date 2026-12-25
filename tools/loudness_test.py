"""Alarm rounds for the loudness measurement (T6 in docs/validation_plan.md).

Run from the laptop while the person with the sound level meter sits 3 m
from the wrist unit. The boot unit is powered and lies still, so the wrist
unit goes through quiet, pre-alarm and full alarm by itself. After each
alarm the wrist unit is restarted from here over USB, which silences it and
starts the next round.

    python3 tools/loudness_test.py --port /dev/ttyUSB0

Each round: about 20 s quiet (background reading), 10 s of pre-alarm beeps,
then the full alarm for --alarm-s seconds (alarm reading). The times of every
round go to data/kit_runs/t6_loudness/; the readings are added to the run log
by hand afterwards.
"""
import argparse
import csv
import datetime
import re
import sys
import time
from pathlib import Path

import serial

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data" / "kit_runs" / "t6_loudness"
MODE = re.compile(rb"# SAATHI wrist link (\S+) .* ms (.+?) still ")


def restart(port):
    """Pulse the reset line of the wrist unit, as the upload tool does."""
    port.dtr = False
    port.rts = True
    time.sleep(0.1)
    port.rts = False
    port.reset_input_buffer()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--alarm-s", type=float, default=30, help="how long each full alarm sounds")
    args = ap.parse_args()

    port = serial.Serial(args.port, 460800, timeout=0.2)
    began = time.monotonic()
    rows = []

    def clock():
        return time.monotonic() - began

    def say(text):
        print(f"{clock():6.1f} s  {text}", flush=True)

    for number in range(1, args.rounds + 1):
        restart(port)
        say(f"round {number}: wrist unit restarted, quiet")
        mode, started, alarm_at = None, clock(), None
        while True:
            line = port.readline()
            found = MODE.search(line)
            if found:
                link, now = found.group(1).decode(), found.group(2).decode()
                if link != "ok" and clock() - started > 8:
                    sys.exit("The wrist unit has no signal from the boot unit. Is the boot unit powered?")
                if now != mode:
                    mode = now
                    say(f"round {number}: {mode}")
                    rows.append([number, round(clock(), 1), mode])
                    if mode == "ALARM":
                        alarm_at = clock()
            if alarm_at is not None and clock() - alarm_at >= args.alarm_s:
                break
            if alarm_at is None and clock() - started > 150:
                restart(port)
                sys.exit("No alarm within 150 s. Is the shoe lying still?")
    restart(port)
    say("finished, wrist unit restarted")

    FOLDER.mkdir(parents=True, exist_ok=True)
    name = FOLDER / f"loudness_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(name, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["round", "t_s", "mode"])
        writer.writerows(rows)
    print(f"Times written to {name.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

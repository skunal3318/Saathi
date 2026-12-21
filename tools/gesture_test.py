"""Glove gesture trials for the wrist unit (T5 in docs/validation_plan.md).

The wrist firmware prints a line on USB for every swipe and every hold it
recognises. This script asks for one gesture at a time, listens for that
line, and scores each trial as recognised, missed or wrong.

    python3 tools/gesture_test.py bare
    python3 tools/gesture_test.py leather --port /dev/ttyUSB0

Plug in the wrist unit only. Leave the boot unit switched off: the wrist
unit then waits for it, and no alarm can start in the middle of the trials.
One file per condition goes to data/kit_runs/t5_gestures/, and one line to
data/kit_runs/run_log.csv.
"""
import argparse
import csv
import datetime
import sys
import time
from pathlib import Path

import serial

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "kit_runs"
LOG_COLUMNS = ["date", "test", "run", "wearer", "route", "true_length_m", "end_offset_m",
               "floor_true", "recording", "notes"]

SWIPE_WAIT_S = 3.0   # time allowed for one swipe after the prompt
HOLD_WAIT_S = 6.0    # a hold is recognised after three seconds over the sensor
SETTLE_S = 1.0       # pause after a trial, also catches a double count


class Wrist:
    """Lines from the wrist unit, reduced to the gestures and the proximity."""

    def __init__(self, port):
        self.port = port
        self.buffer = b""
        self.status_seen = False
        self.proximity = None

    def gestures(self, seconds, stop_on=None):
        """Gestures heard in the next `seconds`; returns early on `stop_on`."""
        heard = []
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.buffer += self.port.read(256)
            *lines, self.buffer = self.buffer.split(b"\n")
            for raw in lines:
                words = raw.decode("ascii", "replace").split()
                if words[:3] == ["#", "SAATHI", "glove"] and len(words) >= 4:
                    heard.append(words[3])
                elif words[:4] == ["#", "SAATHI", "wrist", "link"]:
                    self.status_seen = True
                    if "prox" in words[:-1]:
                        self.proximity = words[words.index("prox") + 1]
            if stop_on and stop_on in heard:
                break
        return heard


def trial(wrist, kind, wait):
    heard = wrist.gestures(wait, stop_on=kind)
    if kind in heard:  # anything extra in the next second is a double count
        heard += wrist.gestures(SETTLE_S)
    if heard == [kind]:
        return "recognised", heard
    return ("missed" if not heard else "wrong"), heard


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("condition", help="what is on the hand: bare, leather, thick ...")
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--swipes", type=int, default=50)
    ap.add_argument("--holds", type=int, default=20)
    ap.add_argument("--wearer", default="KY")
    args = ap.parse_args()

    port = serial.Serial(args.port, 460800, timeout=0.05)
    wrist = Wrist(port)
    print("Waiting for the wrist unit ...")
    wrist.gestures(6)
    if not wrist.status_seen:
        sys.exit(f"Nothing from the wrist unit on {args.port}. Is this the right port, "
                 "and does it have the current wrist firmware?")
    print(f"Wrist unit found, proximity with nothing over it: {wrist.proximity}")
    print(f"\n{args.swipes} swipes, then {args.holds} holds. Keep the hand well away between prompts.")
    input("Press Enter when ready. ")
    wrist.gestures(1.5)  # drop whatever the hand did on its way to the keyboard

    results = []
    began = time.monotonic()
    try:
        for kind, count, wait, ask in (("swipe", args.swipes, SWIPE_WAIT_S, "SWIPE now"),
                                       ("hold", args.holds, HOLD_WAIT_S, "HOLD over the sensor")):
            if kind == "hold" and count:
                print("\nNow the holds: keep the hand over the sensor until this screen says so.")
                wrist.gestures(3)
            for i in range(1, count + 1):
                print(f"\a{kind} {i:2d}/{count}  {ask} ... ", end="", flush=True)
                result, heard = trial(wrist, kind, wait)
                shown = "ok" if result == "recognised" else f"{result.upper()} {' '.join(heard)}"
                print(shown + ("   (take the hand away)" if kind == "hold" else ""))
                results.append([kind, i, round(time.monotonic() - began, 2), result, " ".join(heard)])
                # After a hold the hand has to leave before the next prompt.
                wrist.gestures(3.0 if kind == "hold" else 0.5)
    except KeyboardInterrupt:
        print("\nStopped early; the trials done so far are kept.")
    if not results:
        sys.exit("No trials done; nothing logged.")

    def score(kind):
        rows = [r for r in results if r[0] == kind]
        return rows, sum(r[3] == "recognised" for r in rows)

    summary = []
    print()
    for kind in ("swipe", "hold"):
        rows, good = score(kind)
        if rows:
            missed = sum(r[3] == "missed" for r in rows)
            wrong = len(rows) - good - missed
            text = (f"{kind}s {good}/{len(rows)} recognised ({100 * good / len(rows):.0f} %), "
                    f"{missed} missed, {wrong} wrong")
            print(text)
            summary.append(text)

    folder = RUNS / "t5_gestures"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"gestures_{args.condition}_{stamp}"
    with open(folder / f"{name}.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["kind", "trial", "t_s", "result", "heard"])
        writer.writerows(results)

    try:
        notes = input("Notes (Enter for none): ").strip()
    except (KeyboardInterrupt, EOFError):
        notes = ""
        print()
    log = RUNS / "run_log.csv"
    rows = []
    if log.exists():
        with open(log, newline="") as f:
            rows = list(csv.DictReader(f))
    number = 1 + sum(r["test"] == "t5_gestures" for r in rows)
    with open(log, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        if not rows:
            writer.writeheader()
        writer.writerow({
            "date": datetime.date.today().isoformat(), "test": "t5_gestures", "run": number,
            "wearer": args.wearer, "route": args.condition, "recording": name,
            "notes": "; ".join(summary + ([notes] if notes else [])),
        })
    print(f"Logged as t5_gestures run {number}: {folder.relative_to(ROOT)}/{name}.csv")


if __name__ == "__main__":
    main()

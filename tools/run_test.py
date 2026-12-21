"""One validation run from start to finish (see docs/validation_plan.md).

Starts the dashboard, and when its window is closed moves the four recording
files into data/kit_runs/<test>/, asks for the two things only the walker
knows, and adds a line to data/kit_runs/run_log.csv.

    python3 tools/run_test.py t3_stairs --route "home stairs, 7 risers" --floor-true 0
    python3 tools/run_test.py t1_loop --route "hall rectangle" --length 40

Before pressing Enter on this command: stand on the start mark and restart
the boot unit (EN button). Then stand still until the wrist unit beeps.
"""
import argparse
import csv
import datetime
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "data" / "live"
RUNS = ROOT / "data" / "kit_runs"
LOG_COLUMNS = ["date", "test", "run", "wearer", "route", "true_length_m", "end_offset_m",
               "floor_true", "recording", "notes"]


def last_row(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return rows[-1] if rows else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("test", help="folder name for this test, for example t1_loop")
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--rise", default="1.32", help="height of one flight of stairs, m")
    ap.add_argument("--forward-deg", default="-115")
    ap.add_argument("--wearer", default="KY")
    ap.add_argument("--route", default="")
    ap.add_argument("--length", default="", help="measured route length, m")
    ap.add_argument("--floor-true", default="", help="floor the run really ended on")
    args = ap.parse_args()

    LIVE.mkdir(parents=True, exist_ok=True)
    before = set(LIVE.glob("live_*"))
    subprocess.run([sys.executable, "-u", str(ROOT / "dashboard" / "saathi_dashboard.py"),
                    "--port", args.port, "--rise", args.rise, "--forward-deg", args.forward_deg])
    new = sorted(set(LIVE.glob("live_*")) - before)
    if not new:
        sys.exit("No recording was written; nothing logged.")

    folder = RUNS / args.test
    folder.mkdir(parents=True, exist_ok=True)
    for path in new:
        path.rename(folder / path.name)
    recording = min(p.name for p in new).removesuffix(".csv")

    wearable = folder / f"{recording}_wearable.csv"
    row = last_row(wearable) if wearable.exists() else None
    if row:
        print(f"\nLaptop:   x {row['laptop_x']}  y {row['laptop_y']}  floor {row['laptop_floor']}")
        print(f"Wearable: x {row['x']}  y {row['y']}  floor {row['floor']}  steps {row['steps']}  "
              f"path {row['path']} m  {row['cue']}  gap {row['gap']}  dropped {row['dropped']}")
    else:
        print("\nNo report from the wearable in this recording.")

    # Ctrl+C at the questions must not lose the run: it is logged with what
    # is known. No run is left out of the log.
    offset = notes = ""
    try:
        offset = input("\nDistance from the start mark to where the foot stopped, in m "
                       "(Enter if not measured): ").strip()
        notes = input("Notes (Enter for none): ").strip()
    except (KeyboardInterrupt, EOFError):
        notes = "questions skipped"
        print()

    log = RUNS / "run_log.csv"
    rows = []
    if log.exists():
        with open(log, newline="") as f:
            rows = list(csv.DictReader(f))
    number = 1 + sum(r["test"] == args.test for r in rows)
    with open(log, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        if not rows:
            writer.writeheader()
        writer.writerow({
            "date": datetime.date.today().isoformat(), "test": args.test, "run": number,
            "wearer": args.wearer, "route": args.route, "true_length_m": args.length,
            "end_offset_m": offset, "floor_true": args.floor_true, "recording": recording,
            "notes": notes,
        })
    print(f"Logged as {args.test} run {number}: {folder.relative_to(ROOT)}/{recording}")


if __name__ == "__main__":
    main()

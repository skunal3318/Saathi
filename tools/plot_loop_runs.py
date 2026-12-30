"""Plot the nine counted rectangle runs from data/kit_runs/t1_loop.

Each panel is the track computed on the boot unit, as logged twice a second in
the recording's _wearable.csv file, with the start and the end marked.

Usage:  python3 tools/plot_loop_runs.py            (writes blog/saathi_loop_runs.png)
"""
import csv
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(REPO, "data", "kit_runs")


def counted_runs():
    with open(os.path.join(RUNS, "run_log.csv"), newline="") as f:
        for row in csv.DictReader(f):
            if row["test"] == "t1_loop" and row["notes"].startswith("5 laps"):
                yield row


def track(recording):
    xs, ys = [], []
    with open(os.path.join(RUNS, "t1_loop", recording + "_wearable.csv"), newline="") as f:
        for row in csv.DictReader(f):
            xs.append(float(row["x"]))
            ys.append(float(row["y"]))
    return xs, ys


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "blog", "saathi_loop_runs.png")
    runs = list(counted_runs())
    fig, axes = plt.subplots(3, 3, figsize=(10, 9.4), sharex=True, sharey=True)
    for ax, row in zip(axes.flat, runs):
        xs, ys = track(row["recording"])
        end = math.hypot(xs[-1], ys[-1])
        ax.plot(xs, ys, color="#1f5fa8", lw=0.9)
        ax.plot(0, 0, "s", color="#1a8f5a", ms=8, label="start")
        ax.plot(xs[-1], ys[-1], "o", color="#d1442f", ms=7, label="end")
        direction = "anticlockwise" if "anticlockwise" in row["route"] else "clockwise"
        ax.set_title(f"run {row['run']}, {direction}: {end:.2f} m", fontsize=10)
        ax.set_aspect("equal")
        ax.grid(color="0.9")
    for ax in axes[-1]:
        ax.set_xlabel("metres")
    for ax in axes[:, 0]:
        ax.set_ylabel("metres")
    axes[0, 0].legend(loc="best", fontsize=8)
    fig.suptitle("Five laps of a 2.4 m by 1.04 m rectangle, position computed on the boot unit.\n"
                 "Above each run: its distance from the start at the end.", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out, dpi=160)
    print("wrote", out)


if __name__ == "__main__":
    main()

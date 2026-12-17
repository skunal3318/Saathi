"""Play a recording as if it were a wearable on a serial port.

Lets the dashboard's live mode, the link check and the logging be tried with
no hardware. The recording is sent in real time in the wearable's own packet
format, including the position report the wearable would compute, on a
pseudo-terminal whose name is printed at the start:

    python3 tools/fake_wearable.py data/replay_demo/walk_combined.csv
    (in a second terminal)
    python3 -u dashboard/saathi_dashboard.py --port /dev/pts/N --rise 1.32

Linux and macOS only. --speed 4 plays four times faster.
"""
import argparse
import math
import os
import pty
import struct
import sys
import time
import tty
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from drivers import HEADER, NAV, SAMPLE  # noqa: E402
from saathi_rt import SaathiFilter  # noqa: E402


def rows(path):
    with open(path) as source:
        next(source)
        for line in source:
            parts = line.rstrip("\n").split(",")
            try:
                values = [float(x) for x in parts[1:8]]
            except ValueError:
                continue
            baro = None
            if len(parts) >= 12 and parts[10]:
                baro = (float(parts[10]), float(parts[11]))
            yield values, baro


def hexline(prefix, body):
    return prefix + (body + struct.pack("<I", zlib.crc32(body))).hex().encode() + b"\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("recording")
    ap.add_argument("--speed", type=float, default=1.0)
    args = ap.parse_args()

    master, slave = pty.openpty()
    tty.setraw(slave)
    os.set_blocking(master, False)
    print("Serial port:", os.ttyname(slave), flush=True)
    print("Start the dashboard or tools/check_link.py on that port. Ctrl+C to stop.", flush=True)

    def send(data):
        try:
            os.write(master, data)
        except BlockingIOError:
            pass                    # nobody is reading; drop it like a real port would

    session, number, report = 0x5AA7141, 0, 0
    baro_count, baro_us, pressure, temp10 = 0, 0, 0, 0
    nav = SaathiFilter(None)
    block, first_seq = [], 0
    start = time.monotonic()
    t0 = None
    try:
        for n, (v, baro) in enumerate(rows(args.recording)):
            t0 = v[0] if t0 is None else t0
            us = round((v[0] - t0) * 1e6) & 0xFFFFFFFF
            wait = (v[0] - t0) / args.speed - (time.monotonic() - start)
            if wait > 0:
                time.sleep(wait)
            a = [max(-32768, min(32767, round(x * 2048 / 9.80665))) for x in v[1:4]]
            g = [max(-32768, min(32767, round(math.degrees(x) * 16.4))) for x in v[4:7]]
            nav.update((v[0] - t0), np.array(a) * 9.80665 / 2048, np.radians(np.array(g) / 16.4))
            if baro:
                baro_count += 1
                baro_us, pressure, temp10 = us, round(baro[0]), round(baro[1] * 10)
            if not block:
                first_seq = n
            block.append(SAMPLE.pack(us, *a, *g))
            if len(block) == 10:
                head = HEADER.pack(0x5341, 2, 0, session, number, first_seq, baro_count, baro_us,
                                   pressure, temp10, 0)
                send(hexline(b"@", head + b"".join(block)))
                number += 1
                block = []
            if n % 100 == 99:
                s = nav.status()
                flags = 1 if s["state"] == "NAV" else 0
                body = NAV.pack(0x4E53, 1, flags, session, report, us, round(s["x"] * 100),
                                round(s["y"] * 100), round(s["distance"] * 100),
                                round(s["height"] * 100), s["floor"], 0, s["steps"], 0, 0,
                                max(0, len(nav.trail) - 1) & 0xFFFF, 0, 0)
                send(hexline(b"$", body))
                report += 1
            if n % 200 == 199:
                send(b"# SAATHI imu 200.0 Hz (played from a recording)\n")
    except KeyboardInterrupt:
        pass
    print("Finished.")


if __name__ == "__main__":
    main()

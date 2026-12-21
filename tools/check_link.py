"""Link check for the SAATHI wearable or gateway.

Reads the serial port for a number of seconds and reports, second by second,
how many IMU samples and barometer readings arrived, the largest gap between
samples, lost and damaged packets, and any alarm events. Run this before the
dashboard when something looks wrong: it separates "nothing is arriving" from
"data arrives but is damaged" from "data arrives with gaps".

    python3 tools/check_link.py --port /dev/ttyUSB0 --seconds 15
"""
import argparse
import sys
import time
from pathlib import Path

import serial

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from drivers import make_decoder  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--baud", type=int, default=460800)
    ap.add_argument("--seconds", type=float, default=15)
    args = ap.parse_args()

    decoder = make_decoder()
    total = worst = 0
    print("  s   bytes  samples  baro  max gap ms  lost  bad  events")
    with serial.Serial(args.port, args.baud, timeout=0.05, exclusive=True) as port:
        port.reset_input_buffer()  # bytes left over from before the port was opened
        start = time.monotonic()
        previous = None
        began = None  # the board restarts when the port opens; time the rate from its first sample
        for second in range(1, int(args.seconds) + 1):
            count = baro = nbytes = 0
            gap = 0.0
            while time.monotonic() - start < second:
                chunk = port.read(max(1, port.in_waiting))
                nbytes += len(chunk)
                for row in decoder.feed(chunk):
                    if began is None:
                        began = time.monotonic()
                    count += 1
                    baro += row[8] is not None
                    if previous is not None:
                        gap = max(gap, row[1] - previous)
                    previous = row[1]
            events = " ".join(decoder.events)
            decoder.events.clear()
            print(f"{second:3d}  {nbytes:6d}  {count:7d}  {baro:4d}  {gap * 1000:10.1f}  "
                  f"{decoder.lost:4d}  {decoder.invalid:3d}  {events}")
            # Seen with the CP2102 adapters: the first time a port is opened
            # after plugging in, bytes arrive but none decode, and the second
            # time it works. So open it a second time.
            if second == 2 and not total and not count and nbytes > 1000:
                print("     nothing decodes; opening the port again")
                port.close()
                time.sleep(0.3)
                port.open()
                port.reset_input_buffer()
                began = None
            total += count
            worst = max(worst, gap)
            w = decoder.device
            if w and w["aligned"]:
                print(f"     wearable: {w['x']:+.2f}, {w['y']:+.2f} m  path {w['path']:.1f} m  "
                      f"steps {w['steps']}  floor {w['floor']:+d}  {w['cue']}  "
                      f"filter {w['filter_us']} us  dropped {w['dropped']}")
            elif w:
                print("     wearable: aligning, keep the foot still")
            if decoder.fault:
                print("Wearable fault:", decoder.fault)
                break

    rate = total / max(start + args.seconds - began, 1.0) if began else 0.0
    print(f"\n{total} samples, {rate:.1f} per second, largest gap {worst * 1000:.1f} ms, "
          f"{decoder.lost} packets lost, {decoder.invalid} damaged lines")
    if not total:
        print("No samples decoded. Check the port, the baud rate (460800) and that only one "
              "program has the port open. Bytes without samples usually mean the wrong baud "
              "rate or firmware from an older protocol on the other board.")
    elif not 190 <= rate <= 210 or worst > 0.1 or decoder.lost:
        print("Data is arriving but not cleanly. The dashboard stops tracking on any gap over 100 ms.")
    else:
        print("Link is clean.")


if __name__ == "__main__":
    main()

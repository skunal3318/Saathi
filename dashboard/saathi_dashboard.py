"""SAATHI combined dashboard. Run with --help for options."""

import argparse
import math
from wrist import encode, decode
import csv
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
import numpy as np
from telemetry import Track
from drivers import make_decoder, FULL, LEGACY
from saathi_rt import load_calib

ROOT = Path(__file__).resolve().parents[1]


def read_rows(path):
    with open(path, newline="") as source:
        reader = csv.reader(source)
        header = ",".join(next(reader))
        if header not in (FULL, LEGACY):
            raise ValueError("Unrecognized CSV header")
        for row in reader:
            if not row:
                continue
            if len(row) != (12 if header == FULL else 8):
                raise ValueError(f"Bad row {reader.line_num}")
            yield (
                int(row[0]),
                *map(float, row[1:8]),
                *(
                    [float(x) if x else None for x in row[8:]]
                    if len(row) > 8
                    else [None] * 4
                ),
            )


def loggers(stack, folder):
    folder.mkdir(parents=True, exist_ok=True)
    stem = datetime.now().strftime("live_%Y%m%d_%H%M%S_%f")
    files = []
    for suffix, header in [
        ("", LEGACY),
        ("_combined", FULL),
        (
            "_health",
            "host_s,imu_rows,packets_missing,duplicates,invalid,tx_errors,gw_rx,gw_lost,overflow,bad,startup_invalid,status",
        ),
        (
            # Position worked out on the wearable, next to the laptop's for the same moment.
            "_wearable",
            "imu_rows,t_s,laptop_x,laptop_y,laptop_floor,x,y,path,height,floor,steps,cue,"
            "angle_deg,range_m,breadcrumbs,gap,filter_us,dropped",
        ),
    ]:
        path = folder / (stem + suffix + ".csv")
        out = stack.enter_context(path.open("x", newline=""))
        out.write(header + "\n")
        out.flush()
        print("Recording", path)
        files.append(out)
    return files


def state(k, d, age, replay):
    f, b = k.f, k.b
    if d.fault:
        return d.fault
    if k.gap:
        return "GAP >120 ms / reset track"
    if not replay and age > 1:
        return "NO LIVE DATA"
    if f.state == "ALIGN":
        return "ALIGN / hold still"
    if k.alert.latched:
        return k.alert.latched
    if f.alarm != "OK":
        return f.alarm
    if replay and not b.count:
        return "IMU replay"
    if k.t - b.last > 0.5:
        return "BMP STALE"
    if b.base is None:
        return f"HOLD STILL / {len(b.window)} of 100"
    return "READY / still" if f.still_s >= 2 else "TRACKING"


def on_wearable(d):
    """One line with the position worked out on the wearable itself."""
    w = getattr(d, "device", None)
    if not w:
        return "Wearable nav  --"
    if not w["aligned"]:
        return "Wearable nav  aligning"
    note = "  GAP" if w["gap"] else f"  {w['cue']}" if w["returning"] else ""
    return (f"Wearable nav  {math.hypot(w['x'], w['y']):.2f} m  path {w['path']:.1f} m  "
            f"F{w['floor']:+d}{note}")


def details(k, d, status, rows):
    s = k.f.status()
    b = k.b
    hz, bhz = k.hz()
    alt = "--" if b.h is None else f"{b.h:+.2f} m"
    p = "--" if b.p is None else f"{b.p:.1f} Pa   {b.temp:.1f} °C"
    gw = "--" if d.gw is None else " / ".join(map(str, d.gw))
    if status == "NO LIVE DATA" or k.gap:
        hz = bhz = 0.0
    timer = "waiting" if k.ready_at is None else f"{k.f.idle_s:.1f}s"
    route = "Free track"
    if k.route:
        route = k.route.label
        if k.route.delta is not None:
            route += f"  {np.linalg.norm(k.route.apply(k.f.p[:2])):.3f} m"
    return [
        f"Time {k.t or 0:6.1f} s  Still {s['still_s']:5.1f}s  Timer {timer}",
        f"Strides {s['steps']:3d}       Path {s['distance']:.2f} m",
        f"From start       {s['from_start']:.3f} m",
        route,
        f"IMU stairs  ↑ {s['stair_up']}  ↓ {s['stair_down']}     Floor {s['floor']:+d}",
        f"Estimated   ↑ {k.est.up}  ↓ {k.est.down}     Floor {b.floor:+d}",
        f"Height   IMU {s['height']:+.2f} m    BMP {alt}",
        f"Last landing   {b.anchor:+.2f} m    Peak {k.est.peak:.1f} g",
        f"Landing   {'Pending' if k.est.moves else b.result}   Extra +{k.est.split}",
        f"{k.est.gait}   {k.est.quality}",
        f"Review flags   {sum('review' in r[-1] for r in k.est.accepted)}     {p}",
        f"IMU {hz:.1f} Hz    BMP {bhz:.1f} Hz",
        f"Rows {rows}    TX errors {d.tx}",
        f"Packet gaps {d.lost}   Dups {d.duplicate}   Bad {d.invalid} (start {d.startup_invalid})",
        f"Gateway RX/gaps/overflow/bad  {gw}",
        on_wearable(d),
    ]


def display(k,status):
    g = k.guide
    if k.alert.latched:
        return 'HOLD', k.alert.latched+'  /  local only'
    if k.alert.pending is not None:
        return 'HOLD','Confirm Mayday with Y  /  X dismiss'
    if status not in ('TRACKING','READY / still','IMU replay') or k.ready_at is None:
        return 'HOLD','Guidance paused'
    if g.block:
        return 'HOLD',g.block+'  /  guidance paused'
    return g.cue, g.label()


class View:
    def __init__(self, plt, replay):
        self.replay = replay
        self.plt = plt
        self.fig = fig = plt.figure(figsize=(13, 7.6), facecolor="#f2f6fa")
        fig.canvas.manager.set_window_title("SAATHI v2.5")
        fig.text(
            0.055,
            0.935,
            "SAATHI 2.5   /   " + ("REPLAY" if replay else "LIVE TELEMETRY"),
            fontsize=17,
            weight="bold",
            color="#16344b",
        )
        self.badge = fig.text(
            0.61, 0.935, "", weight="bold", fontsize=14, color="#075d55"
        )
        self.top = fig.add_axes([0.065, 0.465, 0.48, 0.345])
        self.low = fig.add_axes([0.065, 0.115, 0.48, 0.245])
        self.info = fig.text(
            0.61,
            0.855,
            "",
            family="monospace",
            fontsize=10,
            va="top",
            linespacing=1.39,
            color="#173452",
        )
        self.guide = fig.text(.065,.87,"",fontsize=12,color="#00675e",weight="bold")
        self.notes = fig.text(0.61, 0.25, "", va="top", fontsize=10, color="#526175")
        fig.text(
            0.61,
            0.035,
            (
                "Q  quit"
                if replay
                else "B  retrace    C  cancel warning    R  reset    Q  quit\nM then Y  local Mayday    X  clear alert"
            ),
            fontsize=10,
        )

    def draw(self, k, status, lines):
        self.badge.set_text(status if len(status) <= 31 else status[:30] + "…")
        self.badge.set_color(
            "#b43b24"
            if status not in ("READY / still", "TRACKING", "IMU replay")
            else "#007564"
        )
        if self.replay:
            lines = lines[:12] + [f"Rows {k.n}   Replay", "See health CSV for radio statistics"]
        self.info.set_text("\n".join(lines))
        self.notes.set_text("Recent events\n" + "\n".join(k.events))
        cue,label = display(k,status)
        g=k.guide
        self.guide.set_text(f'{label}     /     {len(g.points)-1} breadcrumbs')
        self.guide.set_color('#ae371d' if cue=='HOLD' else '#00675e')
        a, h = self.top, self.low
        a.clear()
        h.clear()
        for ax in (a, h):
            ax.grid(alpha=0.2)
            ax.spines[["right", "top"]].set_visible(False)
        a.set_title("Local track  /  metres", loc="left", fontsize=11)
        a.set_aspect("equal", adjustable="datalim")
        xy = np.array(
            [(0.0, 0.0)] + [tuple(p[:2]) for p in k.f.trail] + [tuple(k.f.p[:2])]
        )
        a.plot(*xy.T, "o-", lw=1.5, ms=3, color="#2d64ab")
        a.scatter(*np.array(g.points).T, marker='o',facecolors='white',
                  edgecolors='#08766a',linewidths=1.6,s=40,zorder=3)
        if cue in ('LEFT','RIGHT','U-TURN','STRAIGHT'):
            target = g.points[g.index]
            a.annotate('',xy=target,xytext=xy[-1],zorder=7,
                       arrowprops=dict(arrowstyle='-|>',color='#d45e13',lw=2,mutation_scale=18))
        a.scatter([0], [0], color="#009881", marker="s", s=55, zorder=4)
        a.scatter(*xy[-1], color="#da5734", s=45, zorder=5)
        if k.route and k.route.delta is not None:
            a.scatter(*k.route.apply(k.f.p[:2]), color="#673ca5", marker="D",
                      s=46, label="Return-line estimate", zorder=6)
            a.legend(loc="best", fontsize=8)
        a.update_datalim([[-0.5, -0.5], [0.5, 0.5]])
        a.autoscale_view()
        h.set_title("Relative height  /  metres", loc="left", fontsize=11)
        if k.history:
            t, x, y, z, b = np.array(k.history).T
            h.plot(t, z, color="#ce6516", label="IMU steps")
            h.plot(t, b, color="#008479", label="Barometer")
            h.set_xlim(max(0, t[0]), max(5, t[-1] + 0.5))
            h.legend(loc="upper left", ncol=2, fontsize=8)
        h.set_xlabel("Elapsed seconds")
        self.fig.canvas.draw_idle()
        self.fig.canvas.flush_events()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--baud", type=int, default=460800)
    ap.add_argument("--calib", default=ROOT / "calib/accel_calib.json")
    ap.add_argument("--log-dir", type=Path, default=ROOT / "data" / "live")
    ap.add_argument("--replay", type=Path)
    ap.add_argument("--speed", type=float, default=1)
    ap.add_argument(
        "--rise",
        type=float,
        default=1.32,
        help="Expected vertical rise per landing in metres",
    )
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--snapshot", type=Path)
    ap.add_argument("--profile", type=Path, help="Live decoder configuration JSON")
    ap.add_argument("--gait", choices=("auto","step-to","alternating"), default="auto")
    ap.add_argument("--riser", type=float, default=.2032, help="Typical single riser height (m)")
    ap.add_argument("--corridor", action="store_true", help="Optional straight out-and-back heading constraint")
    ap.add_argument('--forward-deg',type=float,default=-90, help='Shoe forward angle from sensor X')
    ap.add_argument('--return-at',type=float,help='Replay only, request retrace at sensor time in seconds')
    ap.add_argument('--wrist-log',type=Path,help='Create a simulated wrist packet CSV')
    ap.add_argument('--auto-return-m',type=float,help='Retrace after a 3 s stop beyond this outward displacement')
    args = ap.parse_args()
    if args.auto_return_m is not None and (args.return_at is not None or not np.isfinite(args.auto_return_m) or args.auto_return_m<1):
        ap.error('Use a single return trigger and distance >= 1 m')
    if not np.isfinite(args.forward_deg) or (args.return_at is not None and
            (not args.replay or not np.isfinite(args.return_at) or args.return_at<0)):
        ap.error('Check forward angle and replay return time')
    if args.rise <= 0 or args.speed < 0:
        ap.error("Require positive rise and nonnegative speed")
    if not .06<=args.riser<=.35 or not np.isfinite([args.speed,args.rise]).all():
        ap.error("Check riser height, rise and speed")
    cal = load_calib(args.calib)
    imu_only=False
    if args.replay:
        with args.replay.open() as file:
            imu_only=file.readline().strip()==LEGACY
    def fresh():
        return Track(cal,args.rise,args.gait,args.riser,args.corridor,imu_only,args.forward_deg)
    k = fresh()
    d = make_decoder(args.profile)
    files = []
    rows = 0
    start = time.monotonic()
    view = None
    if not args.headless or args.snapshot:
        if args.headless:
            import matplotlib

            matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        view = View(plt, args.replay)
        if not args.headless:

            def key(event):
                nonlocal k
                if event.key == "q":
                    plt.close(view.fig)
                if args.replay or not files:
                    return
                if event.key == "r" and not k.alert.latched:
                    k = fresh()
                    action = "RESET TRACK"
                elif event.key in ("b","m","y","x","c"):
                    action = k.control(event.key) if time.monotonic()-last<1 else 'STALE INPUT' 
                else:
                    return
                health.writerow([round(time.monotonic()-start,3),rows,d.lost,d.duplicate,
                                 d.invalid,d.tx,*(d.gw or [""]*4),d.startup_invalid,action])
                for out in files:
                    out.flush()
                print(action, "row",rows,flush=True)

            view.fig.canvas.mpl_connect("key_press_event", key)
            plt.show(block=False)
    commands={'BEGIN RETURN':'b','MAYDAY REQUEST':'m','MAYDAY CONFIRM':'y',
              'CLEAR ALERT':'x','CANCEL PRE-ALARM':'c','DEVICE ALARM':'a'}
    # Notices from the wearable act like the matching key on the laptop.
    notices={'CANCEL':'c','MAYDAY REQUEST':'m','MAYDAY CONFIRM':'y','CLEAR':'x',
             'RETURN':'b','ALARM':'a'}
    def wearable(notice):
        if notice in ('GLOVE SWIPE','GLOVE HOLD'):
            action=notice               # logged only; what it did arrives as its own notice
        elif notice=='PRE-ALARM':
            action='DEVICE PRE-ALARM'
            k.events.append(f'{k.t or 0:.1f}s  {action}')
        else:
            if notice=='MAYDAY CONFIRM' and k.alert.pending is None:
                k.control('m')      # the request packet was lost; the confirmation still counts
            action=k.control(notices[notice])
        health.writerow([round(time.monotonic()-start,3),rows,d.lost,d.duplicate,
                         d.invalid,d.tx,*(d.gw or [""]*4),d.startup_invalid,action])
        print('Wearable:',notice,'->',action,'row',rows,flush=True)
    with ExitStack() as stack:
        wrist = None
        seq = 0
        previous = None
        def emit(status):
            nonlocal previous,seq
            cue,label = display(k,status)
            alarm = k.alert.latched or k.f.alarm
            if (cue,alarm)!=previous:
                print(f'{k.t or 0:.2f}s  {label}  [{alarm}]',flush=True)
                previous=(cue,alarm)
            if wrist:
                packet=encode(seq,round((k.t or 0)*1000),cue,alarm,k.guide.angle,k.guide.range,k.b.floor)
                wrist.writerow([rows,*decode(packet),packet.hex()])
                seq+=1
        def auto_return():
            if (args.auto_return_m is not None and k.guide.index is None and not k.guide.block
                    and k.ready_at is not None and not k.gap and k.f.still_s>=3
                    and not k.alert.latched and np.linalg.norm(k.f.p[:2])>=args.auto_return_m
                    and len(k.guide.points)>1):
                action=k.control('b')
                print(action, k.t,flush=True)
                if not args.replay:
                    health.writerow([round(time.monotonic()-start,3),rows,d.lost,d.duplicate,
                                     d.invalid,d.tx,*(d.gw or [""]*4),d.startup_invalid,action])
        if args.wrist_log:
            wrist=csv.writer(stack.enter_context(args.wrist_log.open('x',newline='')))
            wrist.writerow('row seq ms cue alarm angle_ddeg range_cm floor hex'.split())
        if args.replay:
            source = read_rows(args.replay)
            actions = {}
            if args.replay.name.endswith("_combined.csv"):
                side = args.replay.with_name(args.replay.name[:-13]+"_health.csv")
                if side.exists():
                    with side.open() as log:
                        for x in csv.DictReader(log):
                            if x["status"]=="RESET TRACK" or x["status"] in commands:
                                actions.setdefault(int(x["imu_rows"]),[]).append(x["status"])
            if any('BEGIN RETURN' in items for items in actions.values()):
                args.auto_return_m = args.return_at = None
            row = next(source, None)
            if row is None:
                raise ValueError("Empty replay")
            first = row[1]
        else:
            import serial

            port = stack.enter_context(
                serial.Serial(args.port, args.baud, timeout=0.025, exclusive=True)
            )
            # With the CP2102 adapters the first opening of a port after
            # plugging in can deliver garbled bytes; the second one is clean.
            port.close()
            time.sleep(0.3)
            port.open()
            port.reset_input_buffer()
            files = loggers(stack, args.log_dir)
            imu, combined, health, device_log = map(csv.writer, files)
            device_seen = None
        start = time.monotonic()
        last_emit = last = draw = report = -1e10
        rows = 0
        status = "Waiting"
        try:
            while True:
                if not args.headless and not plt.fignum_exists(view.fig.number):
                    break
                now = time.monotonic()
                if args.replay:
                    for _ in range(200):
                        if row is None or (
                            args.speed and row[1] - first > (now - start) * args.speed
                        ):
                            break
                        k.update(row)
                        rows += 1
                        for action in actions.get(rows,[]):
                            if action=="RESET TRACK":
                                k=fresh()
                            elif k.control(commands[action])!=action:
                                print("Action mismatch",action,rows)
                        if args.return_at is not None and row[1]>=args.return_at:
                            print(k.control("b"),row[1])
                            args.return_at=None
                        auto_return()
                        if rows%40==0:
                            emit(state(k,d,0,True))
                        row = next(source, None)
                    if args.speed:
                        time.sleep(0.005)
                else:
                    for record in d.feed(
                        port.read(min(16384, max(1, port.in_waiting)))
                    ):
                        imu.writerow(record[:8])
                        combined.writerow(record)
                        rows += 1
                        k.update(record)
                        auto_return()
                        last = time.monotonic()
                    while d.events:
                        wearable(d.events.popleft())
                    w = d.device
                    if w and w["aligned"] and (w["session"], w["number"]) != device_seen:
                        device_seen = (w["session"], w["number"])
                        device_log.writerow([
                            rows, round(k.t or 0, 3), *np.round(k.f.p[:2], 3), k.b.floor,
                            w["x"], w["y"], w["path"], w["height"], w["floor"], w["steps"],
                            w["cue"], "" if w["angle"] is None else w["angle"], w["range"],
                            w["breadcrumbs"], int(w["gap"]), w["filter_us"], w["dropped"]])
                done = args.replay and row is None
                now = time.monotonic()
                status = state(k, d, now - last, args.replay)
                if done or (not args.replay and (now-last_emit>=.2 or d.fault)):
                    emit(status)
                    last_emit=now
                if now - report >= 1 or done or d.fault:
                    report = now
                    if not args.replay:
                        health.writerow(
                            [
                                round(now - start, 3),
                                rows,
                                d.lost,
                                d.duplicate,
                                d.invalid,
                                d.tx,
                                *(d.gw or [""] * 4),
                                d.startup_invalid,
                                status,
                            ]
                        )
                        for file in files:
                            file.flush()
                    if args.headless or d.fault:
                        if args.replay:
                            print(status, *details(k,d,status,rows)[:12], "Rows",rows,sep=" | ",flush=True)
                        else:
                            print(
                                status,
                                " | ",
                                " | ".join(details(k, d, status, rows)),
                                flush=True,
                            )
                if view and (done or (not args.headless and now - draw >= 0.25)):
                    view.draw(k, status, details(k, d, status, rows))
                    draw = now
                if done or d.fault:
                    break
            if view and args.snapshot:
                view.fig.savefig(args.snapshot, dpi=130)
            if view and not args.headless and (args.replay or d.fault):
                plt.show()
        except KeyboardInterrupt:
            pass
        finally:
            print("Gaits", k.est.gaits, "Alignment restarts", k.recoveries)
            print("Landing estimates (time, floor, pressure change in m, IMU change in m, count, added, evidence)")
            for ts, floor, dh, dz, count, extra, quality in k.est.accepted:
                print(f"{ts:.2f}s  {floor:+d}  {dh:+.3f}  {dz:+.3f}  {count}  +{extra}  {quality}")
            if not args.replay:
                for file in files:
                    file.flush()
                print("Flushed rows", rows, "|", status)


if __name__ == "__main__":
    main()

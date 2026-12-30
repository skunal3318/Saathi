"""Navigation pipeline on the laptop: filter, barometer and floor check, return guidance."""
from guidance import Guide, Alarm
from collections import deque
from statistics import median
import numpy as np
from saathi_rt import SaathiFilter, MAX_GAP_S
from landings import Landings
from route import ReturnTrack
from drivers import GatewayDecoder as Decoder, LEGACY, FULL

class Barometer:
    def __init__(self, rise):
        self.rise = rise
        self.raw = deque(maxlen=5)
        self.window = deque(maxlen=100)
        self.base = self.p = self.temp = self.h = None
        self.last = -100
        self.floor = self.candidate = 0
        self.anchor = self.imu_anchor = 0
        self.pending = None
        self.result = "Waiting for baseline"
        self.count = 0
        self.landing = deque(maxlen=50)

    def pressure(self, t, p, temp, still):
        if t - self.last > 0.5:
            self.window.clear()
            self.raw.clear()
            self.landing.clear()
            self.h = None
        self.last = t
        if still < 0.75:
            self.landing.clear()
        self.count += 1
        self.temp = temp
        self.raw.append(p)
        x = median(self.raw)
        self.p = x if self.h is None else self.p + 0.18 * (x - self.p)
        if self.base is None:
            if still < 2:
                self.window.clear()
            else:
                self.window.append(x)
            if len(self.window) < 100:
                return
            if max(self.window) - min(self.window) > 18:
                self.result = "Pressure unstable"
                return
            self.base = median(self.window)
            self.p = self.base
            self.result = "Ready"
        self.h = 44330 * (1 - (self.p / self.base) ** 0.190295)

        if still >= 0.75:
            self.landing.append((t, self.h))

class Track:
    def __init__(self, cal, rise, gait="auto", riser=.2032, corridor=False, imu_only=False, forward=-90):
        self.route = ReturnTrack() if corridor else None
        self.imu_only = imu_only
        self.ready_at = None
        self.recoveries = 0
        self.config = (cal, rise, gait, riser, corridor, imu_only, forward)
        self.guide = Guide(forward)
        self.alert = Alarm()
        self.f = SaathiFilter(cal)
        self.est = Landings(gait,riser)
        self.b = Barometer(rise)
        self.t = None
        self.gap = False
        self.history = deque(maxlen=12000)
        self.n = 0
        self.events = deque(maxlen=3)
        self.rates = deque()
        self.prev_alarm = "OK"

    def update(self, row):
        seq, t, *v = row
        if self.t is not None and (t <= self.t or t - self.t > MAX_GAP_S):
            if self.f.state == "ALIGN" and self.ready_at is None and t > self.t and not self.gap:
                tries = self.recoveries
                alert = self.alert
                self.__init__(*self.config)
                self.alert = alert
                self.recoveries = tries+1
                self.events.append(f"{t:.1f}s  Restarted alignment")
            else:
                self.gap = True
        self.t = t
        self.n += 1
        if self.gap:
            self.guide.stop("DATA GAP")
            return
        f, b = self.f, self.b
        self.est.observe(t, v)
        before = len(f.trail)
        old_level = f.level_h
        f.update(t, np.array(v[:3]), np.array(v[3:6]))
        if len(f.trail) != before:
            self.est.contact(t, f.level_h-old_level)
        if v[6] is not None:
            b.pressure(v[7], v[8], v[9], f.still_s)
        if self.ready_at is None and f.state == "NAV" and (self.imu_only or
                (b.base is not None and t-b.last <= .5 and f.still_s >= 2)):
            self.ready_at = t
            f.arm(t)
            self.events.append(f"{t:.1f}s  Timer armed")
        if self.route and self.n % 10 == 0 and f.state=="NAV":
            self.route.observe(f.last_stance_pos[:2], np.arctan2(f.R[1,0], f.R[0,0]), f.still_s,
                               f.stair_up+f.stair_down)
        old = b.result
        self.est.check(t, f, b)
        if b.result != old:
            self.events.append(f"{t:.1f}s  {b.result}")
        self.alert.update(t,f.alarm)
        if self.ready_at is not None:
            g = self.guide
            if b.floor or self.est.accepted or abs(f.level_h) >= .18 or abs(f.flight)>=2:
                g.stop("LEVEL CHANGE")
            if len(f.trail)!=before:
                g.add(f.trail[-1][:2])
            if g.index is not None and not g.block:
                g.update(f.p[:2],np.arctan2(f.R[1,0],f.R[0,0]),f.in_stance and f.booked)
        if f.alarm != self.prev_alarm:
            self.prev_alarm = f.alarm
            self.events.append(f"{t:.1f}s  {f.alarm}")
        if self.n % 10 == 0:
            self.history.append(
                (
                    t,
                    *f.p[:2],
                    f.level_h,
                    b.h if t - b.last < 0.5 and b.h is not None else np.nan,
                )
            )
            self.rates.append((t, self.n, b.count))
            while len(self.rates) > 2 and t - self.rates[0][0] > 2:
                self.rates.popleft()

    def control(self, key):
        if self.t is None:
            return 'NO DATA'
        if key=='b':
            if self.ready_at is None or self.gap or self.f.still_s<.5 or self.alert.latched:
                action = 'RETURN UNAVAILABLE'
            elif self.guide.begin(self.f.p[:2]):
                action = 'BEGIN RETURN'
            else:
                action = 'RETURN UNAVAILABLE'
        elif key=='c':
            action = 'CANCEL PRE-ALARM' if self.cancel() else 'CANCEL IGNORED'
        else:
            was_latched = bool(self.alert.latched)
            action = self.alert.command(key,self.t)
            if action=='CLEAR ALERT' and was_latched and self.ready_at is not None:
                self.f.arm(self.t)
        self.events.append(f'{self.t:.1f}s  {action}')
        return action

    def cancel(self):
        if self.gap or self.f.alarm != "PRE-ALARM":
            return False
        self.f.cancel_prealarm(self.t)
        self.prev_alarm = "OK"
        self.events.append(f"{self.t:.1f}s  Pre-alarm cancelled")
        return True

    def hz(self):
        if len(self.rates) < 2:
            return 0.0, 0.0
        a, b = self.rates[0], self.rates[-1]
        return tuple((b[j] - a[j]) / (b[0] - a[0]) for j in (1, 2))

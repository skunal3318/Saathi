"""Stair counting for one flight: steps per landing, gait (every step or alternating feet) and the check against the barometer."""
from collections import deque
from statistics import median
from math import degrees, hypot

class Landings:
    def __init__(self, gait="auto", riser=.2032):
        self.mode, self.riser = gait, riser
        self.gaits = []
        self.gait = "No flight"
        self.bursts = deque(maxlen=32)
        self.last_move = -100.
        self.last_contact = 0.
        self.moves = []
        self.accepted = []
        self.up = self.down = 0
        self.peak = 0.
        self.quality = "Waiting"
        self.last_landing = None
        self.checked = False
        self.split = 0

    def observe(self, t, v):
        self.peak = max(self.peak, hypot(*v[:3]) / 9.80665)
        rate = degrees(hypot(*v[3:6]))
        if rate > 30:
            if t - self.last_move > .65:
                self.bursts.append([t, t, rate, 0.])
            burst = self.bursts[-1]
            burst[3] += min(.01, t - burst[1]) * rate
            burst[1] = self.last_move = t
            burst[2] = max(rate, burst[2])

    def contact(self, t, dz):
        # Only split a large displacement with independent angular evidence.
        n = sum(a > self.last_contact and b-a >= .25 and peak >= 45 and area >= 12
                for a,b,peak,area in self.bursts)
        self.last_contact = t
        if dz == 0:
            return
        count = n if n >= 2 and abs(dz) >= .30 and .10 <= abs(dz)/n <= .30 else 1
        self.moves.append((dz, count))
        self.checked = False

    def check(self, t, f, b):
        if self.checked or not self.moves or f.still_s < 4:
            return
        if b.h is None or t-b.last > .5 or len(b.landing)<20:
            self.quality = "Awaiting pressure"
            return
        self.checked = True
        settled = median(x for _,x in b.landing)
        change = settled - b.anchor
        direction = 1 if change > 0 else -1
        total = sum(abs(x) for x,_ in self.moves)
        signed = sum(x for x,_ in self.moves)
        count = sum(n for _,n in self.moves)
        consistent = all(direction*x>0 for x,_ in self.moves)
        # A flight must have several independent contacts. Never infer a
        # transition solely from pressure or convert height into a step count.
        credible = (len(self.moves)>=3 and .65*b.rise <= abs(change) <= 1.35*b.rise
                    and .55*b.rise <= total <= 1.55*b.rise
                    and abs(total-abs(change)) <= .55*b.rise)
        if credible and (consistent or (direction*signed > 0 and
                          abs(total-abs(change)) <= .3*b.rise)):
            spans = [abs(x)/self.riser for x,_ in self.moves]
            double = sum(1.5 <= r <= 2.7 for r in spans)
            alternating = self.mode == "alternating" or (
                self.mode == "auto" and double > len(spans)/2)
            self.gait = "Alternating" if alternating else "Step-to"
            if alternating:
                count = sum(2 if r >= 1.5 else 1 for r in spans)
            extra = count-len(self.moves)
            self.gaits.append(self.gait)
            self.split += extra
            self.quality = "Mixed signs: review" if not consistent else (
                "Gait estimate: review" if alternating else ("Split contacts: review" if extra else "IMU + pressure"))
            if direction>0:
                self.up += count
            else:
                self.down += count
            b.floor += direction
            b.anchor = settled
            self.last_landing = (t, b.floor, change, signed, count, extra, self.quality)
            self.accepted.append(self.last_landing)
            b.result = "Estimated %+d" % direction
        else:
            b.result = "Unresolved"
            self.quality = "Check flight"
        self.moves.clear()

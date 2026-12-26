"""Experimental planar breadcrumb retracing in the raw EKF frame."""
from math import atan2, degrees, dist, radians, remainder, isfinite


class Guide:
    def __init__(self, forward=-90):
        self.forward = forward
        self.points = [(0., 0.)]
        self.last = self.points[0]
        self.residual = 0.
        self.previous = None
        self.index = None
        self.block = ''
        self.cue = 'OUTBOUND'
        self.angle = self.range = None

    def add(self, xy):
        if self.index is not None or self.block:
            return
        xy = tuple(xy)
        length = dist(self.last, xy)
        if length < .05:
            return
        if not isfinite(length) or length > 3:
            self.stop('UNCERTAIN STRIDE')
            return
        x, y = self.last
        dx, dy = (xy[0]-x)/length, (xy[1]-y)/length
        # Retain substantial bends even between metre markers.
        if self.previous and dx*self.previous[0]+dy*self.previous[1] < .82:
            if dist(self.points[-1], self.last) > .15:
                self.points.append(self.last)
            self.residual = 0.
        self.previous = dx, dy
        offset = 1. - self.residual
        while offset <= length:
            self.points.append((x+offset*dx, y+offset*dy))
            offset += 1.
        self.residual = length+1.-offset
        self.last = xy

    def stop(self, why):
        self.block = self.cue = why
        self.range = self.angle = None

    def begin(self, xy):
        if self.block or self.index is not None or len(self.points)<2:
            return False
        self.index = len(self.points)-1
        if dist(xy,self.points[-1]) <= .5:
            self.index -= 1
        return True

    def update(self, xy, yaw, stance):
        if self.block or self.index is None:
            return
        if self.index < 0:
            if dist(xy,self.points[0]) > .8:
                self.stop('LEFT ENTRY AREA')
            return
        while stance and dist(xy,self.points[self.index]) <= .5:
            self.index -= 1
            if self.index < 0:
                self.cue = 'NEAR START'
                self.range = self.angle = None
                return
        x,y = self.points[self.index]
        self.range = dist(xy,(x,y))
        self.angle = None
        if self.range > 2.0:
            self.cue = 'OFF ROUTE'
        elif not stance:
            self.cue = 'WAIT FOR STANCE'
        else:
            self.angle = remainder(degrees(atan2(y-xy[1],x-xy[0])-yaw)-self.forward,360)
            a = abs(self.angle)
            self.cue = ('U-TURN' if a>=150 else 'STRAIGHT' if a<=20
                        else 'LEFT' if self.angle>0 else 'RIGHT')

    def label(self):
        if self.angle is None:
            return self.cue
        return f'{self.cue}  {abs(self.angle):.0f}°   •   next {self.range:.2f} m'


class Alarm:
    """Alert latch. A full alert survives movement and telemetry faults."""
    def __init__(self):
        self.latched = ''
        self.pending = None

    def update(self, t, automatic):
        if automatic == 'ALARM' and not self.latched:
            self.latched = 'ALARM'
            self.pending = None
        if self.pending is not None and (t < self.pending or t-self.pending>5):
            self.pending = None

    def command(self, key, t):
        if key=='m' and not self.latched:
            self.pending = t
            return 'MAYDAY REQUEST'
        if key=='y' and self.pending is not None and 0<=t-self.pending<=5:
            self.latched = 'MAYDAY'
            self.pending = None
            return 'MAYDAY CONFIRM'
        if key=='a' and self.latched in ('', 'ALARM'):
            # The laptop often reaches its own alarm a moment before the
            # wearable's notice arrives; the notice is still the wearable's.
            self.latched = 'ALARM'
            self.pending = None
            return 'DEVICE ALARM'
        if key=='x' and (self.latched or self.pending is not None):
            self.latched = ''
            self.pending = None
            return 'CLEAR ALERT'
        return 'IGNORED'

"""Optional corridor heading prior, kept separate from the unconstrained EKF."""
from math import atan2, cos, sin, hypot, radians, degrees, remainder, tau

class ReturnTrack:
    def __init__(self):
        self.pivot = self.delta = self.start_heading = None
        self.disabled = False
        self.label = "Outbound"

    def disable(self, reason):
        self.disabled = True
        self.delta = None
        self.label = reason

    def observe(self, pos, yaw, still, stairs):
        if self.disabled:
            return
        if stairs:
            self.disable("Disabled on stair candidate")
            return
        if self.start_heading is None:
            if still >= 2:
                self.start_heading = yaw
            return
        angle = abs(remainder(yaw-self.start_heading,tau))
        if self.delta is not None:
            if angle < radians(120):
                self.disable("Left return line")
            return
        if angle < radians(35) and still >= 2 and hypot(*pos)>1.5:
            self.pivot = tuple(pos)
            self.label = "Waiting for U-turn"
        if self.pivot is None or angle < radians(145):
            return
        x,y=self.pivot
        dx,dy=pos[0]-x,pos[1]-y
        self.label = "Measuring return"
        # Estimate once, at mid-route, without using the final endpoint.
        if hypot(dx,dy)<max(1.5, hypot(x,y)/2):
            return
        error=remainder(atan2(-y,-x)-atan2(dy,dx),tau)
        if abs(error)>radians(15):
            self.disable("Nonparallel return")
            return
        self.delta=error/2
        self.label="Turn adjustment %+.1f°" % degrees(self.delta)

    def apply(self, p):
        if self.delta is None:
            return tuple(p)
        x,y=self.pivot
        u,v=p[0]-x,p[1]-y
        c,s=cos(self.delta),sin(self.delta)
        return x+c*u-s*v,y+s*u+c*v

"""SAATHI real-time navigation filter (one sample at a time).

Foot-mounted ZUPT error-state EKF (position, velocity, attitude) with:
  - start-up alignment from a still period (roll, pitch, gyro bias; yaw = 0)
  - SHOE/GLRT stance detector on a trailing window
  - gyro-bias re-estimation while the foot is flat (fixes slow heading drift)
  - step-level height rule: a stance-to-stance rise under 9 cm is level ground
  - stair-stride / flight counting
  - man-down timer (pre-alarm 20 s, alarm 30 s without motion)

Input per sample: time (s), specific force f (m/s^2, body frame), angular rate w (rad/s).
"""
import math
from collections import deque

import numpy as np

G = 9.80665
# A radio packet carries ten samples, 50 ms. Two packets lost in a row leave
# a 105 ms hole, which is bridged in one step; three leave 155 ms, and the
# track stops there instead of guessing.
MAX_GAP_S = 0.12


def skew(v):
    return np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])


def exp_so3(phi):
    th = np.linalg.norm(phi)
    if th < 1e-12:
        return np.eye(3) + skew(phi)
    k = skew(phi / th)
    return np.eye(3) + math.sin(th) * k + (1 - math.cos(th)) * k @ k


def attitude_from_gravity(f):
    ax, ay, az = f
    roll = math.atan2(ay, az)
    pitch = math.atan2(-ax, math.hypot(ay, az))
    cr, sr, cp, sp = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    return Ry @ Rx


class SaathiFilter:
    # stance detector (experimental, tuned on Stair Test 01)
    WIN = 10
    SIG_A = 0.01
    SIG_W = math.radians(0.1)
    GAMMA = 4500
    # EKF noise
    SIG_ACC = 0.5
    SIG_GYRO = math.radians(0.5)
    SIG_ZUPT = 0.01
    # behaviour
    ALIGN_S = 3.0                # still time needed before navigation starts
    STAIR_RISE_M = 0.09
    MIN_STAIR_GRADE = 0.10  # provisional vertical / horizontal displacement ratio
    BIAS_TAU_S = 5.0             # time constant of gyro-bias re-estimation while standing
    BIAS_MIN_STILL_S = 1.0       # only after this long in one continuous stance
    BIAS_MAX_W = math.radians(3) # and only if the residual rate is this small
    MIN_STANCE_S = 0.08          # shorter stances are detector chatter, not footsteps
    FLIGHT_MIN_STRIDES = 3       # stair strides in one direction that make a flight
    MOTION_W = math.radians(15)  # above this angular rate the wearer is "moving"
    PRE_ALARM_S = 20.0
    ALARM_S = 30.0

    def __init__(self, calib=None):
        self.calib = calib
        self.state = "ALIGN"
        self.win = deque(maxlen=self.WIN)
        self.align_f, self.align_w = [], []
        self.align_t0 = None
        self.t_prev = None
        self.R = np.eye(3)
        self.p = np.zeros(3)
        self.v = np.zeros(3)
        self.P = np.diag([1e-6] * 6 + [math.radians(0.1) ** 2] * 3)
        self.gbias = np.zeros(3)
        self.in_stance = False
        self.stance_sum = np.zeros(3)
        self.stance_n = 0
        self.booked = False
        self.last_stance_pos = None
        self.level_h = 0.0
        self.steps = 0
        self.stair_up = 0
        self.stair_down = 0
        self.flight = 0              # signed count of stair strides in the current flight
        self.level_steps = 0
        self.stance_t0 = 0.0
        self.floor = 0
        self.distance = 0.0
        self.trail = []              # stance-mean positions (x, y, level height)
        self.still_since = None
        self.still_s = 0.0
        self.alarm = "OK"
        self.timer_since = None
        self.idle_s = 0.0

    # ------------------------------------------------------------------ helpers
    def _calibrate(self, f):
        if self.calib is None:
            return f
        return (f - self.calib["bias"]) / self.calib["scale"]

    def _is_stance(self, n, threshold):
        window = list(self.win)[-n:]
        if len(window) < n:
            return True
        fs = np.array([x[0] for x in window])
        ws = np.array([x[1] for x in window]) - self.gbias
        fm = fs.mean(0)
        u = fm / np.linalg.norm(fm)
        T = (np.sum((fs - G * u) ** 2) / self.SIG_A ** 2 + np.sum(ws ** 2) / self.SIG_W ** 2) / n
        return T < threshold

    def _book_stance(self, t):
        """Book once at stable contact, including the last step before a pause."""
        if self.stance_n == 0 or t - self.stance_t0 < self.MIN_STANCE_S:
            return                                   # too short to be a real footfall
        pm = self.stance_sum / self.stance_n
        dz = pm[2] - self.last_stance_pos[2]
        dxy = float(np.linalg.norm(pm[:2] - self.last_stance_pos[:2]))
        if dxy > 0.05 or abs(dz) > self.STAIR_RISE_M:
            self.steps += 1
            self.distance += dxy
        # Several missed contacts can accumulate vertical drift over a long
        # horizontal interval. Preserve path and stride bookkeeping above.
        if abs(dz) > max(self.STAIR_RISE_M, self.MIN_STAIR_GRADE * dxy):
            d = 1 if dz > 0 else -1
            self.level_h += dz
            if d > 0:
                self.stair_up += 1
            else:
                self.stair_down += 1
            self.flight = self.flight + d if self.flight * d >= 0 else d
            self.level_steps = 0
        elif dxy > 0.05:
            self.level_steps += 1
            if self.level_steps >= 4:                # walked on: any short stair run is over
                self.flight = 0
        self.last_stance_pos = pm
        self.trail.append((pm[0], pm[1], self.level_h))

    def _check_flight_end(self, stance_s):
        """A flight counts as a floor change once the wearer pauses (landing or floor)."""
        if abs(self.flight) >= self.FLIGHT_MIN_STRIDES and stance_s >= 2.0:
            self.floor += 1 if self.flight > 0 else -1
            self.flight = 0

    # ------------------------------------------------------------------ main step
    def update(self, t, f_raw, w):
        f = self._calibrate(np.asarray(f_raw, dtype=float))
        w = np.asarray(w, dtype=float)

        if self.state == "ALIGN":
            moving = np.linalg.norm(w) > math.radians(8) or abs(np.linalg.norm(f) - G) > 0.6
            if moving:
                self.align_f, self.align_w, self.align_t0 = [], [], None
                return
            if self.align_t0 is None:
                self.align_t0 = t
            self.align_f.append(f)
            self.align_w.append(w)
            if t - self.align_t0 >= self.ALIGN_S:
                self.R = attitude_from_gravity(np.mean(self.align_f, 0))
                self.gbias = np.mean(self.align_w, 0)
                self.state = "NAV"
                self.t_prev = t
                self.trail.append((0.0, 0.0, 0.0))
                self.last_stance_pos = np.zeros(3)
                self.still_since = t
            return

        dt = t - self.t_prev
        self.t_prev = t
        if dt <= 0 or dt > MAX_GAP_S:
            return

        self.win.append((f, w))
        wc = w - self.gbias
        self.R = self.R @ exp_so3(wc * dt)
        a_n = self.R @ f + np.array([0, 0, -G])
        self.v = self.v + a_n * dt
        self.p = self.p + self.v * dt

        F = np.eye(9)
        F[0:3, 3:6] = np.eye(3) * dt
        F[3:6, 6:9] = -skew(self.R @ f) * dt
        Gm = np.zeros((9, 6))
        Gm[3:6, 0:3] = self.R * dt
        Gm[6:9, 3:6] = -self.R * dt
        Q = np.diag([self.SIG_ACC ** 2] * 3 + [self.SIG_GYRO ** 2] * 3)
        self.P = F @ self.P @ F.T + Gm @ Q @ Gm.T

        stance = self._is_stance(self.WIN, self.GAMMA)
        if stance:
            H = np.zeros((3, 9))
            H[:, 3:6] = np.eye(3)
            S = H @ self.P @ H.T + np.eye(3) * self.SIG_ZUPT ** 2
            K = self.P @ H.T @ np.linalg.inv(S)
            dx = K @ (-self.v)
            self.p = self.p + dx[0:3]
            self.v = self.v + dx[3:6]
            self.R = exp_so3(dx[6:9]) @ self.R
            self.P = (np.eye(9) - K @ H) @ self.P
            self.P = (self.P + self.P.T) / 2
            # gyro-bias re-estimation, only while genuinely standing still
            if self.stance_n == 0:
                self.stance_t0 = t
            if t - self.stance_t0 > self.BIAS_MIN_STILL_S and np.linalg.norm(wc) < self.BIAS_MAX_W:
                alpha = dt / self.BIAS_TAU_S
                self.gbias = (1 - alpha) * self.gbias + alpha * w
            self.stance_sum += self.p
            self.stance_n += 1
            if not self.booked and t - self.stance_t0 >= self.MIN_STANCE_S:
                self._book_stance(t)
                self.booked = True
            self._check_flight_end(t - self.stance_t0)
        elif self.in_stance:
            self.booked = False
            self.stance_sum = np.zeros(3)
            self.stance_n = 0
        self.in_stance = stance

        # man-down timer: any real motion resets it
        if np.linalg.norm(wc) > self.MOTION_W or not self._is_stance(5, 30000):
            self.still_since = t
        self.still_s = t - self.still_since
        if self.timer_since is None:
            return
        self.idle_s = t - max(self.still_since, self.timer_since)
        if self.idle_s >= self.ALARM_S:
            self.alarm = "ALARM"
        elif self.idle_s >= self.PRE_ALARM_S:
            self.alarm = "PRE-ALARM"
        else:
            self.alarm = "OK"

    def arm(self, t):
        self.timer_since = t
        self.idle_s = 0.
        self.alarm = "OK"

    def cancel_prealarm(self, t):
        if self.alarm == "PRE-ALARM":
            self.arm(t)

    def status(self):
        x, y, _ = self.p
        return dict(state=self.state, x=float(x), y=float(y), height=float(self.level_h),
                    floor=self.floor, steps=self.steps, distance=float(self.distance),
                    from_start=float(math.hypot(x, y)), still_s=float(self.still_s), alarm=self.alarm,
                    stair_up=self.stair_up, stair_down=self.stair_down)


def load_calib(path):
    import json
    if not path:
        return None
    with open(path) as stream:
        c = json.load(stream)
    return {"bias": np.array(c["bias_mps2"]), "scale": np.array(c["scale"])}

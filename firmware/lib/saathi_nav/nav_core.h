// Navigation on the wearable: raw MPU6050 counts in, position and return
// guidance out. Joins the filter (saathi_nav.h) and the breadcrumb guide
// (guide.h) the same way dashboard/telemetry.py does on the laptop, so a walk
// gives the same numbers in both places.
//
// Plain C++ with no hardware access; firmware/test_host replays recorded
// walks through this class on a laptop.
//
// Not done here: the barometer check of floor changes. The floor reported by
// this class is the stair count of the filter alone. The command station still
// confirms each landing against the pressure change.
#ifndef SAATHI_NAV_CORE_H
#define SAATHI_NAV_CORE_H

#include <stdlib.h>

#include "guide.h"
#include "saathi_nav.h"

struct NavView {
  bool aligned = false;      // false while the foot must be held still at start
  bool gap = false;          // samples were lost; position is no longer trusted
  bool inStance = false;
  float x = 0, y = 0;        // m, frame fixed at alignment
  float height = 0;          // m, sum of stair rises
  int32_t floor = 0;
  uint32_t steps = 0;
  float path = 0;            // m walked
  float fromStart = 0;       // m in a straight line
  bool returning = false;
  Cue cue = Cue::Outbound;
  bool hasAngle = false;     // angle is from the latest stance
  float angle = 0;           // degrees, positive = turn left
  bool hasRange = false;
  float range = 0;           // m to the next breadcrumb
  uint16_t breadcrumbs = 0;
  uint32_t samples = 0;
};

// What the screen and the radio report need, copied out of the navigation
// task in one piece.
struct NavSnapshot {
  NavView view;
  bool arrow = false;   // arrowDeg is recent enough to draw
  float arrowDeg = 0;   // turn towards the next breadcrumb, positive = left
  uint32_t meanUs = 0;  // filter time per sample, average over the last second
  uint32_t worstUs = 0;
  uint32_t dropped = 0; // samples that did not reach the filter
};

class NavCore {
public:
  // MPU6050 at +/-16 g and +/-2000 deg/s.
  static constexpr double ACCEL_COUNTS_PER_G = 2048.0;
  static constexpr double GYRO_COUNTS_PER_DPS = 16.4;
  static constexpr uint32_t MAX_GAP_US = 100000;
  // Guidance is for one floor. It stops once the wearer has clearly climbed.
  static constexpr nav_t LEVEL_CHANGE_M = (nav_t)0.18;
  static constexpr int LEVEL_CHANGE_STRIDES = 2;
  static constexpr nav_t RETURN_MIN_STILL_S = (nav_t)0.5;
  // A data gap within this distance of the start restarts the alignment.
  static constexpr nav_t RESTART_BELOW_M = (nav_t)1.0;

  explicit NavCore(nav_t forwardDeg = (nav_t)-90) : guide_(forwardDeg) { reset(); }

  void setCalibration(const nav_t bias[3], const nav_t scale[3]) {
    nav_.setCalibration(bias, scale);
  }

  // Start again from alignment. Calibration is kept.
  void reset() {
    nav_.reset();
    guide_.reset();
    started_ = ready_ = gap_ = false;
    elapsedUs_ = 0;
    lastUs_ = 0;
    trailSeen_ = nav_.trailTotal();
    samples_ = 0;
    restarts_ = 0;
  }

  // One IMU sample: timestamp from micros(), raw accelerometer and gyro counts.
  void feed(uint32_t us, const int16_t a[3], const int16_t g[3]) {
    if (started_) {
      const uint32_t dt = us - lastUs_;
      if (dt == 0 || dt > MAX_GAP_US) {
        // Samples were lost. Before the walk has really begun there is
        // nothing to lose, so line up again. Later the position is kept but
        // marked as unreliable.
        const bool early = !ready_ || (!guide_.returning() &&
                                       nav_.status().distance < RESTART_BELOW_M);
        if (!gap_ && early && dt != 0 && dt < 0x80000000u) {
          const uint32_t count = restarts_ + 1;
          reset();
          restarts_ = count;
        } else {
          gap_ = true;
        }
      }
      if (started_ && dt < 0x80000000u)
        elapsedUs_ += dt;
    }
    started_ = true;
    lastUs_ = us;
    samples_++;

    const double t = elapsedUs_ * 1e-6;
    nav_t f[3], w[3];
    for (int i = 0; i < 3; i++) {
      f[i] = (nav_t)(a[i] * 9.80665 / ACCEL_COUNTS_PER_G);
      w[i] = (nav_t)(g[i] / GYRO_COUNTS_PER_DPS * SaathiNav::DEG);
    }
    nav_.update(t, f, w);
    const NavStatus& s = nav_.status();
    if (!ready_ && s.state == NAV_STATE_NAV)
      ready_ = true;
    if (!ready_)
      return;

    if (s.floor != 0 || fabs(s.height) >= LEVEL_CHANGE_M ||
        abs(nav_.flight()) >= LEVEL_CHANGE_STRIDES)
      guide_.stop(Cue::LevelChange);
    if (gap_)
      guide_.stop(Cue::DataGap);
    if (nav_.trailTotal() != trailSeen_) {
      trailSeen_ = nav_.trailTotal();
      const NavTrailPoint p = nav_.trailAt(nav_.trailCount() - 1);
      guide_.add(p.x, p.y);
    }
    if (guide_.returning() && !guide_.blocked()) {
      const nav_t* p = nav_.position();
      guide_.update(p[0], p[1], nav_.yaw(), s.in_stance && nav_.booked());
    }
  }

  // The wearer asked for the way back. Refused while aligning, after a data
  // gap, while the foot is moving, or with no route recorded.
  bool beginReturn() {
    if (!ready_ || gap_)
      return false;
    const NavStatus& s = nav_.status();
    if (s.still_s < RETURN_MIN_STILL_S)
      return false;
    const nav_t* p = nav_.position();
    return guide_.begin(p[0], p[1]);
  }

  NavView view() {
    const NavStatus& s = nav_.status();
    NavView v;
    v.aligned = ready_;
    v.gap = gap_;
    v.inStance = s.in_stance;
    v.x = (float)s.x;
    v.y = (float)s.y;
    v.height = (float)s.height;
    v.floor = s.floor;
    v.steps = s.steps;
    v.path = (float)s.distance;
    v.fromStart = (float)s.from_start;
    v.returning = guide_.returning();
    v.cue = guide_.cue();
    v.hasAngle = guide_.hasAngle();
    v.angle = (float)guide_.angle();
    v.hasRange = guide_.hasRange();
    v.range = (float)guide_.range();
    v.breadcrumbs = (uint16_t)(guide_.count() - 1);
    v.samples = samples_;
    return v;
  }

  uint32_t restarts() const { return restarts_; }
  double seconds() const { return elapsedUs_ * 1e-6; }
  SaathiNav& filter() { return nav_; }
  Guide& guide() { return guide_; }

private:
  SaathiNav nav_;
  Guide guide_;
  bool started_, ready_, gap_;
  uint64_t elapsedUs_;
  uint32_t lastUs_;
  uint32_t trailSeen_;
  uint32_t samples_;
  uint32_t restarts_;
};

#endif

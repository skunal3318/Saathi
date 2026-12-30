// Back-to-exit guidance: breadcrumbs laid on the way in, followed in reverse
// on the way out. Port of the Guide class in dashboard/guidance.py; the
// thresholds and the order of the checks are the same so both give the same
// cues on the same walk.
//
// Plain C++ with no hardware access, so it builds on a laptop as well.
#ifndef SAATHI_GUIDE_H
#define SAATHI_GUIDE_H

#include <math.h>
#include <stdint.h>

#include "saathi_nav.h"

enum class Cue : uint8_t {
  Outbound = 0,   // still walking in, breadcrumbs are being laid
  Straight,
  Left,
  Right,
  UTurn,
  WaitForStance,  // foot in the air, heading not trusted
  OffRoute,       // more than 2 m from the next breadcrumb
  NearStart,      // last breadcrumb reached
  // Reasons guidance has stopped for this session.
  UncertainStride,
  LevelChange,
  LeftEntryArea,
  DataGap,
  RouteFull,
};

inline const char* cueName(Cue cue) {
  switch (cue) {
  case Cue::Straight:        return "STRAIGHT";
  case Cue::Left:            return "LEFT";
  case Cue::Right:           return "RIGHT";
  case Cue::UTurn:           return "U-TURN";
  case Cue::WaitForStance:   return "WAIT FOR STANCE";
  case Cue::OffRoute:        return "OFF ROUTE";
  case Cue::NearStart:       return "NEAR START";
  case Cue::UncertainStride: return "UNCERTAIN STRIDE";
  case Cue::LevelChange:     return "LEVEL CHANGE";
  case Cue::LeftEntryArea:   return "LEFT ENTRY AREA";
  case Cue::DataGap:         return "DATA GAP";
  case Cue::RouteFull:       return "ROUTE FULL";
  default:                   return "OUTBOUND";
  }
}

class Guide {
public:
  // One breadcrumb per metre plus one at each bend. 600 points cover a route
  // of roughly half a kilometre; past that guidance stops with RouteFull
  // instead of forgetting the way back to the entrance.
  static constexpr int CAPACITY = 600;

  static constexpr nav_t SPACING_M = (nav_t)1.0;
  static constexpr nav_t MIN_MOVE_M = (nav_t)0.05;
  static constexpr nav_t MAX_STRIDE_M = (nav_t)3.0;
  static constexpr nav_t BEND_DOT = (nav_t)0.82;      // about 35 degrees
  static constexpr nav_t BEND_MIN_M = (nav_t)0.15;
  static constexpr nav_t REACHED_M = (nav_t)0.5;
  static constexpr nav_t ARRIVED_M = (nav_t)1.0;      // around the entry point
  static constexpr int LOOK_AHEAD = 3;                // breadcrumbs
  static constexpr nav_t OFF_ROUTE_M = (nav_t)2.0;
  static constexpr nav_t ENTRY_AREA_M = (nav_t)1.5;
  static constexpr nav_t UTURN_DEG = (nav_t)150;
  static constexpr nav_t STRAIGHT_DEG = (nav_t)20;

  // forwardDeg: direction of the toe measured from the sensor X axis.
  explicit Guide(nav_t forwardDeg = (nav_t)-90) : forward_(forwardDeg) { reset(); }

  void reset() {
    px_[0] = py_[0] = 0;
    count_ = 1;
    lastX_ = lastY_ = 0;
    residual_ = 0;
    hasPrevious_ = false;
    previousX_ = previousY_ = 0;
    returning_ = blocked_ = false;
    index_ = 0;
    cue_ = Cue::Outbound;
    hasAngle_ = hasRange_ = false;
    angle_ = range_ = 0;
  }

  // A new stance position on the way in.
  void add(nav_t x, nav_t y) {
    if (returning_ || blocked_)
      return;
    const nav_t length = distance(lastX_, lastY_, x, y);
    if (length < MIN_MOVE_M)
      return;
    if (!isfinite(length) || length > MAX_STRIDE_M)
      return stop(Cue::UncertainStride);
    const nav_t dx = (x - lastX_) / length, dy = (y - lastY_) / length;
    // Keep a breadcrumb at a real bend even between the metre markers.
    if (hasPrevious_ && dx * previousX_ + dy * previousY_ < BEND_DOT) {
      if (distance(px_[count_ - 1], py_[count_ - 1], lastX_, lastY_) > BEND_MIN_M &&
          !push(lastX_, lastY_))
        return;
      residual_ = 0;
    }
    hasPrevious_ = true;
    previousX_ = dx;
    previousY_ = dy;
    nav_t offset = SPACING_M - residual_;
    while (offset <= length) {
      if (!push(lastX_ + offset * dx, lastY_ + offset * dy))
        return;
      offset += SPACING_M;
    }
    residual_ = length + SPACING_M - offset;
    lastX_ = x;
    lastY_ = y;
  }

  void stop(Cue why) {
    blocked_ = true;
    cue_ = why;
    hasAngle_ = hasRange_ = false;
  }

  // Start the walk back. False if there is nothing to follow.
  bool begin(nav_t x, nav_t y) {
    if (blocked_ || returning_ || count_ < 2)
      return false;
    returning_ = true;
    index_ = count_ - 1;
    if (distance(x, y, px_[index_], py_[index_]) <= REACHED_M)
      index_--;
    return true;
  }

  // Current position and heading. `stance` is true while the foot is flat on
  // the ground, the only time the heading can be trusted.
  void update(nav_t x, nav_t y, nav_t yaw, bool stance) {
    if (blocked_ || !returning_)
      return;
    if (index_ < 0) {
      if (distance(x, y, px_[0], py_[0]) > ENTRY_AREA_M)
        stop(Cue::LeftEntryArea);
      return;
    }
    if (stance) {
      // One stride of the instrumented foot is about as long as the spacing of
      // the breadcrumbs, so the foot can land beyond a breadcrumb without ever
      // being within reach of it. Aim at the nearest of the next few; when
      // off the route, at the nearest of all that are left.
      const int last = cue_ == Cue::OffRoute || index_ < LOOK_AHEAD ? 0 : index_ - LOOK_AHEAD;
      nav_t nearest = distance(x, y, px_[index_], py_[index_]);
      for (int j = index_ - 1; j >= last; j--) {
        const nav_t d = distance(x, y, px_[j], py_[j]);
        if (d < nearest) {
          nearest = d;
          index_ = j;
        }
      }
      // A breadcrumb is done with when the foot is on it, or already nearer
      // to the one after it than that one is to this. The entry point itself
      // counts as reached within ARRIVED_M: the position estimate is not
      // better than that after a walk.
      for (;;) {
        const nav_t d = distance(x, y, px_[index_], py_[index_]);
        if (index_ == 0) {
          if (d > ARRIVED_M)
            break;
          index_ = -1;
          cue_ = Cue::NearStart;
          hasAngle_ = hasRange_ = false;
          return;
        }
        const nav_t next = distance(x, y, px_[index_ - 1], py_[index_ - 1]);
        const nav_t step = distance(px_[index_], py_[index_], px_[index_ - 1], py_[index_ - 1]);
        if (d > REACHED_M && next >= step)
          break;
        index_--;
      }
    }
    const nav_t tx = px_[index_], ty = py_[index_];
    range_ = distance(x, y, tx, ty);
    hasRange_ = true;
    hasAngle_ = false;
    if (range_ > OFF_ROUTE_M) {
      cue_ = Cue::OffRoute;
    } else if (!stance) {
      cue_ = Cue::WaitForStance;
    } else {
      const double bearing = (atan2((double)(ty - y), (double)(tx - x)) - (double)yaw) *
                             (180.0 / 3.14159265358979323846);
      angle_ = (nav_t)remainder(bearing - (double)forward_, 360.0);
      hasAngle_ = true;
      const nav_t a = fabs(angle_);
      cue_ = a >= UTURN_DEG ? Cue::UTurn
           : a <= STRAIGHT_DEG ? Cue::Straight
           : angle_ > 0 ? Cue::Left : Cue::Right;
    }
  }

  Cue cue() const { return cue_; }
  bool returning() const { return returning_; }
  bool blocked() const { return blocked_; }
  bool finished() const { return returning_ && index_ < 0; }
  // Turn needed, degrees, positive to the left. Valid only when hasAngle().
  bool hasAngle() const { return hasAngle_; }
  nav_t angle() const { return angle_; }
  // Distance to the next breadcrumb, metres. Valid only when hasRange().
  bool hasRange() const { return hasRange_; }
  nav_t range() const { return range_; }

  int count() const { return count_; }          // includes the start point
  int index() const { return index_; }          // next breadcrumb while returning
  nav_t pointX(int i) const { return px_[i]; }
  nav_t pointY(int i) const { return py_[i]; }

private:
  static nav_t distance(nav_t ax, nav_t ay, nav_t bx, nav_t by) {
    return (nav_t)hypot((double)(bx - ax), (double)(by - ay));
  }

  bool push(nav_t x, nav_t y) {
    if (count_ >= CAPACITY) {
      stop(Cue::RouteFull);
      return false;
    }
    px_[count_] = x;
    py_[count_] = y;
    count_++;
    return true;
  }

  nav_t forward_;
  nav_t px_[CAPACITY], py_[CAPACITY];
  int count_;
  nav_t lastX_, lastY_, residual_;
  bool hasPrevious_;
  nav_t previousX_, previousY_;
  bool returning_, blocked_;
  int index_;
  Cue cue_;
  bool hasAngle_, hasRange_;
  nav_t angle_, range_;
};

#endif

// Floor changes confirmed by the barometer.
//
// The stair steps counted by the foot sensor say that the wearer has climbed;
// the pressure change on the landing has to agree before the floor number
// moves. Pressure alone never changes the floor, and neither do steps alone.
//
// Port of the Barometer class in dashboard/telemetry.py and of
// dashboard/landings.py, with the same limits and the same order of checks.
// Plain C++ with no hardware access. The arithmetic is in double: it runs ten
// times a second and the pressure differences are small against 100 kPa.
#ifndef SAATHI_FLOORS_H
#define SAATHI_FLOORS_H

#include <math.h>
#include <stdint.h>

namespace floors {

// Median of n values (n <= 100). Even counts give the mean of the middle two.
inline double median(const double* values, int n) {
  double sorted[100];
  for (int i = 0; i < n; i++) {
    double v = values[i];
    int j = i;
    while (j > 0 && sorted[j - 1] > v) {
      sorted[j] = sorted[j - 1];
      j--;
    }
    sorted[j] = v;
  }
  return n % 2 ? sorted[n / 2] : 0.5 * (sorted[n / 2 - 1] + sorted[n / 2]);
}

// Keeps the last N values in arrival order.
template <int N> struct Recent {
  double value[N];
  int count = 0;
  void clear() { count = 0; }
  void add(double v) {
    if (count == N) {
      for (int i = 1; i < N; i++)
        value[i - 1] = value[i];
      count--;
    }
    value[count++] = v;
  }
};

enum class BaroState : uint8_t { Waiting, Unstable, Ready };

// Pressure to height above the level where the wearer stood still at start.
class Barometer {
public:
  static constexpr double MAX_AGE_S = 0.5;        // older readings restart the smoothing
  static constexpr double LANDING_STILL_S = 0.75; // readings count for a landing after this
  static constexpr double BASE_STILL_S = 2.0;
  static constexpr int BASE_READINGS = 100;       // 10 s at 10 Hz
  static constexpr double BASE_SPREAD_PA = 18.0;
  static constexpr double SMOOTHING = 0.18;

  void reset() { *this = Barometer(); }

  // One reading. t in seconds on the filter's clock, p in Pa, still = seconds
  // since the foot last moved.
  void pressure(double t, double p, double still) {
    if (t - last_ > MAX_AGE_S) {
      window_.clear();
      raw_.clear();
      landing_.clear();
      hasHeight_ = false;
    }
    last_ = t;
    if (still < LANDING_STILL_S)
      landing_.clear();
    count_++;
    raw_.add(p);
    const double x = median(raw_.value, raw_.count);
    p_ = hasHeight_ ? p_ + SMOOTHING * (x - p_) : x;
    if (state_ != BaroState::Ready) {
      if (still < BASE_STILL_S)
        window_.clear();
      else
        window_.add(x);
      if (window_.count < BASE_READINGS)
        return;
      double low = window_.value[0], high = low;
      for (int i = 1; i < window_.count; i++) {
        low = fmin(low, window_.value[i]);
        high = fmax(high, window_.value[i]);
      }
      if (high - low > BASE_SPREAD_PA) {
        state_ = BaroState::Unstable;
        return;
      }
      base_ = median(window_.value, window_.count);
      p_ = base_;
      state_ = BaroState::Ready;
    }
    height_ = 44330.0 * (1.0 - pow(p_ / base_, 0.190295));
    hasHeight_ = true;
    if (still >= LANDING_STILL_S)
      landing_.add(height_);
  }

  BaroState state() const { return state_; }
  bool hasHeight() const { return hasHeight_; }
  double height() const { return height_; }           // m above the start level
  double last() const { return last_; }
  uint32_t count() const { return count_; }
  int landingCount() const { return landing_.count; }
  double landingHeight() const { return median(landing_.value, landing_.count); }

private:
  Recent<5> raw_;
  Recent<100> window_;
  Recent<50> landing_;
  BaroState state_ = BaroState::Waiting;
  bool hasHeight_ = false;
  double base_ = 0, p_ = 0, height_ = 0;
  double last_ = -100;
  uint32_t count_ = 0;
};

enum class Verdict : uint8_t { None, Up, Down, Unresolved };

// Collects the stair steps of one flight and settles it on the landing.
class Landings {
public:
  static constexpr double BURST_RATE_DPS = 30;    // foot rotating: part of a step
  static constexpr double BURST_GAP_S = 0.65;
  static constexpr double SETTLE_S = 4.0;         // stand this long on the landing
  static constexpr int MIN_LANDING_READINGS = 20;
  static constexpr int MAX_MOVES = 64;

  // rise: height of one flight of stairs, riser: height of one step, metres.
  explicit Landings(double rise = 1.32, double riser = 0.2032) : rise_(rise), riser_(riser) {}

  void reset() { *this = Landings(rise_, riser_); }

  // Every IMU sample: angular rate in rad/s.
  void observe(double t, double wx, double wy, double wz) {
    const double rate = sqrt(wx * wx + wy * wy + wz * wz) * (180.0 / 3.14159265358979323846);
    if (rate <= BURST_RATE_DPS)
      return;
    if (t - lastMove_ > BURST_GAP_S) {
      if (bursts_ == MAX_BURSTS) {
        for (int i = 1; i < MAX_BURSTS; i++)
          burst_[i - 1] = burst_[i];
        bursts_--;
      }
      burst_[bursts_++] = {t, t, rate, 0.0};
    }
    if (!bursts_)
      return;
    Burst& b = burst_[bursts_ - 1];
    b.area += fmin(0.01, t - b.end) * rate;
    b.end = lastMove_ = t;
    b.peak = fmax(rate, b.peak);
  }

  // Each time the foot comes to rest: dz is the change of stair height.
  void contact(double t, double dz) {
    // A large rise is split into several steps only with separate swings of
    // the foot to show for it.
    int swings = 0;
    for (int i = 0; i < bursts_; i++) {
      const Burst& b = burst_[i];
      swings += b.start > lastContact_ && b.end - b.start >= 0.25 && b.peak >= 45 && b.area >= 12;
    }
    lastContact_ = t;
    if (dz == 0)
      return;
    const double each = swings ? fabs(dz) / swings : 0;
    const int count = swings >= 2 && fabs(dz) >= 0.30 && each >= 0.10 && each <= 0.30 ? swings : 1;
    if (moves_ < MAX_MOVES)
      move_[moves_++] = {dz, count};
    checked_ = false;
  }

  // Every sample. Returns Up or Down once, when a flight has been confirmed.
  Verdict check(double t, double still, const Barometer& baro) {
    if (checked_ || !moves_ || still < SETTLE_S)
      return Verdict::None;
    if (!baro.hasHeight() || t - baro.last() > Barometer::MAX_AGE_S ||
        baro.landingCount() < MIN_LANDING_READINGS)
      return Verdict::None;      // waiting for pressure
    checked_ = true;
    const double settled = baro.landingHeight();
    const double change = settled - anchor_;
    const int direction = change > 0 ? 1 : -1;
    double total = 0, sum = 0;
    int count = 0;
    bool consistent = true;
    for (int i = 0; i < moves_; i++) {
      total += fabs(move_[i].dz);
      sum += move_[i].dz;
      count += move_[i].count;
      consistent = consistent && direction * move_[i].dz > 0;
    }
    // A flight needs several separate steps, and the steps and the pressure
    // have to tell the same story about how far the wearer climbed.
    const bool credible = moves_ >= 3 && fabs(change) >= 0.65 * rise_ &&
                          fabs(change) <= 1.35 * rise_ && total >= 0.55 * rise_ &&
                          total <= 1.55 * rise_ && fabs(total - fabs(change)) <= 0.55 * rise_;
    Verdict verdict = Verdict::Unresolved;
    if (credible &&
        (consistent || (direction * sum > 0 && fabs(total - fabs(change)) <= 0.3 * rise_))) {
      // One instrumented shoe on every second step: most rises are two risers.
      int doubles = 0;
      for (int i = 0; i < moves_; i++) {
        const double span = fabs(move_[i].dz) / riser_;
        doubles += span >= 1.5 && span <= 2.7;
      }
      if (2 * doubles > moves_) {
        count = 0;
        for (int i = 0; i < moves_; i++)
          count += fabs(move_[i].dz) / riser_ >= 1.5 ? 2 : 1;
      }
      if (direction > 0)
        up_ += count;
      else
        down_ += count;
      floor_ += direction;
      anchor_ = settled;
      accepted_++;
      verdict = direction > 0 ? Verdict::Up : Verdict::Down;
    }
    moves_ = 0;
    return verdict;
  }

  int floor() const { return floor_; }
  int up() const { return up_; }                 // stair steps, including inferred ones
  int down() const { return down_; }
  int accepted() const { return accepted_; }     // flights confirmed
  bool pending() const { return moves_ > 0; }    // stair steps waiting for a landing

private:
  static constexpr int MAX_BURSTS = 32;
  struct Burst {
    double start, end, peak, area;
  };
  struct Move {
    double dz;
    int count;
  };

  double rise_, riser_;
  Burst burst_[MAX_BURSTS];
  int bursts_ = 0;
  double lastMove_ = -100, lastContact_ = 0;
  Move move_[MAX_MOVES];
  int moves_ = 0;
  bool checked_ = false;
  int floor_ = 0, up_ = 0, down_ = 0, accepted_ = 0;
  double anchor_ = 0;
};

} // namespace floors

#endif

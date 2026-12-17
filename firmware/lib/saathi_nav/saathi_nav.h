// SAATHI navigation filter: foot-mounted ZUPT error-state EKF.
// Port of dashboard/saathi_rt.py (class SaathiFilter) for the ESP32.
#ifndef SAATHI_NAV_H
#define SAATHI_NAV_H

#include <stdint.h>

// Scalar type of the filter. The ESP32 FPU is single precision, so float is
// the default. Define SAATHI_NAV_DOUBLE to build the reference version that
// is compared against the Python filter on the host.
#ifdef SAATHI_NAV_DOUBLE
typedef double nav_t;
#else
typedef float nav_t;
#endif

enum NavState : uint8_t { NAV_STATE_ALIGN = 0, NAV_STATE_NAV = 1 };
enum NavAlarm : uint8_t { NAV_ALARM_OK = 0, NAV_ALARM_PRE = 1, NAV_ALARM_ALARM = 2 };

// Same fields as SaathiFilter.status() in Python, plus in_stance.
struct NavStatus {
    NavState state;
    nav_t x;            // m, navigation frame (yaw = 0 at alignment)
    nav_t y;
    nav_t height;       // m, sum of booked stair rises (level_h)
    int32_t floor;
    uint32_t steps;
    nav_t distance;     // m, horizontal path length over booked steps
    nav_t from_start;   // m, straight-line distance from the origin
    nav_t still_s;      // s since the last real motion
    NavAlarm alarm;
    uint32_t stair_up;
    uint32_t stair_down;
    bool in_stance;
};

struct NavTrailPoint {
    nav_t x;
    nav_t y;
    nav_t height;
};

class SaathiNav {
public:
    // Tuning constants. Names and values are those of the Python class.
    // Quantities compared against timestamps are double, see update().
    static constexpr double DEG = 3.14159265358979323846 / 180.0;

    static constexpr nav_t G = (nav_t)9.80665;
    // stance detector
    static constexpr int WIN = 10;
    static constexpr nav_t SIG_A = (nav_t)0.01;
    static constexpr nav_t SIG_W = (nav_t)(0.1 * DEG);
    static constexpr nav_t GAMMA = (nav_t)4500;
    // EKF noise
    static constexpr nav_t SIG_ACC = (nav_t)0.5;
    static constexpr nav_t SIG_GYRO = (nav_t)(0.5 * DEG);
    static constexpr nav_t SIG_ZUPT = (nav_t)0.01;
    // behaviour
    static constexpr double ALIGN_S = 3.0;
    static constexpr nav_t STAIR_RISE_M = (nav_t)0.09;
    static constexpr nav_t MIN_STAIR_GRADE = (nav_t)0.10;
    static constexpr nav_t BIAS_TAU_S = (nav_t)5.0;
    static constexpr double BIAS_MIN_STILL_S = 1.0;
    static constexpr nav_t BIAS_MAX_W = (nav_t)(3.0 * DEG);
    static constexpr double MIN_STANCE_S = 0.08;
    static constexpr int FLIGHT_MIN_STRIDES = 3;
    static constexpr nav_t MOTION_W = (nav_t)(15.0 * DEG);
    static constexpr double PRE_ALARM_S = 20.0;
    static constexpr double ALARM_S = 30.0;

    // Limits that are bare numbers in the Python code.
    static constexpr nav_t ALIGN_MAX_W = (nav_t)(8.0 * DEG);   // rad/s
    static constexpr nav_t ALIGN_MAX_DF = (nav_t)0.6;          // m/s^2 off 1 g
    static constexpr double MAX_DT_S = 0.1;                    // longer gaps are skipped
    static constexpr nav_t MIN_STEP_M = (nav_t)0.05;
    static constexpr int LEVEL_STEPS_END_FLIGHT = 4;
    static constexpr double FLIGHT_PAUSE_S = 2.0;
    static constexpr int STILL_WIN = 5;
    static constexpr nav_t STILL_GAMMA = (nav_t)30000;

    // Breadcrumb buffer: stance-mean positions. When it is full the oldest
    // point is dropped, so the buffer always holds the most recent part of
    // the path. trailTotal() keeps counting.
    static constexpr int TRAIL_CAP = 512;

    SaathiNav();

    // Back to the state right after construction. Calibration is kept.
    void reset();

    // Accelerometer model: a_true = (a_raw - bias) / scale, per axis.
    void setCalibration(const nav_t bias[3], const nav_t scale[3]);
    void clearCalibration();

    // One IMU sample. t in seconds, f = specific force in m/s^2 (body frame,
    // uncalibrated), w = angular rate in rad/s.
    // The timestamp is double in both builds: a float holds 5 ms steps only
    // for a few minutes before dt becomes visibly quantised. All state and
    // all per-sample maths use nav_t.
    void update(double t, const nav_t f_raw[3], const nav_t w[3]);

    // Man-down timer. Nothing is raised until arm() has been called.
    void arm(double t);
    void cancelPrealarm(double t);

    const NavStatus& status();

    // Breadcrumb trail, index 0 is the oldest point still stored.
    int trailCount() const { return trail_n_; }
    uint32_t trailTotal() const { return trail_total_; }
    NavTrailPoint trailAt(int i) const;

    // Extra read-only state used by the dashboard logic.
    const nav_t* position() const { return p_; }          // x, y, z
    const nav_t* velocity() const { return v_; }
    const nav_t* gyroBias() const { return gbias_; }
    const nav_t* rotation() const { return &R_[0][0]; }   // row-major body-to-nav
    nav_t yaw() const;
    int flight() const { return flight_; }
    bool booked() const { return booked_; }
    nav_t idleSeconds() const { return (nav_t)idle_s_; }

    static const char* stateName(NavState s);
    static const char* alarmName(NavAlarm a);

private:
    bool isStance(int n, nav_t threshold) const;
    void propagateCovariance(const nav_t fn[3], nav_t dt);
    void zeroVelocityUpdate();
    void bookStance(double t);
    void checkFlightEnd(double stance_s);
    void pushTrail(nav_t x, nav_t y, nav_t h);

    bool has_calib_;
    nav_t cal_bias_[3];
    nav_t cal_scale_[3];

    NavState state_;

    // alignment: running sums instead of a sample list
    nav_t align_f_sum_[3];
    nav_t align_w_sum_[3];
    uint32_t align_n_;
    bool align_started_;
    double align_t0_;

    double t_prev_;

    // trailing window of calibrated samples for the stance detector
    nav_t win_f_[WIN][3];
    nav_t win_w_[WIN][3];
    int win_head_;      // next slot to write
    int win_n_;

    nav_t R_[3][3];
    nav_t p_[3];
    nav_t v_[3];
    nav_t P_[9][9];     // error state order: position, velocity, attitude
    nav_t gbias_[3];

    bool in_stance_;
    nav_t stance_sum_[3];
    uint32_t stance_n_;
    bool booked_;
    double stance_t0_;
    nav_t last_stance_pos_[3];

    nav_t level_h_;
    uint32_t steps_;
    uint32_t stair_up_;
    uint32_t stair_down_;
    int flight_;        // signed count of stair strides in the current flight
    int level_steps_;
    int32_t floor_;
    nav_t distance_;

    NavTrailPoint trail_[TRAIL_CAP];
    int trail_start_;
    int trail_n_;
    uint32_t trail_total_;

    double still_since_;
    double still_s_;
    NavAlarm alarm_;
    bool armed_;
    double timer_since_;
    double idle_s_;

    NavStatus status_;
};

#endif

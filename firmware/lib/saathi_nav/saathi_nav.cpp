// SAATHI navigation filter: foot-mounted ZUPT error-state EKF.
// Port of dashboard/saathi_rt.py. The order of operations follows the Python
// code line by line so that the double build reproduces its results.
#include "saathi_nav.h"

#include <math.h>

namespace {

// Math in the filter's own precision, so the float build never calls the
// double versions.
#ifdef SAATHI_NAV_DOUBLE
inline nav_t n_sin(nav_t x) { return sin(x); }
inline nav_t n_cos(nav_t x) { return cos(x); }
inline nav_t n_sqrt(nav_t x) { return sqrt(x); }
inline nav_t n_atan2(nav_t y, nav_t x) { return atan2(y, x); }
inline nav_t n_abs(nav_t x) { return fabs(x); }
#else
inline nav_t n_sin(nav_t x) { return sinf(x); }
inline nav_t n_cos(nav_t x) { return cosf(x); }
inline nav_t n_sqrt(nav_t x) { return sqrtf(x); }
inline nav_t n_atan2(nav_t y, nav_t x) { return atan2f(y, x); }
inline nav_t n_abs(nav_t x) { return fabsf(x); }
#endif

const nav_t ZERO = (nav_t)0;
const nav_t ONE = (nav_t)1;
const nav_t HALF = (nav_t)0.5;

inline nav_t norm3(const nav_t a[3]) {
    return n_sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
}

void mul33(const nav_t a[3][3], const nav_t b[3][3], nav_t out[3][3]) {
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            out[i][j] = a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j];
}

void copy33(const nav_t a[3][3], nav_t out[3][3]) {
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            out[i][j] = a[i][j];
}

// Rotation matrix of the rotation vector phi (Rodrigues formula).
void expSo3(const nav_t phi[3], nav_t out[3][3]) {
    const nav_t th = norm3(phi);
    nav_t k[3][3] = {{ZERO, -phi[2], phi[1]}, {phi[2], ZERO, -phi[0]}, {-phi[1], phi[0], ZERO}};
    if (th < (nav_t)1e-12) {
        for (int i = 0; i < 3; i++)
            for (int j = 0; j < 3; j++)
                out[i][j] = (i == j ? ONE : ZERO) + k[i][j];
        return;
    }
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            k[i][j] /= th;
    nav_t kk[3][3];
    mul33(k, k, kk);
    const nav_t s = n_sin(th);
    // 1 - cos(th) written as 2 sin^2(th/2). The angle per sample is about
    // 1e-3 rad, where 1 - cosf() keeps only one or two significant digits.
    const nav_t sh = n_sin(HALF * th);
    const nav_t c1 = (nav_t)2 * sh * sh;
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            out[i][j] = (i == j ? ONE : ZERO) + s * k[i][j] + c1 * kk[i][j];
}

// One step towards the nearest rotation matrix: R <- R + (I - R R^T) R / 2.
// The Python filter never does this and in double it does not need to. In
// float the product of many small rotations slowly gains scale (about 3e-4
// after 20 minutes at 200 Hz), which stretches every stride by that factor.
void orthonormalise(nav_t r[3][3]) {
    nav_t e[3][3], c[3][3];
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            e[i][j] = (i == j ? ONE : ZERO) -
                      (r[i][0] * r[j][0] + r[i][1] * r[j][1] + r[i][2] * r[j][2]);
    mul33(e, r, c);
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            r[i][j] += HALF * c[i][j];
}

// Roll and pitch from the mean specific force at rest, yaw = 0. R = Ry * Rx.
void attitudeFromGravity(const nav_t f[3], nav_t out[3][3]) {
    const nav_t roll = n_atan2(f[1], f[2]);
    const nav_t pitch = n_atan2(-f[0], n_sqrt(f[1] * f[1] + f[2] * f[2]));
    const nav_t cr = n_cos(roll), sr = n_sin(roll);
    const nav_t cp = n_cos(pitch), sp = n_sin(pitch);
    out[0][0] = cp;   out[0][1] = sp * sr;  out[0][2] = sp * cr;
    out[1][0] = ZERO; out[1][1] = cr;       out[1][2] = -sr;
    out[2][0] = -sp;  out[2][1] = cp * sr;  out[2][2] = cp * cr;
}

// Closed-form inverse of a 3x3 matrix (adjugate over determinant).
void inv33(const nav_t m[3][3], nav_t out[3][3]) {
    const nav_t c00 = m[1][1] * m[2][2] - m[1][2] * m[2][1];
    const nav_t c01 = m[1][2] * m[2][0] - m[1][0] * m[2][2];
    const nav_t c02 = m[1][0] * m[2][1] - m[1][1] * m[2][0];
    const nav_t det = m[0][0] * c00 + m[0][1] * c01 + m[0][2] * c02;
    const nav_t d = ONE / det;
    out[0][0] = c00 * d;
    out[1][0] = c01 * d;
    out[2][0] = c02 * d;
    out[0][1] = (m[0][2] * m[2][1] - m[0][1] * m[2][2]) * d;
    out[1][1] = (m[0][0] * m[2][2] - m[0][2] * m[2][0]) * d;
    out[2][1] = (m[0][1] * m[2][0] - m[0][0] * m[2][1]) * d;
    out[0][2] = (m[0][1] * m[1][2] - m[0][2] * m[1][1]) * d;
    out[1][2] = (m[0][2] * m[1][0] - m[0][0] * m[1][2]) * d;
    out[2][2] = (m[0][0] * m[1][1] - m[0][1] * m[1][0]) * d;
}

}  // namespace

SaathiNav::SaathiNav() {
    has_calib_ = false;
    for (int i = 0; i < 3; i++) {
        cal_bias_[i] = ZERO;
        cal_scale_[i] = ONE;
    }
    reset();
}

void SaathiNav::reset() {
    state_ = NAV_STATE_ALIGN;
    align_n_ = 0;
    align_started_ = false;
    align_t0_ = 0.0;
    t_prev_ = 0.0;
    win_head_ = 0;
    win_n_ = 0;
    for (int i = 0; i < 3; i++) {
        align_f_sum_[i] = ZERO;
        align_w_sum_[i] = ZERO;
        p_[i] = ZERO;
        v_[i] = ZERO;
        gbias_[i] = ZERO;
        stance_sum_[i] = ZERO;
        last_stance_pos_[i] = ZERO;
        for (int j = 0; j < 3; j++)
            R_[i][j] = (i == j ? ONE : ZERO);
    }
    for (int i = 0; i < WIN; i++)
        for (int j = 0; j < 3; j++) {
            win_f_[i][j] = ZERO;
            win_w_[i][j] = ZERO;
        }
    const nav_t att0 = (nav_t)(0.1 * DEG) * (nav_t)(0.1 * DEG);
    for (int i = 0; i < 9; i++)
        for (int j = 0; j < 9; j++)
            P_[i][j] = ZERO;
    for (int i = 0; i < 6; i++)
        P_[i][i] = (nav_t)1e-6;
    for (int i = 6; i < 9; i++)
        P_[i][i] = att0;

    in_stance_ = false;
    stance_n_ = 0;
    booked_ = false;
    stance_t0_ = 0.0;
    level_h_ = ZERO;
    steps_ = 0;
    stair_up_ = 0;
    stair_down_ = 0;
    flight_ = 0;
    level_steps_ = 0;
    floor_ = 0;
    distance_ = ZERO;
    trail_start_ = 0;
    trail_n_ = 0;
    trail_total_ = 0;
    still_since_ = 0.0;
    still_s_ = 0.0;
    alarm_ = NAV_ALARM_OK;
    armed_ = false;
    timer_since_ = 0.0;
    idle_s_ = 0.0;
    status();
}

void SaathiNav::setCalibration(const nav_t bias[3], const nav_t scale[3]) {
    for (int i = 0; i < 3; i++) {
        cal_bias_[i] = bias[i];
        cal_scale_[i] = scale[i];
    }
    has_calib_ = true;
}

void SaathiNav::clearCalibration() {
    has_calib_ = false;
}

// SHOE/GLRT statistic over the last n samples of the window.
bool SaathiNav::isStance(int n, nav_t threshold) const {
    if (win_n_ < n)
        return true;    // not enough samples yet: assume the foot is down
    int first = win_head_ - n;
    if (first < 0)
        first += WIN;

    nav_t fm[3] = {ZERO, ZERO, ZERO};
    for (int k = 0; k < n; k++) {
        const nav_t* f = win_f_[(first + k) % WIN];
        fm[0] += f[0];
        fm[1] += f[1];
        fm[2] += f[2];
    }
    const nav_t inv_n = ONE / (nav_t)n;
    for (int i = 0; i < 3; i++)
        fm[i] *= inv_n;
    const nav_t g_over_norm = G / norm3(fm);
    const nav_t gu[3] = {fm[0] * g_over_norm, fm[1] * g_over_norm, fm[2] * g_over_norm};

    nav_t sum_a = ZERO, sum_w = ZERO;
    for (int k = 0; k < n; k++) {
        const int idx = (first + k) % WIN;
        for (int i = 0; i < 3; i++) {
            const nav_t da = win_f_[idx][i] - gu[i];
            const nav_t dw = win_w_[idx][i] - gbias_[i];
            sum_a += da * da;
            sum_w += dw * dw;
        }
    }
    const nav_t T = (sum_a / (SIG_A * SIG_A) + sum_w / (SIG_W * SIG_W)) * inv_n;
    return T < threshold;
}

// P = F P F^T + G Q G^T with
//   F = I + [0 dt*I 0; 0 0 A; 0 0 0],  A = -skew(fn) * dt,
// done as row operations followed by column operations on P.
// G Q G^T only fills the velocity and attitude diagonal blocks.
void SaathiNav::propagateCovariance(const nav_t fn[3], nav_t dt) {
    const nav_t A[3][3] = {
        {ZERO, fn[2] * dt, -fn[1] * dt},
        {-fn[2] * dt, ZERO, fn[0] * dt},
        {fn[1] * dt, -fn[0] * dt, ZERO}};

    // rows: F * P. Position rows first, they need the old velocity rows.
    for (int j = 0; j < 9; j++) {
        for (int i = 0; i < 3; i++)
            P_[i][j] += dt * P_[3 + i][j];
        for (int i = 0; i < 3; i++)
            P_[3 + i][j] += A[i][0] * P_[6][j] + A[i][1] * P_[7][j] + A[i][2] * P_[8][j];
    }
    // columns: (F P) * F^T
    for (int i = 0; i < 9; i++) {
        for (int j = 0; j < 3; j++)
            P_[i][j] += dt * P_[i][3 + j];
        for (int j = 0; j < 3; j++)
            P_[i][3 + j] += P_[i][6] * A[j][0] + P_[i][7] * A[j][1] + P_[i][8] * A[j][2];
    }

    // Process noise. R R^T is computed rather than assumed to be I because
    // the Python code does the same product with the stored R.
    const nav_t qa = SIG_ACC * SIG_ACC * dt * dt;
    const nav_t qg = SIG_GYRO * SIG_GYRO * dt * dt;
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++) {
            const nav_t rrt = R_[i][0] * R_[j][0] + R_[i][1] * R_[j][1] + R_[i][2] * R_[j][2];
            P_[3 + i][3 + j] += qa * rrt;
            P_[6 + i][6 + j] += qg * rrt;
        }
}

// Zero-velocity update. H picks the velocity block, so S is the 3x3 velocity
// block of P plus R, and K is three columns of P times S^-1.
void SaathiNav::zeroVelocityUpdate() {
    nav_t S[3][3], Si[3][3];
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            S[i][j] = P_[3 + i][3 + j] + (i == j ? SIG_ZUPT * SIG_ZUPT : ZERO);
    inv33(S, Si);

    nav_t K[9][3];
    for (int i = 0; i < 9; i++)
        for (int j = 0; j < 3; j++)
            K[i][j] = P_[i][3] * Si[0][j] + P_[i][4] * Si[1][j] + P_[i][5] * Si[2][j];

    nav_t dx[9];
    for (int i = 0; i < 9; i++)
        dx[i] = -(K[i][0] * v_[0] + K[i][1] * v_[1] + K[i][2] * v_[2]);

    for (int i = 0; i < 3; i++) {
        p_[i] += dx[i];
        v_[i] += dx[3 + i];
    }
    nav_t dR[3][3], Rn[3][3];
    expSo3(&dx[6], dR);
    mul33(dR, R_, Rn);
    copy33(Rn, R_);

    // P = (I - K H) P = P - K * (velocity rows of P)
    nav_t Pv[3][9];
    for (int k = 0; k < 3; k++)
        for (int j = 0; j < 9; j++)
            Pv[k][j] = P_[3 + k][j];
    for (int i = 0; i < 9; i++)
        for (int j = 0; j < 9; j++)
            P_[i][j] -= K[i][0] * Pv[0][j] + K[i][1] * Pv[1][j] + K[i][2] * Pv[2][j];
    for (int i = 0; i < 9; i++)
        for (int j = i + 1; j < 9; j++) {
            const nav_t m = (P_[i][j] + P_[j][i]) * HALF;
            P_[i][j] = m;
            P_[j][i] = m;
        }
}

void SaathiNav::pushTrail(nav_t x, nav_t y, nav_t h) {
    int slot;
    if (trail_n_ < TRAIL_CAP) {
        slot = (trail_start_ + trail_n_) % TRAIL_CAP;
        trail_n_++;
    } else {
        slot = trail_start_;                        // overwrite the oldest point
        trail_start_ = (trail_start_ + 1) % TRAIL_CAP;
    }
    trail_[slot].x = x;
    trail_[slot].y = y;
    trail_[slot].height = h;
    trail_total_++;
}

NavTrailPoint SaathiNav::trailAt(int i) const {
    if (i < 0 || i >= trail_n_) {
        const NavTrailPoint none = {ZERO, ZERO, ZERO};
        return none;
    }
    return trail_[(trail_start_ + i) % TRAIL_CAP];
}

// Book once at stable contact, including the last step before a pause.
void SaathiNav::bookStance(double t) {
    if (stance_n_ == 0 || t - stance_t0_ < MIN_STANCE_S)
        return;                                     // too short to be a real footfall
    const nav_t inv_n = ONE / (nav_t)stance_n_;
    const nav_t pm[3] = {stance_sum_[0] * inv_n, stance_sum_[1] * inv_n, stance_sum_[2] * inv_n};
    const nav_t dz = pm[2] - last_stance_pos_[2];
    const nav_t ex = pm[0] - last_stance_pos_[0];
    const nav_t ey = pm[1] - last_stance_pos_[1];
    const nav_t dxy = n_sqrt(ex * ex + ey * ey);
    const nav_t adz = n_abs(dz);

    if (dxy > MIN_STEP_M || adz > STAIR_RISE_M) {
        steps_++;
        distance_ += dxy;
    }
    // Several missed contacts can accumulate vertical drift over a long
    // horizontal interval, so a rise also has to be steep enough.
    const nav_t grade_rise = MIN_STAIR_GRADE * dxy;
    const nav_t min_rise = STAIR_RISE_M > grade_rise ? STAIR_RISE_M : grade_rise;
    if (adz > min_rise) {
        const int d = dz > ZERO ? 1 : -1;
        level_h_ += dz;
        if (d > 0)
            stair_up_++;
        else
            stair_down_++;
        flight_ = (flight_ * d >= 0) ? flight_ + d : d;
        level_steps_ = 0;
    } else if (dxy > MIN_STEP_M) {
        level_steps_++;
        if (level_steps_ >= LEVEL_STEPS_END_FLIGHT)  // walked on: a short stair run is over
            flight_ = 0;
    }
    for (int i = 0; i < 3; i++)
        last_stance_pos_[i] = pm[i];
    pushTrail(pm[0], pm[1], level_h_);
}

// A flight counts as a floor change once the wearer pauses (landing or floor).
void SaathiNav::checkFlightEnd(double stance_s) {
    const int n = flight_ < 0 ? -flight_ : flight_;
    if (n >= FLIGHT_MIN_STRIDES && stance_s >= FLIGHT_PAUSE_S) {
        floor_ += flight_ > 0 ? 1 : -1;
        flight_ = 0;
    }
}

void SaathiNav::update(double t, const nav_t f_raw[3], const nav_t w[3]) {
    nav_t f[3];
    for (int i = 0; i < 3; i++)
        f[i] = has_calib_ ? (f_raw[i] - cal_bias_[i]) / cal_scale_[i] : f_raw[i];

    if (state_ == NAV_STATE_ALIGN) {
        const bool moving = norm3(w) > ALIGN_MAX_W || n_abs(norm3(f) - G) > ALIGN_MAX_DF;
        if (moving) {
            for (int i = 0; i < 3; i++) {
                align_f_sum_[i] = ZERO;
                align_w_sum_[i] = ZERO;
            }
            align_n_ = 0;
            align_started_ = false;
            return;
        }
        if (!align_started_) {
            align_started_ = true;
            align_t0_ = t;
        }
        for (int i = 0; i < 3; i++) {
            align_f_sum_[i] += f[i];
            align_w_sum_[i] += w[i];
        }
        align_n_++;
        if (t - align_t0_ >= ALIGN_S) {
            const nav_t inv_n = ONE / (nav_t)align_n_;
            const nav_t fm[3] = {align_f_sum_[0] * inv_n, align_f_sum_[1] * inv_n, align_f_sum_[2] * inv_n};
            attitudeFromGravity(fm, R_);
            for (int i = 0; i < 3; i++)
                gbias_[i] = align_w_sum_[i] * inv_n;
            state_ = NAV_STATE_NAV;
            t_prev_ = t;
            pushTrail(ZERO, ZERO, ZERO);
            for (int i = 0; i < 3; i++)
                last_stance_pos_[i] = ZERO;
            still_since_ = t;
        }
        return;
    }

    const double dt_s = t - t_prev_;
    t_prev_ = t;
    if (dt_s <= 0.0 || dt_s > MAX_DT_S)
        return;
    const nav_t dt = (nav_t)dt_s;

    for (int i = 0; i < 3; i++) {
        win_f_[win_head_][i] = f[i];
        win_w_[win_head_][i] = w[i];
    }
    win_head_ = (win_head_ + 1) % WIN;
    if (win_n_ < WIN)
        win_n_++;

    // strapdown
    const nav_t wc[3] = {w[0] - gbias_[0], w[1] - gbias_[1], w[2] - gbias_[2]};
    const nav_t phi[3] = {wc[0] * dt, wc[1] * dt, wc[2] * dt};
    nav_t dR[3][3], Rn[3][3];
    expSo3(phi, dR);
    mul33(R_, dR, Rn);
    copy33(Rn, R_);
    orthonormalise(R_);

    nav_t fn[3];    // specific force in the navigation frame
    for (int i = 0; i < 3; i++)
        fn[i] = R_[i][0] * f[0] + R_[i][1] * f[1] + R_[i][2] * f[2];
    const nav_t a_n[3] = {fn[0], fn[1], fn[2] - G};
    for (int i = 0; i < 3; i++) {
        v_[i] += a_n[i] * dt;
        p_[i] += v_[i] * dt;
    }

    propagateCovariance(fn, dt);

    const nav_t wc_norm = norm3(wc);
    const bool stance = isStance(WIN, GAMMA);
    if (stance) {
        zeroVelocityUpdate();
        // gyro-bias re-estimation, only while genuinely standing still
        if (stance_n_ == 0)
            stance_t0_ = t;
        if (t - stance_t0_ > BIAS_MIN_STILL_S && wc_norm < BIAS_MAX_W) {
            const nav_t alpha = dt / BIAS_TAU_S;
            for (int i = 0; i < 3; i++)
                gbias_[i] = (ONE - alpha) * gbias_[i] + alpha * w[i];
        }
        // The stance mean is only read when the stance is booked, so the sum
        // stops there. This keeps it small during long standing periods.
        if (!booked_) {
            for (int i = 0; i < 3; i++)
                stance_sum_[i] += p_[i];
            stance_n_++;
            if (t - stance_t0_ >= MIN_STANCE_S) {
                bookStance(t);
                booked_ = true;
            }
        }
        checkFlightEnd(t - stance_t0_);
    } else if (in_stance_) {
        booked_ = false;
        for (int i = 0; i < 3; i++)
            stance_sum_[i] = ZERO;
        stance_n_ = 0;
    }
    in_stance_ = stance;

    // man-down timer: any real motion resets it
    if (wc_norm > MOTION_W || !isStance(STILL_WIN, STILL_GAMMA))
        still_since_ = t;
    still_s_ = t - still_since_;
    if (!armed_)
        return;
    idle_s_ = t - (still_since_ > timer_since_ ? still_since_ : timer_since_);
    if (idle_s_ >= ALARM_S)
        alarm_ = NAV_ALARM_ALARM;
    else if (idle_s_ >= PRE_ALARM_S)
        alarm_ = NAV_ALARM_PRE;
    else
        alarm_ = NAV_ALARM_OK;
}

void SaathiNav::arm(double t) {
    armed_ = true;
    timer_since_ = t;
    idle_s_ = 0.0;
    alarm_ = NAV_ALARM_OK;
}

void SaathiNav::cancelPrealarm(double t) {
    if (alarm_ == NAV_ALARM_PRE)
        arm(t);
}

const NavStatus& SaathiNav::status() {
    status_.state = state_;
    status_.x = p_[0];
    status_.y = p_[1];
    status_.height = level_h_;
    status_.floor = floor_;
    status_.steps = steps_;
    status_.distance = distance_;
    status_.from_start = n_sqrt(p_[0] * p_[0] + p_[1] * p_[1]);
    status_.still_s = (nav_t)still_s_;
    status_.alarm = alarm_;
    status_.stair_up = stair_up_;
    status_.stair_down = stair_down_;
    status_.in_stance = in_stance_;
    return status_;
}

nav_t SaathiNav::yaw() const {
    return n_atan2(R_[1][0], R_[0][0]);
}

const char* SaathiNav::stateName(NavState s) {
    return s == NAV_STATE_NAV ? "NAV" : "ALIGN";
}

const char* SaathiNav::alarmName(NavAlarm a) {
    switch (a) {
    case NAV_ALARM_PRE: return "PRE-ALARM";
    case NAV_ALARM_ALARM: return "ALARM";
    default: return "OK";
    }
}

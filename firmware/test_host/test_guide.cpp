// Checks of the breadcrumb guide and of NavCore that need no recording.
// The first two are the cases in dashboard/test_guidance.py.
#include <cmath>
#include <cstdio>

#include "nav_core.h"

static int failures = 0;
#define CHECK(what)                                                    \
    do {                                                               \
        if (!(what)) {                                                 \
            printf("FAILED line %d: %s\n", __LINE__, #what);           \
            failures++;                                                \
        }                                                              \
    } while (0)

static const nav_t HALF_PI = (nav_t)1.57079632679489661923;

static void turns() {
    static Guide g(0);
    g.reset();
    g.add((nav_t)1.5, 0);
    g.add((nav_t)1.5, (nav_t)1.5);
    bool corner = false;
    for (int i = 0; i < g.count(); i++)
        corner |= g.pointX(i) == (nav_t)1.5 && g.pointY(i) == 0;
    CHECK(corner);
    CHECK(g.begin((nav_t)1.5, (nav_t)1.5));
    g.update((nav_t)1.5, (nav_t)1.5, HALF_PI, true);
    CHECK(g.cue() == Cue::UTurn);
    g.update((nav_t)1.5, 0, -HALF_PI, true);
    CHECK(g.cue() == Cue::Right);
    g.update((nav_t)1.5, 0, HALF_PI, true);
    CHECK(g.cue() == Cue::Left);
    g.update(0, 0, 0, true);
    CHECK(g.cue() == Cue::NearStart);
    CHECK(g.finished());
    g.update(0, (nav_t)0.5, 0, true);
    CHECK(g.cue() == Cue::NearStart);
    g.update(0, (nav_t)1.0, 0, true);
    CHECK(g.cue() == Cue::NearStart);
    g.update(0, (nav_t)1.6, 0, true);
    CHECK(g.cue() == Cue::LeftEntryArea);
}

static void order() {
    static Guide g;
    g.reset();
    g.add(0, (nav_t)-2.2);
    g.add(0, (nav_t)-4.1);
    CHECK(g.count() == 5);
    CHECK(g.begin(0, (nav_t)-4.1));
    CHECK(!g.begin(0, (nav_t)-4.1));
    g.update((nav_t)2.5, -3, 0, true);
    CHECK(g.cue() == Cue::OffRoute);
    g.update(0, -3, 0, false);
    CHECK(g.index() == 3);
    CHECK(g.cue() == Cue::WaitForStance);
    g.stop(Cue::LevelChange);
    g.update(0, -3, 0, true);
    CHECK(!g.hasAngle());
    CHECK(g.cue() == Cue::LevelChange);
}

// A stride is longer than the breadcrumb spacing: the foot lands beyond a
// breadcrumb without coming within reach of it, and the guide must not send
// the wearer back for it.
static void strides() {
    static Guide g;
    g.reset();
    g.add(0, (nav_t)-2.2);
    g.add(0, (nav_t)-4.1);
    g.add(0, (nav_t)-6.0);
    CHECK(g.count() == 7);
    CHECK(g.begin(0, (nav_t)-6.0));
    g.update((nav_t)0.3, (nav_t)-4.3, 2 * HALF_PI, true); // past the one at -5
    CHECK(g.index() == 3);
    CHECK(g.cue() == Cue::Straight);
    g.update((nav_t)2.6, (nav_t)-3.0, HALF_PI, true);
    CHECK(g.cue() == Cue::OffRoute);
    g.update((nav_t)0.2, (nav_t)-1.6, HALF_PI, true);   // back on the route further on
    CHECK(g.index() == 1);
    g.update((nav_t)0.4, (nav_t)-0.7, HALF_PI, true);   // within a metre of the entry
    CHECK(g.cue() == Cue::NearStart);
    CHECK(g.finished());
}

static void limits() {
    static Guide g;
    g.reset();
    CHECK(!g.begin(0, 0));                  // nothing recorded yet
    g.add((nav_t)0.01, 0);                  // too small to count
    CHECK(g.count() == 1);
    g.add((nav_t)3.5, 0);                   // longer than any stride
    CHECK(g.cue() == Cue::UncertainStride);
    g.reset();
    for (int i = 1; i <= 700 && !g.blocked(); i++)
        g.add((nav_t)i, 0);
    CHECK(g.cue() == Cue::RouteFull);
    CHECK(g.count() == Guide::CAPACITY);
}

// A sensor lying still: alignment completes, no steps, no return without a route.
static void core() {
    static NavCore c;
    const int16_t a[3] = {0, 0, 2048}, w[3] = {0, 0, 0};
    uint32_t us = 4000000000u;              // crosses the 32-bit wrap on the way
    for (int i = 0; i < 1200; i++, us += 5000)
        c.feed(us, a, w);
    NavView v = c.view();
    CHECK(v.aligned && !v.gap);
    CHECK(v.steps == 0 && v.floor == 0);
    CHECK(fabsf(v.fromStart) < 0.01f);
    CHECK(c.beginReturn() == ReturnAnswer::NoRoute);
    CHECK(fabs(c.seconds() - 1199 * 0.005) < 1e-9);
    c.feed(us + 300000, a, w);              // 0.3 s without samples, still at the start
    v = c.view();
    CHECK(!v.gap && !v.aligned && c.restarts() == 1);   // lines up again
    c.reset();
    c.feed(us, a, w);
    c.feed(us + 300000, a, w);              // a gap during alignment only restarts it
    CHECK(!c.view().gap && c.view().samples == 1);
}

int main() {
    turns();
    order();
    strides();
    limits();
    core();
    if (failures)
        return printf("%d guide checks failed\n", failures), 1;
    printf("all guide checks passed\n");
    return 0;
}

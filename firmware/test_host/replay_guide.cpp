// Replays a recorded walk through NavCore, the class that runs on the
// wearable, and prints every change of the guidance cue.
//
//   replay_guide recording.csv [--return-at seconds] [--forward-deg d]
//
// The recording is in SI units. It is converted back to raw MPU6050 counts
// and microsecond timestamps first, so NavCore sees what the firmware sees.
// compare_guide.py runs the dashboard code on the same counts and checks that
// both give the same cues.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "nav_core.h"

static bool parseRow(const char* line, double val[8]) {
    const char* s = line;
    for (int i = 0; i < 8; i++) {
        char* end;
        val[i] = strtod(s, &end);
        if (end == s)
            return false;
        s = end;
        if (i < 7 && *s++ != ',')
            return false;
    }
    return true;
}

int main(int argc, char** argv) {
    const char* path = nullptr;
    double returnAt = -1, forward = -90;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--return-at") && i + 1 < argc)
            returnAt = atof(argv[++i]);
        else if (!strcmp(argv[i], "--forward-deg") && i + 1 < argc)
            forward = atof(argv[++i]);
        else
            path = argv[i];
    }
    FILE* fp = path ? fopen(path, "r") : nullptr;
    if (!fp) {
        fprintf(stderr, "usage: replay_guide recording.csv [--return-at s] [--forward-deg d]\n");
        return 2;
    }

    static NavCore core((nav_t)forward);
    char line[1024];
    bool header = true, asked = returnAt < 0;
    Cue shown = Cue::Outbound;
    double t = 0;
    while (fgets(line, sizeof line, fp)) {
        double v[8];
        if (header || !parseRow(line, v)) {
            header = false;
            continue;
        }
        t = v[1];
        int16_t a[3], g[3];
        for (int i = 0; i < 3; i++) {
            a[i] = (int16_t)lround(v[2 + i] * 2048.0 / 9.80665);
            g[i] = (int16_t)lround(v[5 + i] * (180.0 / 3.14159265358979323846) * 16.4);
        }
        core.feed((uint32_t)llround(t * 1e6), a, g);
        if (!asked && t >= returnAt) {
            asked = true;
            printf("%.3f %s\n", t, core.beginReturn() ? "BEGIN RETURN" : "RETURN UNAVAILABLE");
        }
        const NavView view = core.view();
        if (view.cue != shown) {
            shown = view.cue;
            if (view.hasAngle)
                printf("%.3f %s %.1f %.2f\n", t, cueName(view.cue), (double)view.angle,
                       (double)view.range);
            else
                printf("%.3f %s\n", t, cueName(view.cue));
        }
    }
    fclose(fp);
    const NavView v = core.view();
    printf("END %.3f x %.3f y %.3f path %.2f from_start %.2f steps %lu floor %ld breadcrumbs %u\n",
           t, (double)v.x, (double)v.y, (double)v.path, (double)v.fromStart,
           (unsigned long)v.steps, (long)v.floor, (unsigned)v.breadcrumbs);
    return 0;
}

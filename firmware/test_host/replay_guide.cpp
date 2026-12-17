// Replays a recorded walk through NavCore, the class that runs on the
// wearable, and prints every change of the guidance cue.
//
//   replay_guide recording.csv [--return-at seconds] [--forward-deg d]
//                [--rise flight_height_m] [--calib bx by bz sx sy sz]
//
// The recording is in SI units. It is converted back to raw MPU6050 counts
// and microsecond timestamps first, so NavCore sees what the firmware sees.
// Barometer readings in the recording are passed on with their sample. Every
// confirmed floor change is printed as well. compare_guide.py and
// compare_floors.py run the dashboard code on the same counts and check that
// both give the same cues and the same floors.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "nav_core.h"

// Splits one CSV line. Returns the number of fields; blank fields are NAN.
static int parseRow(char* line, double val[12]) {
    int n = 0;
    char* s = line;
    while (n < 12) {
        char* end;
        val[n] = strtod(s, &end);
        if (end == s)
            val[n] = NAN;
        n++;
        s = strchr(end, ',');
        if (!s)
            break;
        s++;
    }
    return n;
}

int main(int argc, char** argv) {
    const char* path = nullptr;
    double returnAt = -1, forward = -90, rise = 1.32;
    nav_t bias[3], scale[3];
    bool calibrated = false;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--return-at") && i + 1 < argc)
            returnAt = atof(argv[++i]);
        else if (!strcmp(argv[i], "--forward-deg") && i + 1 < argc)
            forward = atof(argv[++i]);
        else if (!strcmp(argv[i], "--rise") && i + 1 < argc)
            rise = atof(argv[++i]);
        else if (!strcmp(argv[i], "--calib") && i + 6 < argc) {
            for (int k = 0; k < 3; k++)
                bias[k] = (nav_t)atof(argv[++i]);
            for (int k = 0; k < 3; k++)
                scale[k] = (nav_t)atof(argv[++i]);
            calibrated = true;
        } else
            path = argv[i];
    }
    FILE* fp = path ? fopen(path, "r") : nullptr;
    if (!fp) {
        fprintf(stderr, "usage: replay_guide recording.csv [--return-at s] [--forward-deg d]\n");
        return 2;
    }

    static NavCore core((nav_t)forward, rise);
    if (calibrated)
        core.setCalibration(bias, scale);
    int floor = 0;
    char line[1024];
    bool header = true, asked = returnAt < 0;
    Cue shown = Cue::Outbound;
    double t = 0;
    while (fgets(line, sizeof line, fp)) {
        double v[12];
        if (header) {
            header = false;
            continue;
        }
        const int fields = parseRow(line, v);
        bool complete = fields >= 8;
        for (int i = 1; i < 8 && complete; i++)
            complete = !std::isnan(v[i]);
        if (!complete)
            continue;
        t = v[1];
        int16_t a[3], g[3];
        for (int i = 0; i < 3; i++) {
            a[i] = (int16_t)lround(v[2 + i] * 2048.0 / 9.80665);
            g[i] = (int16_t)lround(v[5 + i] * (180.0 / 3.14159265358979323846) * 16.4);
        }
        BaroReading reading;
        const bool hasBaro = fields >= 11 && !std::isnan(v[9]) && !std::isnan(v[10]);
        if (hasBaro) {
            reading.us = (uint32_t)llround(v[9] * 1e6);
            reading.pascal = (int32_t)lround(v[10]);
        }
        core.feed((uint32_t)llround(t * 1e6), a, g, hasBaro ? &reading : nullptr);
        if (!asked && t >= returnAt) {
            asked = true;
            printf("%.3f %s\n", t, core.beginReturn() == ReturnAnswer::Started ? "BEGIN RETURN" : "RETURN UNAVAILABLE");
        }
        const NavView view = core.view();
        if (view.floor != floor) {
            floor = view.floor;
            printf("%.3f FLOOR %+d up %u down %u\n", t, floor, (unsigned)view.stairsUp,
                   (unsigned)view.stairsDown);
        }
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
    printf("END %.3f x %.3f y %.3f path %.2f from_start %.2f steps %lu floor %ld up %u down %u "
           "breadcrumbs %u\n",
           t, (double)v.x, (double)v.y, (double)v.path, (double)v.fromStart,
           (unsigned long)v.steps, (long)v.floor, (unsigned)v.stairsUp, (unsigned)v.stairsDown,
           (unsigned)v.breadcrumbs);
    return 0;
}

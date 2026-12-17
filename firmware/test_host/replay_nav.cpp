// Host replay of a SAATHI recording through the C++ navigation filter.
// Prints the final status as one JSON object; used by compare_nav.py.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "saathi_nav.h"

struct Sample {
    double t;
    double f[3];
    double w[3];
};

static void usage() {
    fprintf(stderr,
            "usage: replay_nav recording.csv [--calib accel_calib.json]\n"
            "                  [--trace N out.csv] [--repeat K]\n");
}

static bool readFile(const char* path, std::string& out) {
    FILE* fp = fopen(path, "rb");
    if (!fp)
        return false;
    char buf[4096];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, fp)) > 0)
        out.append(buf, n);
    fclose(fp);
    return true;
}

// Reads the three numbers of  "key": [a, b, c]  from the JSON text.
static bool readArray3(const std::string& text, const char* key, double out[3]) {
    const std::string quoted = std::string("\"") + key + "\"";
    size_t pos = text.find(quoted);
    if (pos == std::string::npos)
        return false;
    pos = text.find('[', pos);
    if (pos == std::string::npos)
        return false;
    const char* s = text.c_str() + pos + 1;
    for (int i = 0; i < 3; i++) {
        char* end;
        out[i] = strtod(s, &end);
        if (end == s)
            return false;
        s = end;
        while (*s == ' ' || *s == '\n' || *s == '\r' || *s == '\t' || *s == ',')
            s++;
    }
    return true;
}

// Columns: seq,t_s,ax,ay,az,gx,gy,gz[,bmp_seq,bmp_t_s,pressure_pa,temp_c].
// Rows with a blank or unreadable IMU field are skipped; the pressure
// columns are not used.
static bool readRecording(const char* path, std::vector<Sample>& rows) {
    FILE* fp = fopen(path, "r");
    if (!fp)
        return false;
    char line[1024];
    bool header = true;
    while (fgets(line, sizeof line, fp)) {
        if (header) {
            header = false;
            continue;
        }
        double val[8];
        const char* s = line;
        bool ok = true;
        for (int i = 0; i < 8 && ok; i++) {
            char* end;
            val[i] = strtod(s, &end);
            if (end == s)
                ok = false;
            s = end;
            if (i < 7) {
                if (*s != ',')
                    ok = false;
                s++;
            }
        }
        if (!ok)
            continue;
        Sample smp;
        smp.t = val[1];
        for (int i = 0; i < 3; i++) {
            smp.f[i] = val[2 + i];
            smp.w[i] = val[5 + i];
        }
        rows.push_back(smp);
    }
    fclose(fp);
    return true;
}

int main(int argc, char** argv) {
    const char* rec_path = nullptr;
    const char* calib_path = nullptr;
    const char* trace_path = nullptr;
    long trace_every = 0;
    long repeat = 1;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--calib") && i + 1 < argc) {
            calib_path = argv[++i];
        } else if (!strcmp(argv[i], "--trace") && i + 2 < argc) {
            trace_every = atol(argv[++i]);
            trace_path = argv[++i];
        } else if (!strcmp(argv[i], "--repeat") && i + 1 < argc) {
            repeat = atol(argv[++i]);
        } else if (argv[i][0] != '-' && !rec_path) {
            rec_path = argv[i];
        } else {
            usage();
            return 2;
        }
    }
    if (!rec_path || repeat < 1 || (trace_path && trace_every < 1)) {
        usage();
        return 2;
    }

    bool have_calib = false;
    nav_t bias[3], scale[3];
    if (calib_path) {
        std::string text;
        double b[3], s[3];
        if (!readFile(calib_path, text) || !readArray3(text, "bias_mps2", b) ||
            !readArray3(text, "scale", s)) {
            fprintf(stderr, "cannot read calibration %s\n", calib_path);
            return 1;
        }
        for (int i = 0; i < 3; i++) {
            bias[i] = (nav_t)b[i];
            scale[i] = (nav_t)s[i];
        }
        have_calib = true;
    }

    std::vector<Sample> rows;
    if (!readRecording(rec_path, rows)) {
        fprintf(stderr, "cannot read recording %s\n", rec_path);
        return 1;
    }

    FILE* trace = nullptr;
    if (trace_path) {
        trace = fopen(trace_path, "w");
        if (!trace) {
            fprintf(stderr, "cannot write %s\n", trace_path);
            return 1;
        }
        fprintf(trace, "t_s,x,y,z,height\n");
    }

    // The filter is driven the way dashboard/telemetry.py drives it in
    // IMU-only mode: every sample goes to update(), and the man-down timer is
    // armed right after the first update that leaves alignment.
    static SaathiNav nav;
    const auto start = std::chrono::steady_clock::now();
    for (long rep = 0; rep < repeat; rep++) {
        nav.reset();
        if (have_calib)
            nav.setCalibration(bias, scale);
        bool armed = false;
        for (size_t i = 0; i < rows.size(); i++) {
            const Sample& r = rows[i];
            const nav_t f[3] = {(nav_t)r.f[0], (nav_t)r.f[1], (nav_t)r.f[2]};
            const nav_t w[3] = {(nav_t)r.w[0], (nav_t)r.w[1], (nav_t)r.w[2]};
            nav.update(r.t, f, w);
            if (!armed && nav.status().state == NAV_STATE_NAV) {
                nav.arm(r.t);
                armed = true;
            }
            if (trace && rep == 0 && i % (size_t)trace_every == 0) {
                const nav_t* p = nav.position();
                fprintf(trace, "%.6f,%.9g,%.9g,%.9g,%.9g\n", r.t, (double)p[0], (double)p[1],
                        (double)p[2], (double)nav.status().height);
            }
        }
    }
    const double elapsed =
        std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    if (trace)
        fclose(trace);

    const NavStatus& s = nav.status();
    const double total = (double)rows.size() * (double)repeat;
    printf("{\"build\": \"%s\", \"samples\": %zu, \"state\": \"%s\", "
           "\"x\": %.17g, \"y\": %.17g, \"z\": %.17g, \"height\": %.17g, "
           "\"floor\": %ld, \"steps\": %lu, \"distance\": %.17g, \"from_start\": %.17g, "
           "\"still_s\": %.17g, \"alarm\": \"%s\", \"stair_up\": %lu, \"stair_down\": %lu, "
           "\"in_stance\": %s, \"trail_total\": %lu, \"updates_per_s\": %.0f}\n",
           sizeof(nav_t) == 8 ? "double" : "float", rows.size(), SaathiNav::stateName(s.state),
           (double)s.x, (double)s.y, (double)nav.position()[2], (double)s.height,
           (long)s.floor, (unsigned long)s.steps, (double)s.distance, (double)s.from_start,
           (double)s.still_s, SaathiNav::alarmName(s.alarm), (unsigned long)s.stair_up,
           (unsigned long)s.stair_down, s.in_stance ? "true" : "false",
           (unsigned long)nav.trailTotal(), elapsed > 0.0 ? total / elapsed : 0.0);
    return 0;
}

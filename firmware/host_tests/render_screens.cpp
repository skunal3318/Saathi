// Draws every OLED screen of the wearable on a laptop.
//
// Uses the drawing code of the firmware (src/screens.h) and the real Adafruit
// GFX text and line routines, so what comes out is pixel for pixel what the
// 128 x 64 display will show. Each screen is written as a PBM image into the
// folder given on the command line; tools/screens_sheet.py joins them into one
// picture. The program also checks that no line of text runs off the screen.
#include <cstdio>
#include <string>

#include "screens.h"

using saathi::Mode;

// Canvas that also notes text drawn past the right edge.
class Canvas : public GFXcanvas1 {
public:
  Canvas() : GFXcanvas1(128, 64) {}
  size_t write(uint8_t c) override {
    if (!wrap && c != '\n' && c != '\r' && getCursorX() + 6 * textsize_x - textsize_x > width())
      clipped = true;
    return GFXcanvas1::write(c);
  }
  bool clipped = false;
};

static int failures = 0;

static void save(const std::string &folder, const char *name, uint32_t ms, const ScreenData &data) {
  Canvas canvas;
  drawScreen(canvas, ms, data);
  if (canvas.clipped) {
    printf("FAILED %s: text runs past the right edge\n", name);
    failures++;
  }
  const std::string path = folder + "/" + name + ".pbm";
  FILE *out = fopen(path.c_str(), "w");
  if (!out) {
    printf("cannot write %s\n", path.c_str());
    failures++;
    return;
  }
  fprintf(out, "P1\n128 64\n");
  for (int y = 0; y < 64; y++) {
    for (int x = 0; x < 128; x++)
      fputc(canvas.getPixel(x, y) ? '1' : '0', out);
    fputc('\n', out);
  }
  fclose(out);
}

int main(int argc, char **argv) {
  const std::string folder = argc > 1 ? argv[1] : ".";
  ScreenData d;
  d.pressurePa = 98954;
  d.temp10 = 241;
  d.sent = 48213;
  d.hasNav = true;

  save(folder, "01_hold_still", 0, d);

  NavView &v = d.nav.view;
  v.aligned = true;
  v.fromStart = 12.4f;
  v.path = 15.2f;
  v.steps = 21;
  v.breadcrumbs = 16;
  save(folder, "02_barometer_settling", 0, d);
  v.baroReady = true;
  v.baroHeight = 0.1f;
  save(folder, "02_walking_in", 0, d);
  d.returnRefused = true;
  d.nav.answer = ReturnAnswer::Moving;
  save(folder, "02_return_refused_moving", 0, d);
  d.nav.answer = ReturnAnswer::NoRoute;
  save(folder, "02_return_refused_no_route", 0, d);
  d.nav.answer = ReturnAnswer::Unreliable;
  save(folder, "02_return_refused_other", 0, d);
  d.returnRefused = false;
  v.stairsPending = true;
  save(folder, "03_on_the_stairs", 0, d);
  v.stairsPending = false;
  save(folder, "03_walking_in_other_hint", 4000, d);

  v.fromStart = 187.6f;
  v.path = 1234.5f;
  v.steps = 1648;
  v.floor = -2;
  v.baroHeight = -5.4f;
  v.breadcrumbs = 599;
  v.cue = Cue::LevelChange;
  save(folder, "04_far_and_two_floors_down", 0, d);
  v.cue = Cue::UncertainStride;
  save(folder, "05_guidance_stopped", 0, d);
  v.gap = true;
  save(folder, "06_data_gap", 0, d);

  v = NavView();
  v.baroReady = true;
  v.aligned = v.returning = true;
  v.fromStart = 12.4f;
  v.hasRange = true;
  v.range = 0.9f;
  v.cue = Cue::Straight;
  d.nav.arrow = true;
  const struct { const char *name; float deg; } turns[] = {
      {"07_return_ahead", -8}, {"08_return_left", 62}, {"09_return_right", -35},
      {"10_return_sharp_right", -128}, {"11_return_turn_round", 178}};
  for (const auto &turn : turns) {
    d.nav.arrowDeg = turn.deg;
    save(folder, turn.name, 0, d);
  }
  v.fromStart = 104.9f;
  v.range = 1.9f;
  v.floor = -1;
  d.nav.arrowDeg = -150;
  save(folder, "12_return_long_numbers", 0, d);

  d.nav.arrow = false;
  v.fromStart = 12.4f;
  v.floor = 0;
  v.cue = Cue::WaitForStance;
  save(folder, "13_return_foot_in_air", 0, d);
  v.cue = Cue::OffRoute;
  v.range = 2.6f;
  save(folder, "14_off_route", 0, d);
  v.cue = Cue::NearStart;
  v.fromStart = 0.4f;
  save(folder, "15_near_start", 0, d);
  v.cue = Cue::LeftEntryArea;
  save(folder, "16_left_entry_area", 0, d);

  v = NavView();
  v.baroReady = true;
  v.aligned = true;
  v.fromStart = 12.4f;
  d.stillS = 23;
  d.mode = Mode::PreAlarm;
  save(folder, "17_pre_alarm", 0, d);
  d.stillS = 41;
  d.mode = Mode::Alarm;
  save(folder, "18_alarm", 0, d);
  d.mode = Mode::MaydayPrompt;
  save(folder, "19_mayday_prompt", 0, d);
  d.mode = Mode::Mayday;
  save(folder, "20_mayday", 0, d);
  d.mode = Mode::Fault;
  d.faultText = "IMU settings lost";
  save(folder, "21_fault", 0, d);
  d.faultText = "IMU not found";
  save(folder, "22_fault_short", 0, d);

  d = ScreenData();
  d.pressurePa = 98954;
  d.temp10 = 241;
  d.stillS = 3;
  save(folder, "23_stream_only_build", 0, d);

  if (failures)
    return printf("%d screens need attention\n", failures), 1;
  printf("29 screens drawn, all text inside the display\n");
  return 0;
}

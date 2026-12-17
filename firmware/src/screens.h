// What the OLED shows. Drawing only: these functions put a picture into an
// Adafruit GFX canvas and know nothing about the display hardware, so the
// same code is drawn on a laptop by firmware/host_tests/render_screens.cpp to
// check every layout without a board.
#pragma once
#include <Adafruit_GFX.h>
#include <math.h>
#include <string.h>

#include "mandown.h"
#include "nav_core.h"

struct ScreenData {
  saathi::Mode mode = saathi::Mode::Ok;
  const char *faultText = "";
  uint32_t stillS = 0;
  int pressurePa = 0, temp10 = 0;
  uint32_t sent = 0;
  unsigned txErrors = 0;
  bool hasNav = false; // false in the build without on-board navigation
  bool returnRefused = false; // a return request was turned down a moment ago
  NavSnapshot nav;
};

// Arrow for the turn towards the next breadcrumb. Straight up means carry on
// ahead; a positive angle turns the arrow to the left.
inline void drawArrow(Adafruit_GFX &d, int cx, int cy, float degrees) {
  const float a = degrees * 0.017453292f;
  const float ux = -sinf(a), uy = -cosf(a); // along the arrow, screen y points down
  const float vx = -uy, vy = ux;            // across it
  const float tipX = cx + 21 * ux, tipY = cy + 21 * uy;
  const float neckX = cx + 5 * ux, neckY = cy + 5 * uy;
  const float tailX = cx - 21 * ux, tailY = cy - 21 * uy;
  d.fillTriangle(lroundf(tipX), lroundf(tipY), lroundf(neckX + 12 * vx), lroundf(neckY + 12 * vy),
                 lroundf(neckX - 12 * vx), lroundf(neckY - 12 * vy), 1);
  d.fillTriangle(lroundf(neckX + 4 * vx), lroundf(neckY + 4 * vy), lroundf(neckX - 4 * vx),
                 lroundf(neckY - 4 * vy), lroundf(tailX + 4 * vx), lroundf(tailY + 4 * vy),
                 1);
  d.fillTriangle(lroundf(neckX - 4 * vx), lroundf(neckY - 4 * vy), lroundf(tailX + 4 * vx),
                 lroundf(tailY + 4 * vy), lroundf(tailX - 4 * vx), lroundf(tailY - 4 * vy),
                 1);
}

// Screen while the alarm is quiet: where the wearer is and, on the way back,
// which way to go.
inline void drawNavigation(Adafruit_GFX &d, uint32_t ms, const ScreenData &data) {
  const NavSnapshot &nav = data.nav;
  const NavView &v = nav.view;
  d.setTextSize(2);
  d.setCursor(0, 0);
  if (!v.aligned) {
    d.print("HOLD STILL");
    d.setTextSize(1);
    d.setCursor(0, 24);
    d.println("lining up foot sensor");
    d.println("keep the boot flat");
    return;
  }
  if (v.returning && nav.arrow) {
    drawArrow(d, 24, 28, nav.arrowDeg);
    const float turn = fabsf(nav.arrowDeg);
    d.setCursor(54, 0);
    d.print(turn >= 150 ? "TURN" : turn <= 20 ? "AHEAD" : nav.arrowDeg > 0 ? "LEFT" : "RIGHT");
    d.setTextSize(1);
    d.setCursor(54, 20);
    d.printf("%.0f deg", turn);
    d.setCursor(54, 30);
    if (v.hasRange)
      d.printf("next %.1f m", v.range);
    d.setCursor(54, 40);
    d.printf("exit %.1f m", v.fromStart);
    d.setCursor(0, 56);
    d.printf("RETURN   floor %+ld", long(v.floor));
    return;
  }
  if (v.returning) {
    // No usable heading: finished, off the route, or guidance stopped.
    const char *text = v.cue == Cue::WaitForStance ? "RETURN" : cueName(v.cue);
    if (strlen(text) > 10)
      d.setTextSize(1);
    d.print(text);
    d.setTextSize(1);
    d.setCursor(0, 24);
    d.printf("exit %.1f m  floor %+ld\n", v.fromStart, long(v.floor));
    if (v.cue == Cue::NearStart)
      d.println("entrance reached");
    else if (v.cue == Cue::OffRoute && v.hasRange)
      d.printf("route is %.1f m away\n", v.range);
    else if (v.cue == Cue::WaitForStance)
      d.println("put the foot down");
    else
      d.println("guidance stopped");
    return;
  }
  d.printf("%.1fm", v.fromStart);
  d.setCursor(92, 0);
  d.printf("F%+ld", long(v.floor));
  d.setTextSize(1);
  d.setCursor(0, 22);
  d.printf(v.path < 100 ? "path %.1f m %lu steps\n" : "path %.0fm %lu steps\n", v.path,
           (unsigned long)v.steps);
  if (v.gap)
    d.println("position unreliable");
  else if (v.cue == Cue::LevelChange)
    d.println("no return: new floor");
  else if (v.cue == Cue::RouteFull)
    d.println("no return: route full");
  else if (v.cue != Cue::Outbound)
    d.println("no return: bad stride");
  else
    d.printf("%u breadcrumbs\n", unsigned(v.breadcrumbs));
  if (!v.baroReady)
    d.println("barometer settling");
  else if (v.stairsPending)
    d.println("pause on the landing");
  else
    d.printf("height %+.1f m  %.0f C\n", v.baroHeight, data.temp10 * 0.1);
  d.setCursor(0, 56);
  if (data.returnRefused)
    d.print(nav.answer == ReturnAnswer::Moving    ? "stand still and retry"
            : nav.answer == ReturnAnswer::NoRoute ? "no route recorded yet"
                                                  : "return not available");
  else
    d.print(ms / 4000 % 2 ? "button 2 s for exit" : "hold 3 s for mayday");
}

// The whole screen for the current state. The canvas is cleared first.
inline void drawScreen(Adafruit_GFX &d, uint32_t ms, const ScreenData &data) {
  using saathi::Mode;
  d.fillScreen(0);
  d.setTextColor(1);
  d.setTextWrap(false);
  if (data.hasNav && data.mode == Mode::Ok)
    return drawNavigation(d, ms, data);
  d.setTextSize(2);
  d.setCursor(0, 0);
  d.print(data.mode == Mode::Fault ? "FAULT" : saathi::name(data.mode));
  d.setTextSize(1);
  d.setCursor(0, 22);
  if (data.mode == Mode::Fault) {
    d.setTextWrap(true); // the reason can be longer than one line
    d.println(data.faultText);
    d.setTextWrap(false);
    d.println("check cable");
  } else {
    d.printf("still %lu s\n", (unsigned long)data.stillS);
    if (data.hasNav && data.nav.view.aligned)
      d.printf("exit %.1f m  floor %+ld\n", data.nav.view.fromStart, long(data.nav.view.floor));
    d.printf("%d Pa  %.1f C\n", data.pressurePa, data.temp10 * 0.1);
    d.printf("sent %lu  err %u\n", (unsigned long)data.sent, data.txErrors);
  }
  d.setCursor(0, 56);
  switch (data.mode) {
  case Mode::PreAlarm:
    d.print("swipe to cancel");
    break;
  case Mode::MaydayPrompt:
    d.print("swipe to confirm");
    break;
  case Mode::Alarm:
  case Mode::Mayday:
    d.print("hold 3 s to reset");
    break;
  case Mode::Ok:
    d.print("hold 3 s for mayday");
    break;
  default:
    break;
  }
}

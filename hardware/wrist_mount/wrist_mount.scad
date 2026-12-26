// SAATHI wrist unit mount.
//
// One printed plate for the forearm that carries, in a row from the elbow
// towards the hand:
//
//   - the MYOSA motherboard (75 x 45 mm), USB-C end towards the elbow,
//   - the OLED board,
//   - the APDS9960 board, nearest the hand so the other hand can reach it.
//
// Every board is screwed to four posts with M3 screws. The posts lift the
// boards 11.5 mm, clear of the header pins under the sensor boards, and the
// JST cables run in that space under the boards.
//
// The screw holes are slots, not round holes. The motherboard's hole spacing
// was measured with a ruler (40 mm across, about 70 mm along), so its slots
// run 2 mm either way along the board. The sensor boards' slots run 0.5 mm
// either way towards the middle of the board. A screw cuts its thread in the
// two long sides of the slot.
//
// The plate has two pairs of slots for a strap up to 22 mm wide and two holes
// at each end for a cord or a cable tie.
//
// Print flat, as modelled, without supports. PLA, 0.2 mm layers, 4 walls,
// 5 top and 5 bottom layers, 25 % gyroid infill. The plate is 182 mm long:
// on a 180 mm bed turn it 45 degrees.
//
//   openscad -o wrist_mount.stl wrist_mount.scad
//   openscad -o fit_test.stl -D 'part="fit_test"' wrist_mount.scad
//
// fit_test is a thin frame with the four motherboard posts at reduced
// height. Print it first and try the motherboard on it.

part = "mount"; // "mount" or "fit_test"

// Boards
mb_l = 75;  mb_w = 45;       // motherboard
mb_pitch_l = 70;             // between hole centres along the board, about
mb_pitch_w = 40;             // between hole centres across the board
mb_play = 2;                 // slot runs this far either way along the board
sensor = 45;                 // OLED and APDS9960 boards are 45 mm square
sensor_pitch = 38.1;         // 1.5 inch between their holes
sensor_play = 0.5;

// Posts
post_h = 11.5;
post_d = 8;
post_foot = 2.5;             // each post widens towards the plate
pilot_d = 2.9;               // an M3 screw cuts its own thread in this
lead_d = 3.8;                // widened mouth so the screw starts straight

// Plate
plate_t = 3;
plate_w = 58;
end_mb = 6;                  // plate beyond the motherboard, under its post feet
end_prox = 3.5;              // plate beyond the APDS9960 board
gap_mb = 6;                  // room for the JST cable leaving the motherboard
gap_sensor = 1.5;
strap_w = 22;
strap_t = 4;

x_mb = end_mb + mb_l / 2;
x_oled = end_mb + mb_l + gap_mb + sensor / 2;
x_prox = x_oled + sensor + gap_sensor;
plate_l = x_prox + sensor / 2 + end_prox;
mid = plate_w / 2;

$fn = 48;

module rounded(w, l, t, r = 6) {
  linear_extrude(t) offset(r) offset(-r) square([w, l]);
}

// One post with a slotted pilot hole. The slot runs `play` either way along
// the direction `angle` (degrees from the long axis of the plate).
module post(play, angle, h = post_h) {
  depth = min(h, 9);
  difference() {
    hull() for (s = [-1, 1]) rotate(angle) translate([s * play, 0, 0]) {
      cylinder(d = post_d, h = h);
      cylinder(d1 = post_d + 2 * post_foot, d2 = post_d, h = post_foot);
    }
    hull() for (s = [-1, 1]) rotate(angle) translate([s * play, 0, h - depth])
      cylinder(d = pilot_d, h = depth + 0.1);
    hull() for (s = [-1, 1]) rotate(angle) translate([s * play, 0, h - 0.8])
      cylinder(d1 = pilot_d, d2 = lead_d, h = 0.81);
  }
}

module motherboard_posts(h = post_h) {
  for (x = [-1, 1], y = [-1, 1])
    translate([x * mb_pitch_l / 2, y * mb_pitch_w / 2, 0]) post(mb_play, 0, h);
}

module sensor_posts() {
  for (x = [-1, 1], y = [-1, 1])
    translate([x * sensor_pitch / 2, y * sensor_pitch / 2, 0])
      post(sensor_play, atan2(y, x));
}

module window(w, l) {
  translate([-w / 2, -l / 2, -1]) rounded(w, l, plate_t + 2, 3);
}

module mount() {
  difference() {
    rounded(plate_l, plate_w, plate_t);
    // openings under the boards: less plastic, and the arm can breathe
    translate([x_mb, mid, 0]) window(46, 22);
    for (x = [x_oled, x_prox]) translate([x, mid, 0]) window(20, 20);
    // strap slots along both long edges, under the motherboard and under
    // the APDS9960 board
    for (x = [x_mb, x_prox], y = [2.5, plate_w - 2.5 - strap_t])
      translate([x - strap_w / 2, y, -1]) cube([strap_w, strap_t, plate_t + 2]);
    // two holes at each end for a cord or a cable tie
    for (x = [4, plate_l - 4], y = [mid - 8, mid + 8])
      translate([x, y, -1]) cylinder(d = 3.5, h = plate_t + 2);
  }
  translate([x_mb, mid, plate_t]) motherboard_posts();
  for (x = [x_oled, x_prox]) translate([x, mid, plate_t]) sensor_posts();
}

// The motherboard posts on a thin frame, 5 mm tall, to check the hole
// spacing before the long print.
module fit_test() {
  l = mb_pitch_l + 2 * mb_play + post_d + 2 * post_foot + 2;
  w = mb_pitch_w + post_d + 2 * post_foot + 2;
  difference() {
    translate([-l / 2, -w / 2, 0]) rounded(l, w, 1.6, 4);
    translate([0, 0, 0]) window(l - 30, w - 26);
  }
  translate([0, 0, 1.6]) motherboard_posts(5);
}

if (part == "fit_test") fit_test(); else mount();

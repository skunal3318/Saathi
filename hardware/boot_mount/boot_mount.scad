// SAATHI boot unit sensor mount.
//
// A printed plate that holds the two MYOSA sensor boards of the boot unit on
// top of the shoe, ahead of the laces:
//
//   - the MPU6050 board, screwed to four posts so that it cannot move
//     relative to the shoe (the navigation depends on this),
//   - the BMP180 board on four posts next to it.
//
// The ESP32 is not on the plate. It has no mounting holes and does not need
// to be rigid, so it is tied down behind the plate and joined to the MPU6050
// board by its four jumper wires. The wires are tied to the rear tab so that
// a pull on them cannot unplug them.
//
// The plate is held on the shoe by a strap through the two side ears and by
// a tie from the rear tab to the first lace crossing.
//
// Print flat, as modelled, without supports. PLA, 0.2 mm layers, 4 walls,
// 5 top and 5 bottom layers, 25 % gyroid infill. With these settings the
// posts and the strap ears print solid.
//
//   openscad -o sensor_mount.stl boot_mount.scad
//   openscad -o fit_test.stl -D 'part="fit_test"' boot_mount.scad
//
// fit_test is one sensor bay on a small plate. It was printed first and the
// board, the hole spacing and the pin clearance were checked on it.

part = "mount"; // "mount" or "fit_test"

// MYOSA sensor boards (MPU6050 and BMP180 are the same size)
board_room = 46;     // the boards are 45 mm square
hole_pitch = 38.1;   // 1.5 inch between mounting holes
post_h = 11.5;       // lifts the board clear of its 10 mm header pins
post_d = 8;
post_foot = 2.5;     // each post widens towards the plate so it cannot snap off
pilot_d = 2.7;       // an M3 screw cuts its own thread in this

// Plate
plate_t = 3;
margin = 2.5;
gap = 1;             // between the two sensor bays
strap_w = 22;        // slot for a 20 mm strap
strap_t = 4;
ear = 11;            // how far the strap ears stick out
tab = 14;            // rear tab: lace tie and wire tie

bay = board_room;
plate_w = 2 * margin + 2 * bay + gap;
plate_l = bay + 3;

$fn = 48;

module rounded(w, l, t, r = 5) {
  linear_extrude(t) offset(r) offset(-r) square([w, l]);
}

// Four posts for one sensor board, centred on the origin.
module sensor_posts() {
  for (x = [-1, 1], y = [-1, 1])
    translate([x * hole_pitch / 2, y * hole_pitch / 2, 0])
      difference() {
        union() {
          cylinder(d = post_d, h = post_h);
          cylinder(d1 = post_d + 2 * post_foot, d2 = post_d, h = post_foot);
        }
        translate([0, 0, post_h - 9]) cylinder(d = pilot_d, h = 9.1);
      }
}

// Opening in the plate under a sensor board. Saves material and leaves room
// for the JST plugs under the board.
module bay_window() {
  w = hole_pitch - post_d - 2 * post_foot - 3;
  translate([-w / 2, -w / 2, -1]) rounded(w, w, plate_t + 2, 3);
}

module mount() {
  bay_y = plate_l / 2;
  bay_x = [margin + bay / 2, plate_w - margin - bay / 2];

  difference() {
    union() {
      rounded(plate_w, plate_l, plate_t);
      // strap ears
      for (x = [-ear, plate_w - 3])
        translate([x, bay_y - strap_w / 2 - 6, 0])
          rounded(ear + 3, strap_w + 12, plate_t, 3);
      // rear tab, lies over the first lace crossing
      translate([plate_w / 2 - 30, -tab, 0]) rounded(60, tab + 5, plate_t, 3);
    }
    for (x = bay_x) translate([x, bay_y, 0]) bay_window();
    // strap slots in the ears
    for (x = [-ear + 4.5, plate_w + ear - 4.5 - strap_t])
      translate([x, bay_y - strap_w / 2, -1]) cube([strap_t, strap_w, plate_t + 2]);
    // lace tie slots in the rear tab
    for (x = [plate_w / 2 - 25, plate_w / 2 + 11])
      translate([x, -tab + 4, -1]) cube([14, 3.5, plate_t + 2]);
    // two small holes for a cable tie around the jumper wires
    for (x = [plate_w / 2 - 5.5, plate_w / 2 + 2.5])
      translate([x, -tab + 3.5, -1]) cube([3, 5, plate_t + 2]);
  }
  for (x = bay_x) translate([x, bay_y, plate_t]) sensor_posts();
}

// One sensor bay on its own, to check the fit.
module fit_test() {
  s = hole_pitch + post_d + 2 * post_foot + 2;
  difference() {
    translate([-s / 2, -s / 2, 0]) rounded(s, s, 1.6, 4);
    bay_window();
  }
  translate([0, 0, 1.6]) sensor_posts();
}

if (part == "fit_test") fit_test(); else mount();

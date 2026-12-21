// Concept sketch of the wrist unit plate. Sizes of the motherboard are
// placeholders until it is measured.
$fn = 40;
pitch = 38.1; post_h = 11.5; t = 3;
mb = [70, 52];            // motherboard, placeholder
bay = 46; gap = 3; m = 3;
L = m + mb[0] + gap + bay + gap + bay + m;
W = 56;

module rounded(w, l, h, r = 5) { linear_extrude(h) offset(r) offset(-r) square([w, l]); }
module post() { cylinder(d = 8, h = post_h); cylinder(d1 = 13, d2 = 8, h = 2.5); }
module posts(px, py) { for (x = [-1, 1], y = [-1, 1]) translate([x * px / 2, y * py / 2, 0]) post(); }

module red_board() {
  color("crimson") translate([-22.5, -22.5, 0]) cube([45, 45, 1.6]);
  color("black") for (y = [-19, 19]) translate([-5, y - 1.3, 1.6]) cube([10.2, 2.6, 8.5]);
}

x_mb = m + mb[0] / 2; x_oled = m + mb[0] + gap + bay / 2; x_prox = x_oled + bay + gap;

// plate with strap ears on both long sides at each end
color("white") difference() {
  union() {
    rounded(L, W, t);
    for (x = [6, L - 34], y = [-9, W - 3]) translate([x, y, 0]) rounded(28, 12, t, 3);
  }
  for (x = [9, L - 31], y = [-6, W + 2]) translate([x, y, -1]) cube([22, 4, t + 2]);
  for (x = [x_oled, x_prox]) translate([x - 12, W / 2 - 12, -1]) rounded(24, 24, t + 2, 3);
  translate([x_mb - 22, W / 2 - 14, -1]) rounded(44, 28, t + 2, 3);
}
color("white") {
  translate([x_mb, W / 2, t]) posts(mb[0] - 8, mb[1] - 8);
  translate([x_oled, W / 2, t]) posts(pitch, pitch);
  translate([x_prox, W / 2, t]) posts(pitch, pitch);
}

// boards
z = t + post_h;
translate([x_mb, W / 2, z]) {
  color("crimson") translate([-mb[0] / 2, -mb[1] / 2, 0]) cube([mb[0], mb[1], 1.6]);
  color("silver") translate([4, -9, 1.6]) cube([18, 16, 3.2]);            // ESP32 module
  color("dimgray") translate([-mb[0] / 2 - 1, -4.5, 1.6]) cube([8, 9, 3]); // USB-C
  color("black") translate([-20, mb[1] / 2 - 9, 1.6]) cylinder(d = 12, h = 9); // buzzer
}
translate([x_oled, W / 2, z]) {
  red_board();
  color("midnightblue") translate([-13.5, -13.5, 1.6]) cube([27, 27, 2.5]);
  color("deepskyblue") translate([-11, -5, 4.1]) cube([22, 11, 0.2]);    // lit part of the OLED
}
translate([x_prox, W / 2, z]) {
  red_board();
  color("midnightblue") translate([-7, -5, 1.6]) cube([14, 10, 1.5]);
  color("gold") translate([-1.5, -1.5, 3.1]) cube([3, 3, 0.6]);          // proximity sensor
}
// straps
color("dimgray", 0.9) for (x = [9, L - 31]) translate([x, -40, -0.5]) cube([22, W + 80, 1.2]);
// forearm, for scale
color("burlywood", 0.5) translate([-40, W / 2, -34]) rotate([0, 90, 0]) scale([1, 1.25, 1]) cylinder(d = 62, h = L + 80);

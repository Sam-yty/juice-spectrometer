// Exploded view of the whole device (enclosure V8.7) with all 8 screws (preview only, nothing here is printed).
// Render: openscad -o render_exploded_full.png --imgsize=1500,1900 --viewall --autocenter --colorscheme=Tomorrow assembly_exploded.scad
// Parts move up from their assembled place (screws along their driving direction). The AS7343 is drawn above the
// cuvette only so that it is not hidden; it drops into its slot from above. Screws: No.2 x 6.5 mm self-tapping
// (drawn gold so they stand out). Every part is labelled with its name.
include <spectrophotometer_v1.scad>
part = "check";     // the included file then renders nothing by itself

// vertical offsets (mm) of each part from its assembled position
dz_battery = 70;  dz_bb = 82;  dz_nano = 92;
dz_bracket = 132; dz_lcd = 142; dz_lid = 165;
dz_led = 45; dz_sensor = 100; dz_cuvette = 80; dz_cap = 190;
lift_screw = 14;    // screws hover this far from their seat
screw_col = [0.85, 0.62, 0.15];

module screw_down(p) { color(screw_col) translate(p) {            // head on top, tip pointing down
    cylinder(h=1.5, d=4.2); translate([0, 0, -6.5]) cylinder(h=6.5, d=2.2); } }
module screw_up(p) { mirror([0, 0, 1]) screw_down([p[0], p[1], -p[2]]); }
module screw_plus_y(p) { color(screw_col) translate(p) rotate([-90, 0, 0]) {  // head at p, tip towards +y
    translate([0, 0, -1.5]) cylinder(h=1.5, d=4.2); cylinder(h=6.5, d=2.2); } }
module guide(a, b) { color([0.55, 0.55, 0.55]) hull() { translate(a) sphere(d=0.35, $fn=6); translate(b) sphere(d=0.35, $fn=6); } }

// ---------------------------------------------------------------- base and electronics
color([0.20, 0.25, 0.30]) base();
translate([0, 0, dz_battery]) {
    color("dimgray") translate([battery_x, battery_y, floor_t]) cube([battery_w, battery_d, battery_h]);
    color("orange") translate([battery_switch_x-3, battery_switch_y-5, floor_t-0.2]) cube([6, 10, 0.3]);
}
translate([0, 0, dz_bb]) color("white") breadboard_envelope();     // self-adhesive back, stuck on the battery holder
translate([0, 0, dz_nano]) nano_preview();

// LCD clamped to the underside of the lid by the bracket; 2 screws driven up through the bracket into the lid posts
translate([0, 0, case_h+dz_bracket]) color("orange") lcd_bracket();
for (x = [-lcd_anchor_x, lcd_anchor_x]) {
    screw_up([lcd_cx+x, lcd_cy, case_h+lcd_bracket_z+dz_bracket-lift_screw]);
    guide([lcd_cx+x, lcd_cy, case_h+lcd_bracket_z+dz_bracket-lift_screw+6.5], [lcd_cx+x, lcd_cy, case_h+dz_lid]);
}
translate([0, 0, dz_lcd]) color("navy")
    translate([lcd_cx-lcd_board_w/2, lcd_cy-lcd_board_h/2, case_h+lcd_pcb_back_z]) cube([lcd_board_w, lcd_board_h, 1.6]);
translate([0, 0, case_h+dz_lid]) color([0.78, 0.82, 0.85]) lid();

// ---------------------------------------------------------------- optics (raised by optics_lift on the pedestal)
translate([0, 0, dz_led]) final_transform() final_optics("led_part");
for (z = led_screw_z)                                     // 2 LED screws, driven along +y through the front-wall holes
    screw_plus_y([led_screw_x, 20.9-lift_screw, z+optics_lift+dz_led]);
translate([0, 0, dz_sensor]) final_transform() final_optics("sensor_part");
translate([0, 0, dz_cuvette]) final_transform() final_optics("cuvette_part");
translate([0, 0, dz_cap]) color([0.15, 0.18, 0.20]) final_transform() final_optics("cap");

// 4 lid screws into the corner posts
for (p = screw_xy) {
    screw_down([p[0], p[1], case_h+lid_t+dz_lid+lift_screw]);
    guide([p[0], p[1], case_h+lid_t], [p[0], p[1], case_h+lid_t+dz_lid+lift_screw-6.5]);
}

// ---------------------------------------------------------------- name call-outs
show_labels = true;
module tag(p, s, right=true) { translate(p) rotate([55, 0, 25]) color("black")
    linear_extrude(0.3) text(s, size=5, halign=right ? "left" : "right", valign="center"); }
module callout(anchor, at, s, right=true) {
    color([0.3, 0.3, 0.3]) hull() { translate(anchor) sphere(d=0.5, $fn=6); translate(at) sphere(d=0.5, $fn=6); }
    tag(at + [right ? 2 : -2, 0, 0], s, right);
}
XR = case_w + 32; XL = -22;
oz = optical_z + optics_lift;                              // beam axis height in the assembled device
if (show_labels) {
    callout([case_w, 60, 30], [XR, 60, 30], "Base");                                                   // base
    callout([battery_x+battery_w, 50, floor_t+battery_h/2+dz_battery], [XR, 50, floor_t+battery_h/2+dz_battery], "Battery holder");
    callout([bb_x+bb_w, bb_y+bb_l/2, bb_mount_z+bb_h/2+dz_bb], [XR, bb_y+bb_l/2, bb_mount_z+bb_h/2+dz_bb+6], "Breadboard");
    callout([nano_cx+nano_w/2, nano_front_y+nano_l/2, nano_bottom_z+dz_nano], [XR, nano_front_y+nano_l/2, nano_bottom_z+dz_nano+14], "Arduino Nano 33 BLE Sense");
    callout([lcd_cx+lcd_anchor_x+3, lcd_cy, case_h+lcd_bracket_z+dz_bracket], [XR, lcd_cy, case_h+lcd_bracket_z+dz_bracket], "LCD bracket");
    callout([lcd_cx+lcd_board_w/2, lcd_cy, case_h+lcd_pcb_back_z+dz_lcd], [XR, lcd_cy, case_h+lcd_pcb_back_z+dz_lcd+6], "1.69\" LCD");
    callout([case_w, 60, case_h+dz_lid], [XR, 60, case_h+dz_lid+8], "Lid");                         // lid
    callout([14.8, 22.2, oz+dz_led], [XL, 22.2, oz+dz_led-6], "White LED module", false);                          // LED module
    callout([14.8, 74.2, oz+dz_sensor], [XL, 74.2, oz+dz_sensor+2], "AS7343 sensor", false);                   // AS7343
    callout([14.8, 49.2, floor_t+sample_floor+sample_h/2+optics_lift+dz_cuvette],
            [XL, 49.2, floor_t+sample_floor+sample_h/2+optics_lift+dz_cuvette-24], "Cuvette", false);   // cuvette
    callout([14.8, 49.2, 53+optics_lift+dz_cap], [XL, 49.2, 53+optics_lift+dz_cap+12], "Cap", false);  // cap
    callout([led_screw_x, 20.9-lift_screw, led_screw_z[0]+optics_lift+dz_led], [XL, 20.9-lift_screw, led_screw_z[0]+optics_lift+dz_led-16], "2 LED screws", false);
    callout([lcd_cx+lcd_anchor_x, lcd_cy, case_h+lcd_bracket_z+dz_bracket-lift_screw], [XR, lcd_cy, case_h+lcd_bracket_z+dz_bracket-lift_screw-14], "2 LCD bracket screws");
    callout([screw_xy[3][0], screw_xy[3][1], case_h+lid_t+dz_lid+lift_screw+1.5], [XR, screw_xy[3][1], case_h+lid_t+dz_lid+lift_screw+8], "4 lid screws");
}

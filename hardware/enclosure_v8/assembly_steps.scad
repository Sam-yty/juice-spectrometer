// Assembly step views for the documentation (preview only, nothing here is printed). Enclosure V8.7.
// Render: openscad -D step=N -o step_N.png --imgsize=1600,1200 --viewall --autocenter assembly_steps.scad
// step 1: battery holder in the base; 2: breadboard stuck on the battery holder, Nano; 3: LED, sensor, cuvette;
// 4: wiring, LCD on its bracket (shown lifted); 5: closed device with lid and cap.
include <spectrophotometer_v1.scad>
part = "check";     // the included file then renders nothing by itself
step = 5;
lift4 = 55;         // how far the LCD bracket is drawn above its place in step 4

module battery_holder() {
    color("dimgray") translate([battery_x, battery_y, floor_t]) cube([battery_w, battery_d, battery_h]);
    color("orange") translate([battery_switch_x-3, battery_switch_y-5, floor_t-0.2]) cube([6, 10, 0.3]);
}
module lcd_module(lift=0) {
    color("navy") translate([lcd_cx-lcd_board_w/2, lcd_cy-lcd_board_h/2, case_h+lift+lcd_pcb_back_z])
        cube([lcd_board_w, lcd_board_h, 1.6]);
}

color([0.20, 0.25, 0.30]) base();
battery_holder();
if (step >= 2) {
    color("white") breadboard_envelope();
    nano_preview();
}
if (step >= 3) final_transform() final_optics("components");
if (step == 4) {
    cable_routes(lift4);
    color("orange") translate([0, 0, case_h+lift4]) lcd_bracket();
    lcd_module(lift4);
}
if (step >= 5) {   // wires not drawn: hidden under the lid (the preview routes poke through the walls)
    color("orange") translate([0, 0, case_h]) lcd_bracket();
    lcd_module(0);
    color([0.78, 0.82, 0.85]) translate([0, 0, case_h]) lid();
    color([0.15, 0.18, 0.20]) final_transform() final_optics("cap");
}

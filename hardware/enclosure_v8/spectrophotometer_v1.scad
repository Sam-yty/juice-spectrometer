// Spectrophotometer enclosure V8.5 COMPACT SHELL | Tianyi Yu | 2026-12-07
// V8.5: front wall moved in 2.8 mm to the breadboard pocket; left (optical) wall
// moved in 9.7 mm to the LED PCB / cap; USB opening lowered by half its height;
// screwdriver access holes in the front wall on the two LED screw axes.
// Nano 33 BLE Sense Rev2: official ABX00069 mechanical drawing, page 16.
// Units: mm. Original design, CERN-OHL-P-2.0 (see hardware/LICENSE).
// CONCEPT FIT: measure the real cuvette, connectors and boards before printing.
// F5: preview. F6: render. Set part to export each printable component.

/* [View] */
part = "exploded"; // [exploded,assembled,base,cap,tray,lid_left,lid_right,lcd_bracket,fit_test,layout]
show_wires = true; // Routing illustration only, not individually pinned wires
show_clearances = false; // Reserved wire/connector volumes in F5
show_components = true; // Preview placeholders only; never exported to STL.

/* [Sample - external dimensions, not optical path length] */
sample_x = 12;
sample_y = 12;
sample_h = 45;
sample_clearance = 1.0; // PER SIDE: 12 mm cuvette -> 14 mm clear slot
sample_floor = 2; // Sample bottom above integral holder bottom
holder_height = 45;
holder_wall = 3;

/* [Optics] */
optical_z = 20; // Height above the outside bottom of the enclosure
aperture_d = 8; // Starting value: verify signal, saturation and stray light
sample_cx = 43;
sample_cy = 62; // Local optics coordinates before rotating the whole assembly
optics_cx = 14.8; // Actual cuvette centre; V8.5 left wall 9.7 mm closer
optics_cy = 49.2; // V8.5 front wall 2.8 mm closer
led_carrier_x = 16;
sensor_carrier_x = 68;
sensor_rear_clearance = 25; // PCB BACK to inner rear wall: header, female plug and wire bend combined
carrier_w = 42;
carrier_h = 48;
carrier_t = 2.4;
rail_clearance = 0.3;
rail_end_clearance = 0.3;

/* [DFR0031-W LED - user measured dimensions] */
led_board_y = 30; // Official nominal board envelope, long side horizontal
led_board_z = 22; // Official nominal board envelope
led_pcb_t = 1.0; // User measured bare PCB thickness
led_center_from_y_edge = 19; // 30 minus measured 11 from the short edge AWAY from the white connector
led_center_from_z_edge = 11; // Measured from the 30 mm long edge
led_lens_d = 5; // Measured circular lens diameter
led_base_size = 7.5; // Measured square package width/height in PCB plane
led_total_from_pcb_back = 9; // Measured PCB bare back surface to LED tip
led_front_height = led_total_from_pcb_back-led_pcb_t; // 8 mm
led_tip_clearance = 1.0; // Keep tip outside the hole for straight top insertion
led_face_gap = led_front_height+led_tip_clearance; // 9 mm PCB face to mask
led_base_height_proxy = 3; // Visualization only; exact base height not measured
led_component_keepout = led_front_height; // Measured total forward projection
led_back_keepout = 4.0; // Assumed solder/lead projection behind PCB
led_plug_run = 5; // Assumed cable plug/bend envelope towards -Y
led_guide_h = 21; // Low guides clear both standoff pads and side connector
led_pad_y = [-18,6]; // Adjustable foam-contact pad centres relative to LED
led_pad_z = [-8,8]; // Avoid LED and connector; verify real PCB has solid pads here
led_pad_size = 3;

/* [Drop-in PCB frames - mm] */
frame_wall = 1.6;
frame_slot_extra = 0.6; // Total: LED 1+0.6=1.6, sensor 1.5+0.6=2.1
led_side_gap = 0.4; // Per side, nominal 30 mm board
sensor_side_gap = 0.25; // Per side, official PCB outline
sensor_board_w = 17.78; // Portrait: original Eagle Y dimension
sensor_board_h = 25.4; // Portrait: original Eagle X dimension
sensor_pcb_t = 1.5; // User measured bare PCB
sensor_qt_total_thickness = 5; // User measured PCB back to QT socket top
sensor_qt_protrusion = sensor_qt_total_thickness-sensor_pcb_t; // 3.5 mm
sensor_component_margin = 0.5; // Socket envelope includes extra front clearance
sensor_optical_from_side = 9.179; // Eagle X1 Y=8.509 + footprint aperture=0.67
sensor_optical_from_bottom = 12.7; // Eagle X1 X=12.7, portrait axis
sensor_lip = 0.6; // Edge capture; stays clear of 2.54 mm header row

/* [Case] */
case_w = 122.8; // V8.5: was 132.5; left wall 1.4 mm from LED PCB, 0.55 mm from cap
case_d = 113.2; // V8.5: was 116; front wall 0.3 mm from tray/breadboard pocket
case_h = 62;
optical_case_h = 42;
optics_lift = 0; // Lift complete proven optics to the common lid plane // Lower optical deck keeps cuvette reachable
wall = 2.4;
floor_t = 3;
lid_t = 3;
partition_x = 43.8; // LED PCB outer edge X=33.8; actual gap=10
led_access_d = 6; // Front-wall screwdriver holes on the two LED screw axes (no tape needed in the printed device)
screw_pilot_d = 1.8; // Trial printed pilot for No.2 (2.2 mm) self-tapping screws
screw_clear_d = 2.6; // Clearance for No.2 x 6.5 mm screws
selftap_length = 6.5;

/* [Display - verify actual module stack thickness] */
lcd_cx = 89.8;
lcd_cy = 42.2;
lcd_board_w = 31.5;
lcd_board_h = 39;
lcd_window_w = 28.4;
lcd_window_h = 33.0;
lcd_pocket_clearance = 0.4;
lcd_pocket_depth = 1.8; // 0.3 nominal gap for a thin soft perimeter gasket
// Waveshare 1.69inch LCD Module official 2D drawing: four M2 threads.
lcd_mount_pitch_x = 24.30;
lcd_mount_pitch_y = 31.80;
lcd_m2_clear_d = 2.4; // Optional M2 clearance
lcd_use_m2 = false; // Default: clamp metal post end faces; no M2 screws needed
lcd_front_z = 1.5; // Relative to lid underside
lcd_pcb_back_z = lcd_front_z-3.4;
lcd_post_face_z = lcd_front_z-5.9;
lcd_bracket_t = 2.4;
lcd_bracket_z = lcd_post_face_z-lcd_bracket_t;
lcd_anchor_x = 22;
lcd_anchor_pilot = screw_pilot_d; // No.2 x 6.5 mm, 4.1 mm nominal engagement
lcd_glass_w = 30.07;
lcd_glass_h = 37.43;

/* [Removable breadboard tray over battery] */
tray_bottom_z = 28.5; // Battery top=25; clear gap=3.5
tray_t = 3;
bb_mount_z = tray_bottom_z + tray_t;
tray_x = 47.8;
tray_y = 2.7; // Flush with breadboard pocket front; front wall inner face at 2.4
tray_w = 72;
tray_l = 97.5;
tray_holes = [[50.6,15.2],[117,15.2],[50.6,92.7],[117,92.7]];

/* [Breadboard - reserved envelope, not a confirmed Pi Hut drawing] */
bb_x = 55.8;
bb_y = 5.2;
bb_w = 56;
bb_l = 85;
bb_h = 10;
bb_gap = 1; // PER SIDE: locating pocket 58 x 87, 3 mm high walls
wire_top_z = bb_mount_z + bb_h + 10; // Absolute height reserved for plugged wires + bends
lcd_connector_depth = 8; // Compact routing reference; user confirms physical stack // Assumed below PCB; 2.6 mm above wire envelope

/* [Arduino Nano 33 BLE Sense Rev2 - inserted into breadboard] */
nano_cx = bb_x + bb_w/2;
nano_front_y = bb_y + 7; // Approximate row placement; align USB to opening
nano_w = 17.76; // PCB only, official outline
nano_l = 43.16;
nano_pcb_t = 1.6; // Assumed PCB thickness; verify actual board
nano_bottom_z = bb_mount_z + bb_h + 2.5; // Board on header bodies above breadboard
nano_hole_pitch_x = 15.24;
nano_hole_pitch_y = 40.64;
nano_hole_d = 1.65;
nano_post_d = 3.2;
nano_post_neck_d = 2.2; // Narrow last 3 mm to clear the 15-pin header housings
nano_pilot_d = 1.1; // Legacy reference only: no Nano screws in breadboard variant
nano_usb_protrusion = 1.8; // Approximate, verify cable fit
usb_open_w = 18; // Cable overmould envelope, adjustable
usb_open_h = 14;
usb_open_drop = usb_open_h/2; // V8.5 user fit: real port sits lower than the modelled Nano stack

/* [Access and assumed battery envelope] */
sample_access = 34;
collar_wall = 3;
collar_h = 7;
cap_clearance = 0.4; // Per side
cap_wall = 2.4;
cap_h = 13;
cap_roof = 3;
usb_cx = nano_cx;
usb_z = nano_bottom_z + nano_pcb_t + 1.5; // Approximate USB port centre (model)
usb_open_z = usb_z - usb_open_drop; // Centre of the opening actually cut in the wall
battery_w = 65; // Rotated reference envelope: originally 70 x 65; measure actual holder
battery_d = 70;
battery_h = 22;
battery_x = 51.8;
battery_y = 19.2;
battery_switch_down = true;
battery_switch_x = battery_x+battery_w-12; // Measured 12 mm from long edge, opposite wire corner
battery_switch_y = battery_y+7; // Same short edge as wire exit, measured 7 mm
battery_switch_open_w = 24;
battery_switch_open_d = 30;
battery_clearance = 0.5; // Per side, distinct from assumed battery envelope

/* [Internal LED and sensor cable ports] */
partition_cable_w = 14; // Along Y
partition_cable_h = 12;
partition_cable_r = 2;
partition_cable_y = [17.2,87.2]; // Front LED, rear AS7343
partition_cable_z = 34; // Above tray, away from optical axis

/* [Hidden] */
$fn = 48;
eps = 0.02;
slot_x = sample_x + 2*sample_clearance;
slot_y = sample_y + 2*sample_clearance;
holder_x = slot_x + 2*holder_wall;
holder_y = slot_y + 2*holder_wall;
collar_outer = sample_access + 2*collar_wall;
cap_inner = collar_outer + 2*cap_clearance;
cap_outer = cap_inner + 2*cap_wall;
// Posts fuse into walls. Front-left post sits at X=16 so it clears the LED screwdriver holes at X~7.3.
screw_xy = [[16,4.7],[case_w-4.7,4.7],[4.7,case_d-4.7],[case_w-4.7,case_d-4.7]];
// LED screw axes in case coordinates (final_optics: hy=31.5 local, +/-7.5 about optical axis).
led_screw_x = optics_cx+24-31.5;
led_screw_z = [optical_z-7.5,optical_z+7.5];
nano_holes = [for(s=[-1,1],t=[-1,1])
    [nano_cx+s*nano_hole_pitch_x/2,
     nano_front_y+nano_l/2+t*nano_hole_pitch_y/2]];

assert(slot_x < sample_access-2 && slot_y < sample_access-2,
       "Enlarge sample_access when enlarging the sample.");
assert(sample_cx-holder_x/2 > led_carrier_x+carrier_t+3,
       "Sample holder collides with LED carrier.");
assert(sample_cx+holder_x/2 < sensor_carrier_x-3,
       "Sample holder collides with sensor carrier.");
assert(optical_z > floor_t+sample_floor+aperture_d/2,
       "Beam intersects sample seat.");
assert(floor_t+sample_floor+sample_h < optical_case_h+lid_t+collar_h,
       "Sample too tall for cap clearance.");
assert(battery_x+battery_w < case_w-wall && battery_y+battery_d < case_d-wall,
       "Battery envelope exceeds electronics compartment.");
assert(tray_bottom_z > floor_t+battery_h+3, "Battery-to-tray clearance too small.");
assert(bb_x-bb_gap > partition_x+wall);
assert(bb_x+bb_w+bb_gap+1.5 < case_w-wall);
assert(bb_y+bb_l+bb_gap+1.5 < tray_y+tray_l);
assert(case_h+lcd_pcb_back_z-lcd_connector_depth > wire_top_z,
       "LCD connector envelope overlaps reserved breadboard wiring height.");
assert(selftap_length-lid_t >= 3 && selftap_length-lid_t < 13,
       "Check lid screw engagement.");
assert(selftap_length-tray_t >= 3 && selftap_length-tray_t < 10,
       "Check tray screw engagement.");
assert(selftap_length-lcd_bracket_t < -lcd_post_face_z,
       "LCD frame screw must not reach through the lid.");
assert(partition_cable_w > 2*partition_cable_r && partition_cable_h > 2*partition_cable_r);

for(y=partition_cable_y) assert(y-partition_cable_w/2 > wall &&
    y+partition_cable_w/2 < case_d-wall && abs(y-optics_cy)>20,
    "Keep internal cable ports away from optics and wall ends.");
assert(case_d-wall-(optics_cy+sensor_carrier_x+carrier_t+5+sensor_pcb_t-sample_cx)
       >= sensor_rear_clearance,
       "Reserve at least 25 mm behind the sensor PCB for plug and bend.");
assert(led_face_gap >= led_component_keepout+0.5,
       "Increase LED standoff gap to clear measured component protrusion.");
assert(optics_cx-(led_board_y-led_center_from_y_edge) > wall+1 && optics_cx+led_center_from_y_edge+led_plug_run < partition_x-1,
       "Rotated LED cable/plate envelope too close to wall or partition.");
assert(optics_cy+led_carrier_x-sample_cx-led_face_gap-led_pcb_t-led_back_keepout > wall+2,
       "LED PCB/solder envelope too close to front wall.");

for(y=led_pad_y,z=led_pad_z) {
    assert(abs(y)+led_pad_size/2 < carrier_w/2,
           "LED support pad falls outside carrier: enlarge carrier_w or move pads.");
    assert(optical_z-floor_t-0.2+z-led_pad_size/2 > 0 &&
           optical_z-floor_t-0.2+z+led_pad_size/2 < carrier_h,
           "LED support pad falls outside carrier height.");
}

// No separate Nano screw posts: the real board stays in the breadboard.
module breadboard_frame() {
    translate([bb_x-bb_gap-1.5,bb_y-bb_gap-1.5,bb_mount_z]) difference() {
        cube([bb_w+2*bb_gap+3,bb_l+2*bb_gap+3,3]);
        translate([1.5,1.5,-eps]) cube([bb_w+2*bb_gap,bb_l+2*bb_gap,3+2*eps]);
    }
}
module cable_anchor(x,y) {
    translate([x,y,floor_t]) difference() {
        cube([8,5,6]);
        translate([2,-eps,-eps]) cube([4,5+2*eps,4]);
    }
}
module cable_path(points,r=0.8) {
    for(i=[0:len(points)-2]) hull() {
        translate(points[i]) sphere(r=r);
        translate(points[i+1]) sphere(r=r);
    }
}
module breadboard_envelope() {
    translate([bb_x,bb_y,bb_mount_z]) cube([bb_w,bb_l,bb_h]);
}
module wiring_envelope() {
    translate([bb_x-2,bb_y,bb_mount_z+bb_h])
        cube([bb_w+4,bb_l,wire_top_z-bb_mount_z-bb_h]);
}
// Reference USB moulded plug, 14 x 10 section, not a measured cable.
module usb_plug_envelope() {
    translate([usb_cx-7,-12,usb_open_z-5]) cube([14,25,10]);
}
module lcd_connector_envelope(lift=0) {
    translate([lcd_cx-8,lcd_cy-1,
               case_h+lift+lcd_pcb_back_z-lcd_connector_depth])
        cube([16,12,lcd_connector_depth]);
}
// Actual portrait sensor PCB position and front component reference envelopes.
function sensor_px() = sensor_carrier_x+carrier_t+5;
function sensor_y0() = sample_cy-sensor_optical_from_side;
function sensor_z0() = optical_z-sensor_optical_from_bottom;
function sensor_header_y() = sample_cy+2.54-sensor_optical_from_side;
module sensor_pcb_shape() {
    translate([sensor_px(),sensor_y0(),sensor_z0()])
        cube([sensor_pcb_t,sensor_board_w,sensor_board_h]);
}
module sensor_front_component(i) {
    if(i<2)
        translate([sensor_px()-sensor_qt_protrusion-sensor_component_margin,sensor_y0()+sensor_board_w-12.4,
                   sensor_z0()+(i==0 ? 0.2 : sensor_board_h-5.5)])
            cube([sensor_qt_protrusion+sensor_component_margin,7.0,5.3]);
    else if(i==2)
        translate([sensor_px()-4.0,sensor_y0()+15.875-1.55,optical_z-1.9])
            cube([4.0,3.1,3.8]); // Enlarged for 3.5 x 2.8 package and dimensional allowance
    else translate([sensor_px()-2,sample_cy-0.67-1.8,optical_z-1.5]) cube([2,3.6,3]); // Package centre differs from its optical aperture
}
module sensor_front_components() { for(i=[0:3]) sensor_front_component(i); }
module sensor_connector_part(i=0) {
    if(i==0)
        translate([sensor_px()+sensor_pcb_t,sensor_header_y()-1.7,optical_z-8.5])
            cube([3,3.4,17]);
    else translate([sensor_px()+sensor_pcb_t+3,sensor_header_y()-8,optical_z-11])
            cube([sensor_rear_clearance-3,16,22]);
}
module sensor_connector_envelope_local() { for(i=[0:1])sensor_connector_part(i); }
module sensor_connector_envelope() { optical_transform() sensor_connector_envelope_local(); }
module tray_posts() {
    for(p=tray_holes) translate([p[0],p[1],floor_t])
        cylinder(h=tray_bottom_z-floor_t,d=6);
}
module tray() {
    difference() {
        union() {
            translate([tray_x,tray_y,tray_bottom_z]) cube([tray_w,tray_l,tray_t]);
            breadboard_frame();
        }
        for(p=tray_holes) translate([p[0],p[1],tray_bottom_z-eps])
            cylinder(h=tray_t+4,d=screw_clear_d);
        // Clearance around enclosure corner screw columns.
        for(p=screw_xy) translate([p[0],p[1],tray_bottom_z-eps])
            cylinder(h=tray_t+4,d=10);
        // Open-sided rear notch for battery and sensor leads.
        translate([tray_x-1,78.2,tray_bottom_z-eps]) cube([10,12,tray_t+1]);
    }
}
module cable_routes(lift=0) {
    color("orange") led_cable_route();
    color("cyan") sensor_cable_route();
    color("violet") cable_path([[lcd_cx,61.2,case_h+lift-2],
        [129.3,65.2,case_h+lift-8],[129.3,89.2,77],[115.3,75.2,60]]);
    color("red") cable_path([[65.3,21.2,15],[58.8,21.2,19],
        [58.8,83.2,24],[61.3,83.2,36],[83.3,77.2,59]]);
}
module led_cable_route() {
    cable_path([[48.3,17.2,35],[50.3,17.2,50],[61.3,17.2,50],[82.3,22.2,60]]);
}
module sensor_cable_route() {
    cable_path([[21.44,101.2,30],[34.3,101.2,40],[41.3,87.2,50],[61.3,87.2,50],[82.3,71.2,60]]);
}

module nano_preview() {
    color("teal") difference() {
        translate([nano_cx-nano_w/2,nano_front_y,nano_bottom_z])
            cube([nano_w,nano_l,nano_pcb_t]);
        for(p=nano_holes) translate([p[0],p[1],nano_bottom_z-eps])
            cylinder(h=nano_pcb_t+2*eps,d=nano_hole_d);
    }
    // USB, header and shield shapes are envelope approximations, not exact CAD.
    color("silver") translate([nano_cx-4,nano_front_y-nano_usb_protrusion,
                                nano_bottom_z+nano_pcb_t]) cube([8,6,3]);
    color("silver") translate([nano_cx-5,nano_front_y+nano_l-14,
                                nano_bottom_z+nano_pcb_t]) cube([10,12,3]);
    for(s=[-1,1]) {
        color("black") translate([nano_cx+s*7.62-1.27,nano_front_y+2.53,
                                   nano_bottom_z-2.5]) cube([2.54,38.1,2.5]);
        for(i=[0:14]) color("gold")
            translate([nano_cx+s*7.62-0.3,nano_front_y+3.8+i*2.54-0.3,
                       nano_bottom_z-8.5]) cube([0.6,0.6,6]);
    }
}

// Rotate every optical feature and real component envelope together.
module optical_transform() {
    translate([optics_cx,optics_cy,0]) rotate([0,0,90])
        translate([-sample_cx,-sample_cy,0]) children();
}
module xcylinder(x,y,z,len,d) {
    translate([x,y,z]) rotate([0,90,0]) cylinder(h=len,d=d);
}

// Two edge channels locate a removable YZ plate without requiring PCB holes.
module carrier_guides(x,h=carrier_h) {
    for (s=[-1,1]) difference() {
        translate([x-1.4, sample_cy+s*carrier_w/2-3, floor_t])
            cube([carrier_t+2.8,6,h]);
        translate([x-rail_clearance,sample_cy-carrier_w/2-rail_end_clearance,floor_t+0.2])
            cube([carrier_t+2*rail_clearance,carrier_w+2*rail_end_clearance,h+1]);
    }
}

module beam_tunnel(x0,x1) {
    difference() {
        translate([x0,sample_cy-7,floor_t])
            cube([x1-x0,14,optical_z+7-floor_t]);
        xcylinder(x0-eps,sample_cy,optical_z,x1-x0+2*eps,aperture_d);
    }
}

module base_core() {
    difference() {
        union() {
            difference() {
                cube([case_w,case_d,case_h]);
                translate([wall,wall,floor_t])
                    cube([case_w-2*wall,case_d-2*wall,case_h]);
            }
            // Optical/electronics partition: seal cable passage with black foam.
            translate([partition_x,wall,floor_t])
                cube([wall,case_d-2*wall,case_h-floor_t]);
            for(p=screw_xy) translate([p[0],p[1],floor_t])
                cylinder(h=case_h-floor_t,d=8);
            tray_posts();
            // Battery locating edges; no unverified battery screw pattern.
            translate([battery_x-battery_clearance-1.5,
                       battery_y-battery_clearance-1.5,floor_t])
                cube([battery_w+2*battery_clearance+3,1.5,5]);
            translate([battery_x-battery_clearance-1.5,battery_y-battery_clearance,floor_t])
                cube([1.5,battery_d+2*battery_clearance-0.6,5]); // Rear clearance to tray post
            translate([battery_x+battery_w+battery_clearance,battery_y-battery_clearance,floor_t])
                cube([1.5,battery_d+2*battery_clearance-0.6,5]); // Rear clearance to tray post
        }
        // Lower optical deck, taller electronics deck.
        translate([-1,-1,optical_case_h])
            cube([partition_x+wall+1,case_d+2,case_h-optical_case_h+1]);
        for(p=screw_xy) translate([p[0],p[1],(p[0]<partition_x ? optical_case_h : case_h)-13])
            cylinder(h=14,d=screw_pilot_d);
        for(p=tray_holes) translate([p[0],p[1],tray_bottom_z-10])
            cylinder(h=11,d=screw_pilot_d);
        // USB plug clearance; confirm against the real Nano USB connector.
        translate([usb_cx-usb_open_w/2,-eps,usb_open_z-usb_open_h/2])
            cube([usb_open_w,wall+2*eps,usb_open_h]);
        // Screwdriver access through the front wall to the two LED screws.
        for(z=led_screw_z) translate([led_screw_x,-eps,z+optics_lift])
            rotate([-90,0,0]) cylinder(h=wall+2*eps,d=led_access_d);
        // Two rounded internal passages: front LED and rear AS7343.
        // Seal unused space around the cables with opaque soft foam.
        for(y=partition_cable_y) hull() for(sy=[-1,1],sz=[-1,1])
            xcylinder(partition_x-eps,
                      y+sy*(partition_cable_w/2-partition_cable_r),
                      partition_cable_z+sz*(partition_cable_h/2-partition_cable_r),
                      wall+2*eps,2*partition_cable_r);
        // Bottom access only; battery sits directly on the floor, switch down.
        translate([battery_switch_x-battery_switch_open_w/2,
                   battery_switch_y-battery_switch_open_d/2,-eps])
            cube([battery_switch_open_w,battery_switch_open_d,floor_t+2*eps]);
    }
}

module optics_supports(){if(optics_lift>0){
    // Raised deck perimeter is supported by longitudinal webs and cross ribs.
    translate([8.5,9,floor_t-eps])cube([2.4,82,optics_lift-floor_t+0.3]);
    translate([46.1,9,floor_t-eps])cube([2.4,82,optics_lift-floor_t+0.3]);
    for(y=[9,33,57,88.6])translate([8.5,y,floor_t-eps])cube([40,2.4,optics_lift-floor_t+0.3]);
}
}
assert(abs(partition_x-(optics_cx+19)-10)<0.001,"LED PCB edge to partition must be 10 mm");
// Optics floor plate is clipped to the case outline (it would poke 1.2 mm out of the left wall).
assert(led_screw_x-led_access_d/2 > wall && led_screw_x+led_access_d/2 < screw_xy[0][0]-4,
       "LED screwdriver holes hit the left wall or the front-left post.");
module base(){union(){base_core();optics_supports();
    intersection(){final_transform()final_optics();cube([case_w,case_d,case_h]);}
    translate([partition_x-2,wall,optical_case_h-2])cube([2+wall,case_d-2*wall,2]);
}}
module holder() {
    difference() {
        translate([-holder_x/2,-holder_y/2,0]) cube([holder_x,holder_y,holder_height]);
        translate([-slot_x/2,-slot_y/2,sample_floor])
            cube([slot_x,slot_y,holder_height+1]);
        // Lead-in chamfer, not a tapered measurement seat.
        hull() {
            translate([-slot_x/2,-slot_y/2,holder_height-1]) cube([slot_x,slot_y,0.1]);
            translate([-slot_x/2-1,-slot_y/2-1,holder_height]) cube([slot_x+2,slot_y+2,0.1]);
        }
        xcylinder(-holder_x/2-1,0,optical_z-floor_t,holder_x+2,aperture_d);
    }
}

// Light baffles kept separate from PCB retention; all are part of the one base.
module optical_mask() {
    difference() {
        translate([0,-7,0]) cube([carrier_t,14,optical_z+7-floor_t]);
        xcylinder(-eps,0,optical_z-floor_t,carrier_t+2*eps,aperture_d);
    }
}
// Open-top frame: one full C rail, one back rail with a low front tab.
// Populated face/connector clearance is open. PCB slides vertically down.
module drop_frame(x0,y0,z0,bw,bh,bt,gap,lip,front_tab_top,
                  thin_first_side=false) {
    back=x0-frame_slot_extra/2-frame_wall;
    slot_back=x0-frame_slot_extra/2;
    slot_front=x0+bt+frame_slot_extra/2;
    front=slot_front+frame_wall;
    lo=y0-gap-1.8;
    hi=y0+bw+gap+1.8;
    top=z0+bh+1.5;
    bridge_top=z0-1.2;
    // Pedestal and two narrow PCB bottom-edge stops.
    translate([back,lo,floor_t-eps]) cube([front-back,hi-lo,bridge_top-floor_t+eps]);
    for(y=[y0+4,y0+bw-7])
        translate([x0,y,bridge_top-eps]) cube([bt,3,1.2+eps]);
    // Back retaining strips: contact only the bare PCB edge.
    for(y=[lo,y0+bw-lip])
        translate([back,y,floor_t-eps])
            cube([frame_wall,(y==lo ? y0+lip-lo : hi-y),top-floor_t+eps]);
    // Outer edge stops. LED connector side retains only the back half above tab.
    for(y=[lo,y0+bw+gap]) {
        first=(y==lo);
        endx=(thin_first_side && first) ? x0+bt/2 : front;
        translate([back,y,floor_t-eps]) cube([endx-back,1.8,top-floor_t+eps]);
        if(thin_first_side && first)
            translate([back,y,floor_t-eps]) cube([front-back,1.8,front_tab_top-floor_t+eps]);
    }
    // Full C capture on the clear side; low opposite tab avoids components.
    full_y=thin_first_side ? y0+bw-lip : lo;
    full_w=thin_first_side ? hi-full_y : y0+lip-lo;
    translate([slot_front,full_y,floor_t-eps])
        cube([frame_wall,full_w,top-floor_t+eps]);
    tab_y=thin_first_side ? lo : y0+bw-lip;
    tab_w=thin_first_side ? y0+lip-lo : hi-tab_y;
    translate([slot_front,tab_y,z0+3])
        cube([frame_wall,tab_w,front_tab_top-z0-3]);
}
module led_drop_frame() {
    drop_frame(led_carrier_x-led_face_gap-led_pcb_t,
        sample_cy-led_center_from_y_edge,optical_z-led_center_from_z_edge,
        led_board_y,led_board_z,led_pcb_t,led_side_gap,1.2,
        optical_z-led_center_from_z_edge+5.0,true);
}
module sensor_drop_frame() {
    // Sensor populated face is the opposite PCB face to the LED module.
    translate([2*sensor_px()+sensor_pcb_t,0,0]) mirror([1,0,0])
    drop_frame(sensor_px(),sensor_y0(),sensor_z0(),sensor_board_w,sensor_board_h,
        sensor_pcb_t,sensor_side_gap,sensor_lip,sensor_z0()+4.7,false);
}
// Local LED coordinates: centre of emission is (0,0,0); emission points +X.
// Geometry below is an adjustable clearance model, NOT a manufacturer STEP model.
module led_pcb_shape() {
    translate([-led_face_gap-led_pcb_t,-led_center_from_y_edge,-led_center_from_z_edge])
        cube([led_pcb_t,led_board_y,led_board_z]);
}
module led_body_shape() {
    // Total projection and lateral sizes are measured; split base/dome is schematic.
    translate([-led_face_gap,-led_base_size/2,-led_base_size/2])
        cube([led_base_height_proxy,led_base_size,led_base_size]);
    xcylinder(-led_face_gap+led_base_height_proxy,0,0,
              led_front_height-led_base_height_proxy-led_lens_d/2,led_lens_d);
    intersection() {
        translate([-led_face_gap+led_front_height-led_lens_d/2,0,0]) sphere(d=led_lens_d);
        translate([-led_face_gap+led_front_height-led_lens_d/2,-led_lens_d/2,-led_lens_d/2])
            cube([led_lens_d/2,led_lens_d,led_lens_d]);
    }
}
module led_body_keepout() {
    translate([-led_face_gap,-led_base_size/2,-led_base_size/2])
        cube([led_front_height,led_base_size,led_base_size]);
}
module led_connector_shape() {
    translate([-led_face_gap,-led_center_from_y_edge,-4]) cube([6.5,7,8]);
}
module led_plug_shape() {
    translate([-led_face_gap,-led_center_from_y_edge-led_plug_run,-4.5])
        cube([7.5,led_plug_run,9]); // Cable exits along PCB long side towards -Y
}
module led_solder_keepout(i=0) {
    translate([-led_face_gap-led_pcb_t-led_back_keepout,
               i==0 ? -6 : -led_center_from_y_edge+3, i==0 ? -5 : -4])
        cube([led_back_keepout,i==0 ? 12 : 4,i==0 ? 10 : 8]);
}
module led_envelope_local() {
    led_pcb_shape();
    translate([-led_face_gap-led_pcb_t-led_back_keepout,
               -led_center_from_y_edge,-led_center_from_z_edge])
        cube([led_back_keepout,led_board_y,led_board_z]);
    led_body_keepout();
    led_connector_shape();
    led_plug_shape();
}
module led_preview() {
    translate([led_carrier_x,sample_cy,optical_z]) {
        color("darkgreen") led_pcb_shape();
        color([1,0.94,0.63]) led_body_shape();
        color("ivory") led_connector_shape();
        color([0.7,0.7,0.7,0.45]) led_plug_shape();
    }
}

// Two flat-printing lids avoid supporting a large stepped overhang.
module lid_left(){difference(){
    cube([partition_x-0.3,case_d,lid_t]);
    translate([optics_cx-12.4,optics_cy-12.4,-eps])cube([24.8,24.8,lid_t+2*eps]);
    for(p=screw_xy)if(p[0]<partition_x)translate([p[0],p[1],-eps])cylinder(h=lid_t+2*eps,d=screw_clear_d);
}}
// Default rear frame clamps the four metal post end faces without using their threads.
// Set lcd_use_m2=true only when using additional M2 machine screws.
// Frame has two side attachments to the lid; no screw crosses the glass.
module lcd_bracket() {
    difference() {
        union() {
            for(y=[-lcd_mount_pitch_y/2,lcd_mount_pitch_y/2])
                translate([lcd_cx-lcd_anchor_x-3,lcd_cy+y-3,lcd_bracket_z])
                    cube([2*lcd_anchor_x+6,6,lcd_bracket_t]);
            for(x=[-lcd_anchor_x,lcd_anchor_x])
                translate([lcd_cx+x-3,lcd_cy-lcd_mount_pitch_y/2-3,lcd_bracket_z])
                    cube([6,lcd_mount_pitch_y+6,lcd_bracket_t]);
        }
        if(lcd_use_m2) for(x=[-lcd_mount_pitch_x/2,lcd_mount_pitch_x/2])
            for(y=[-lcd_mount_pitch_y/2,lcd_mount_pitch_y/2])
                translate([lcd_cx+x,lcd_cy+y,lcd_bracket_z-eps])
                    cylinder(h=lcd_bracket_t+2*eps,d=lcd_m2_clear_d);
        for(x=[-lcd_anchor_x,lcd_anchor_x])
            translate([lcd_cx+x,lcd_cy,lcd_bracket_z-eps])
                cylinder(h=lcd_bracket_t+2*eps,d=screw_clear_d);
    }
}
module lid_right() {
    difference() {
        union() {
            translate([partition_x,0,0]) cube([case_w-partition_x,case_d,lid_t]);
            for(x=[-lcd_anchor_x,lcd_anchor_x])
                translate([lcd_cx+x,lcd_cy,lcd_post_face_z])
                    cylinder(h=-lcd_post_face_z+eps,d=7);
        }
        for(p=screw_xy) if(p[0]>partition_x)
            translate([p[0],p[1],-eps]) cylinder(h=lid_t+2*eps,d=screw_clear_d);
        translate([lcd_cx-lcd_window_w/2,lcd_cy-lcd_window_h/2,-eps])
            cube([lcd_window_w,lcd_window_h,lid_t+2*eps]);
        translate([lcd_cx-lcd_glass_w/2-lcd_pocket_clearance,
                   lcd_cy-lcd_glass_h/2-lcd_pocket_clearance,-eps])
            cube([lcd_glass_w+2*lcd_pocket_clearance,lcd_glass_h+2*lcd_pocket_clearance,lcd_pocket_depth+eps]);
        for(x=[-lcd_anchor_x,lcd_anchor_x])
            translate([lcd_cx+x,lcd_cy,lcd_post_face_z-eps])
                cylinder(h=5.5,d=lcd_anchor_pilot);
    }
}
module lid() { // Assembly preview only: export lid_left and lid_right separately.
    lid_left();
    translate([0,0,case_h-optical_case_h]) lid_right();
}

module cap() {
    difference() {
        translate([-cap_outer/2,-cap_outer/2,0]) cube([cap_outer,cap_outer,cap_h]);
        translate([-cap_inner/2,-cap_inner/2,-eps])
            cube([cap_inner,cap_inner,cap_h-cap_roof+eps]);
        // Shallow grip grooves on two outer faces.
        for(z=[3,6,9]) for(s=[-1,1])
            translate([s*cap_outer/2-0.65,-12,z]) cube([1.3,24,0.8]);
    }
}

// Optional small bench coupon, not an additional assembly component.
module frames_fit_test() {
    union() {
        cube([35,38,1.6]);
        translate([-2.5,-39.5,-1.4]) led_drop_frame();
        translate([-48.5,-43.211,-1.4]) sensor_drop_frame();
    }
}

module components(lid_lift=0) {
    // '%' makes these PREVIEW ONLY. They are not printable geometry.
    final_transform()final_optics("components");
    %nano_preview();
    %color("dimgray") translate([battery_x,battery_y,floor_t])
        cube([battery_w,battery_d,battery_h]);
    %color("orange")translate([battery_switch_x-3,battery_switch_y-5,floor_t-0.2])cube([6,10,0.3]);
    %color("white") breadboard_envelope();
    %color("gray") translate([nano_cx-1,bb_y+2,bb_mount_z+bb_h+0.05])
        cube([2,bb_l-4,0.2]);
    if(show_wires) %cable_routes(lid_lift);
    if(show_clearances) {
        %color([1,0.5,0,0.15]) wiring_envelope();
        %color([1,0.5,0,0.2]) sensor_connector_envelope();
        %color([1,0,1,0.2]) lcd_connector_envelope(lid_lift);
        %color([1,0.2,0,0.25]) usb_plug_envelope();
    }
    %color("navy") translate([lcd_cx-lcd_board_w/2,lcd_cy-lcd_board_h/2,
                              case_h+lid_lift+lcd_pcb_back_z])
        cube([lcd_board_w,lcd_board_h,1.6]);
}

module assembly(explode=false) {
    lift = explode ? 36 : 0;
    color([0.20,0.25,0.30]) base();
    color([0.78,0.82,0.85]) translate([0,0,optical_case_h+lift]) lid();
    color([0.58,0.65,0.70]) tray();
    color("orange") translate([0,0,case_h+lift-(explode ? 16 : 0)]) lcd_bracket();
    color([0.15,0.18,0.20])translate([0,0,explode?28:0])final_transform()final_optics("cap");
    if(show_components) components(lift);
}


module final_optics(mode="body") {
// Integrated optical tunnel V1.6 | Tianyi Yu | 2026-11-26
// One integrated black tunnel body; small cuvette cap only.
// Optical compartment only; electronics remain external. Units: mm.
// CERN-OHL-P-2.0. Mechanical reference: Adafruit AS7343 official Eagle PCB.
// part="fixture" exports the body; part="cap" the small sample cap.

/* [View] */
part = "check"; // [assembly,fixture,cap,print,cutaway]
cap_lift = 12; // Preview only
wall_t = 2.4;
cap_fit = 0.3; // total lateral clearance
show_components = true;
show_clearances = false;

/* [Optical axis and internal fixture] */
base_l = 82;
base_w = 40;
floor_t = 3;
optical_z = 20; // 15 mm above cuvette external bottom
sample_cx = 43;
sample_cy = 24;
led_carrier_x = 16;
sensor_carrier_x = 68;
carrier_t = 2.4;
aperture_d = 8;

/* [Cuvette - user dimensions] */
sample_x = 12;
sample_y = 12;
sample_h = 45;
sample_clearance = 0.3;
sample_floor = 2;
holder_height = 42;
holder_wall = 3;

/* [White LED - user measurements] */
led_board_y = 30;
led_board_z = 22;
led_pcb_t = 1;
led_center_from_y_edge = 19; // 30-11: measured 11 from short edge AWAY from white plug
led_center_from_z_edge = 11;
led_lens_d = 5;
led_base_size = 7.5;
led_total_from_pcb_back = 9;
led_front_height = led_total_from_pcb_back-led_pcb_t;
led_tip_clearance = 1;
led_face_gap = 0.3; // Compressed gasket gap at mounting wall
led_hole_spacing = 15;
led_hole_from_short_edge = 3.5;
led_pilot_d = 1.7; // No.2 self-tapping screw pilot; tune for material
led_pilot_depth = 6.0;
led_socket_side = 8.3;
led_base_height_proxy = 3; // Schematic split only; total 8 mm is measured
led_back_keepout = 4; // Solder projection reference
led_plug_run = 5; // Cable plug/bend reference; may extend beyond base edge

/* [Drop-in frames] */
frame_wall = 1.6;
frame_slot_extra = 0.5; // Total thickness allowance, 0.3 each face
led_side_gap = 0.4;
sensor_side_gap = 0.20;
sensor_board_w = 17.78; // Portrait board width, official Eagle outline
sensor_board_h = 25.4;
sensor_pcb_t = 1.5;
sensor_optical_from_side = 9.179; // 8.509 package centre + 0.67 window datum
sensor_optical_from_bottom = 12.7;
sensor_qt_total_thickness = 5;
sensor_qt_protrusion = sensor_qt_total_thickness-sensor_pcb_t;
sensor_component_margin = 0.5;
sensor_lip = 0.6;
sensor_rear_clearance = 25; // External free space for connector

/* [Hidden] */
$fn=48;
eps=0.02;
slot_x=sample_x+2*sample_clearance;
slot_y=sample_y+2*sample_clearance;
holder_x=slot_x+2*holder_wall;
holder_y=slot_y+2*holder_wall;
assert(led_tip_clearance>=0.5);
assert(led_front_height>led_base_height_proxy+led_lens_d/2);
assert(optical_z>floor_t+sample_floor+aperture_d/2);
assert(sample_floor>=1.5);
assert(sample_cx-holder_x/2>led_carrier_x+carrier_t);
assert(sample_cx+holder_x/2<sensor_carrier_x);
assert(sample_cy-led_center_from_y_edge-led_side_gap-1.8>0);
assert(sample_cy-led_center_from_y_edge+led_board_y+led_side_gap+1.8<base_w);
module optical_transform(){children();} // This fixture's axis is already along +X
sensor_outward_shift = 2; // Extra clearance from tunnel end
function sensor_px()=sensor_carrier_x+carrier_t+5+sensor_outward_shift;
function sensor_y0()=sample_cy-sensor_optical_from_side;
function sensor_z0()=optical_z-sensor_optical_from_bottom;
function sensor_header_y()=sample_cy+2.54-sensor_optical_from_side;
module xcylinder(x,y,z,len,d) {
    translate([x,y,z]) rotate([0,90,0]) cylinder(h=len,d=d);
}

module holder() {
    difference() {
        translate([-holder_x/2,-holder_y/2,0]) cube([holder_x,holder_y,holder_height]);
        translate([-slot_x/2,-slot_y/2,sample_floor])
            cube([slot_x,slot_y,holder_height+1]);
        // Lead-in chamfer, not a tapered measurement seat.
        hull() {
            translate([-slot_x/2,-slot_y/2,holder_height-1]) cube([slot_x,slot_y,0.1]);
            translate([-slot_x/2-1,-slot_y/2-1,holder_height]) cube([slot_x+2,slot_y+2,0.1]);
        }
        xcylinder(-holder_x/2-1,0,optical_z-floor_t,holder_x+2,aperture_d);
    }
}

module optical_mask() {
    difference() {
        translate([0,-7,0]) cube([carrier_t,14,optical_z+7-floor_t]);
        xcylinder(-eps,0,optical_z-floor_t,carrier_t+2*eps,aperture_d);
    }
}

module drop_frame(x0,y0,z0,bw,bh,bt,gap,lip,front_tab_top,
                  thin_first_side=false) {
    back=x0-frame_slot_extra/2-frame_wall;
    slot_back=x0-frame_slot_extra/2;
    slot_front=x0+bt+frame_slot_extra/2;
    front=slot_front+frame_wall;
    lo=y0-gap-1.8;
    hi=y0+bw+gap+1.8;
    top=z0+bh+1.5;
    bridge_top=z0-1.2;
    // Pedestal and two narrow PCB bottom-edge stops.
    translate([back,lo,floor_t-eps]) cube([front-back,hi-lo,bridge_top-floor_t+eps]);
    for(y=[y0+4,y0+bw-7])
        translate([x0,y,bridge_top-eps]) cube([bt,3,1.2+eps]);
    // Back retaining strips: contact only the bare PCB edge.
    for(y=[lo,y0+bw-lip])
        translate([back,y,floor_t-eps])
            cube([frame_wall,(y==lo ? y0+lip-lo : hi-y),top-floor_t+eps]);
    // Outer edge stops. LED connector side retains only the back half above tab.
    for(y=[lo,y0+bw+gap]) {
        first=(y==lo);
        endx=(thin_first_side && first) ? x0+bt/2 : front;
        translate([back,y,floor_t-eps]) cube([endx-back,1.8,top-floor_t+eps]);
        if(thin_first_side && first)
            translate([back,y,floor_t-eps]) cube([front-back,1.8,front_tab_top-floor_t+eps]);
    }
    // Full C capture on the clear side; low opposite tab avoids components.
    full_y=thin_first_side ? y0+bw-lip : lo;
    full_w=thin_first_side ? hi-full_y : y0+lip-lo;
    translate([slot_front,full_y,floor_t-eps])
        cube([frame_wall,full_w,top-floor_t+eps]);
    tab_y=thin_first_side ? lo : y0+bw-lip;
    tab_w=thin_first_side ? y0+lip-lo : hi-tab_y;
    translate([slot_front,tab_y,z0+3])
        cube([frame_wall,tab_w,front_tab_top-z0-3]);
}

module led_mount_wall(){
    // PCB front rests on a 0.3 mm compressed opaque gasket.
    // Two holes lie on the far short edge, 3.5 mm in from that edge.
    hy=sample_cy-led_center_from_y_edge+led_board_y-led_hole_from_short_edge;
    difference(){
        translate([led_carrier_x,hy-3.5,floor_t-eps])cube([8,7,30+eps]);
        for(hz=[optical_z-led_hole_spacing/2,optical_z+led_hole_spacing/2]){
            xcylinder(led_carrier_x-eps,hy,hz,led_pilot_depth+eps,led_pilot_d);
            xcylinder(led_carrier_x-eps,hy,hz,0.5,2.3);
        }
    }
}
module sensor_slide_clearance(){
    for(i=[0:3])hull(){
        minkowski(){sensor_front_component(i);cube([0.6,0.6,0.6],center=true);}
        translate([0,0,35])minkowski(){sensor_front_component(i);cube([0.6,0.6,0.6],center=true);}
    }
}
module sensor_frame_raw(){
    px=sensor_px();y0=sensor_y0();z0=sensor_z0();
    lo=y0-sensor_side_gap-1.8;
    hi=y0+sensor_board_w+sensor_side_gap+1.8;
    front=px-frame_slot_extra/2-frame_wall;
    rear=px+sensor_pcb_t+frame_slot_extra/2;
    top=z0+sensor_board_h+1.5;
    union(){
        translate([front,lo,floor_t-eps])cube([rear+frame_wall-front,hi-lo,z0-1.2-floor_t+eps]);
        for(y=[y0+4,y0+sensor_board_w-7])
            translate([px,y,z0-1.2-eps])cube([sensor_pcb_t,3,1.2+eps]);
        for(y=[lo,y0+sensor_board_w+sensor_side_gap])
            translate([front,y,floor_t-eps])cube([rear+frame_wall-front,1.8,top-floor_t+eps]);
        // Retaining faces on BOTH edges, component relief cut afterwards.
        for(y=[lo,y0+sensor_board_w-sensor_lip]){
            w=(y==lo)?y0+sensor_lip-lo:hi-y;
            translate([front,y,floor_t-eps])cube([frame_wall,w,top-floor_t+eps]);
            translate([rear,y,floor_t-eps])cube([frame_wall,w,top-floor_t+eps]);
        }
        // Broad tapered roots, rather than thin vertical strips meeting the floor.
        for(y=[lo,y0+sensor_board_w+sensor_side_gap])hull(){
            translate([front-3,y,floor_t-eps])cube([rear+frame_wall-front+3,1.8,0.3]);
            translate([front,y,z0+1])cube([rear+frame_wall-front,1.8,0.3]);
        }
    }
}
module sensor_drop_frame(){difference(){sensor_frame_raw();sensor_slide_clearance();}}

module led_pcb_shape() {
    translate([-led_face_gap-led_pcb_t,-led_center_from_y_edge,-led_center_from_z_edge])
        cube([led_pcb_t,led_board_y,led_board_z]);
}

module led_body_shape() {
    // Total projection and lateral sizes are measured; split base/dome is schematic.
    translate([-led_face_gap,-led_base_size/2,-led_base_size/2])
        cube([led_base_height_proxy,led_base_size,led_base_size]);
    xcylinder(-led_face_gap+led_base_height_proxy,0,0,
              led_front_height-led_base_height_proxy-led_lens_d/2,led_lens_d);
    intersection() {
        translate([-led_face_gap+led_front_height-led_lens_d/2,0,0]) sphere(d=led_lens_d);
        translate([-led_face_gap+led_front_height-led_lens_d/2,-led_lens_d/2,-led_lens_d/2])
            cube([led_lens_d/2,led_lens_d,led_lens_d]);
    }
}

module led_body_keepout() {
    translate([-led_face_gap,-led_base_size/2,-led_base_size/2])
        cube([led_front_height,led_base_size,led_base_size]);
}

module led_connector_shape() {
    translate([-led_face_gap,-led_center_from_y_edge,-4]) cube([6.5,7,8]);
}

module led_plug_shape() {
    translate([-led_face_gap,-led_center_from_y_edge-led_plug_run,-4.5])
        cube([7.5,led_plug_run,9]); // Cable exits along PCB long side towards -Y
}

module led_solder_keepout(i=0) {
    translate([-led_face_gap-led_pcb_t-led_back_keepout,
               i==0 ? -6 : -led_center_from_y_edge+3, i==0 ? -5 : -4])
        cube([led_back_keepout,i==0 ? 12 : 4,i==0 ? 10 : 8]);
}

module sensor_pcb_shape() {
    translate([sensor_px(),sensor_y0(),sensor_z0()])
        cube([sensor_pcb_t,sensor_board_w,sensor_board_h]);
}

module sensor_front_component(i) {
    if(i<2)
        translate([sensor_px()-sensor_qt_protrusion-sensor_component_margin,sensor_y0()+sensor_board_w-12.4,
                   sensor_z0()+(i==0 ? 0.2 : sensor_board_h-5.5)])
            cube([sensor_qt_protrusion+sensor_component_margin,7.0,5.3]);
    else if(i==2)
        translate([sensor_px()-4.0,sensor_y0()+15.875-1.55,optical_z-1.9])
            cube([4.0,3.1,3.8]); // Enlarged for 3.5 x 2.8 package and dimensional allowance
    else translate([sensor_px()-2,sample_cy-0.67-1.8,optical_z-1.5]) cube([2,3.6,3]); // Package centre differs from its optical aperture
}

module sensor_front_components() { for(i=[0:3]) sensor_front_component(i); }

module sensor_connector_part(i=0) {
    if(i==0)
        translate([sensor_px()+sensor_pcb_t,sensor_header_y()-1.7,optical_z-8.5])
            cube([3,3.4,17]);
    else translate([sensor_px()+sensor_pcb_t+3,sensor_header_y()-8,optical_z-11])
            cube([sensor_rear_clearance-3,16,22]);
}

module sensor_connector_envelope_local() { for(i=[0:1])sensor_connector_part(i); }

module sensor_connector_envelope() { optical_transform() sensor_connector_envelope_local(); }

module original_fixture() {
    union() {
        cube([base_l,base_w,floor_t]);
        translate([sample_cx,sample_cy,floor_t-eps]) holder();

        translate([sensor_carrier_x,sample_cy,floor_t]) optical_mask();
        led_mount_wall();
        sensor_drop_frame();
    }
}
module preview_components() {
    %translate([led_carrier_x,sample_cy,optical_z]) {
        color("seagreen")led_pcb_shape();
        color("lightyellow")led_body_shape();
        color("ivory"){led_connector_shape();led_plug_shape();}
    }
    %color("royalblue")sensor_pcb_shape();
    for(i=[0:3])
        %color(i<2 ? "ivory" : (i==2 ? "gold" : "dimgray"))sensor_front_component(i);
    %color([0.2,0.8,0.9,0.35])
        translate([sample_cx-sample_x/2,sample_cy-sample_y/2,floor_t+sample_floor])
            cube([sample_x,sample_y,sample_h]);
    %color("gold")xcylinder(led_carrier_x-led_tip_clearance,sample_cy,optical_z,
                           sensor_px()-led_carrier_x+led_tip_clearance,0.7);
    if(show_clearances) %color([1,0.5,0,0.15])sensor_connector_envelope_local();
}

// Closed optical tubes connect directly to the sample holder.
module tunnel_segment(x0,x1){
    difference(){
        translate([x0,sample_cy-7,floor_t-eps])
            cube([x1-x0,14,optical_z+7-floor_t+eps]);
        xcylinder(x0-eps,sample_cy,optical_z,x1-x0+2*eps,aperture_d);
    }
}
module tunnel_raw(){
    difference(){
        tunnel_segment(led_carrier_x,sample_cx-holder_x/2+eps);
        // Square receiving pocket accommodates the complete measured LED projection.
        translate([led_carrier_x-eps,sample_cy-led_socket_side/2,optical_z-led_socket_side/2])
            cube([led_front_height+0.5,led_socket_side,led_socket_side]);
    }
    tunnel_segment(sample_cx+holder_x/2-eps,sensor_carrier_x+carrier_t+5-2.3); // Keep original mouth; do NOT follow outward sensor shift
    // Join both sensor rails directly to the optical side walls.
    px=sensor_px();y0=sensor_y0();
    for(y=[y0-sensor_side_gap-1.8,y0+sensor_board_w-sensor_lip]){
        w=(y<sample_cy)?sensor_lip+sensor_side_gap+1.8:sensor_lip+sensor_side_gap+1.8;
        hull(){
            translate([sensor_carrier_x,sample_cy+(y<sample_cy?-7:5.2),floor_t-eps])cube([2.4,1.8,optical_z+7-floor_t]);
            translate([px-frame_slot_extra/2-frame_wall,y,floor_t-eps])cube([frame_wall,w,optical_z+7-floor_t]);
        }
    }
}
module tunnel(){difference(){tunnel_raw();sensor_slide_clearance();}}
module fixture(){union(){original_fixture();tunnel();}}
module sample_cap(){
    inner_x=holder_x+cap_fit;
    inner_y=holder_y+cap_fit;
    bottom=floor_t+holder_height-5;
    ceiling=floor_t+sample_floor+sample_h+0.8;
    difference(){
        translate([sample_cx-inner_x/2-wall_t,sample_cy-inner_y/2-wall_t,bottom])
            cube([inner_x+2*wall_t,inner_y+2*wall_t,ceiling+wall_t-bottom]);
        translate([sample_cx-inner_x/2,sample_cy-inner_y/2,bottom-eps])
            cube([inner_x,inner_y,ceiling-bottom+eps]);
    }
}
module cut_fixture(){
    difference(){fixture();
        translate([15,sample_cy-20,optical_z])cube([59,20,40]);
    }
}

if(mode=="body")fixture();
else if(mode=="cap")sample_cap();
else if(mode=="components")preview_components();
else if(mode=="sensor_clearance"){sensor_pcb_shape();sensor_front_components();sensor_connector_envelope_local();}
}
module final_transform(){translate([optics_cx,optics_cy,optics_lift])rotate([0,0,90])translate([-43,-24,0])children();}

if(part=="base") base();
else if(part=="lid") lid();
else if(part=="lid_left") lid_left();
else if(part=="lid_right") translate([-partition_x,case_d,lid_t]) rotate([180,0,0]) lid_right();
else if(part=="lcd_bracket") translate([-lcd_cx,-lcd_cy,-lcd_bracket_z]) lcd_bracket();
else if(part=="tray") translate([-tray_x,-tray_y,-tray_bottom_z]) tray();
else if(part=="cap") translate([0,50,53.2])rotate([180,0,0])final_optics("cap");
else if(part=="fit_test") frames_fit_test();
else if(part=="layout") {
    base();
    translate([case_w+8,0,0]) lid_left();
    translate([case_w+8-partition_x,case_d*2+8,lid_t]) rotate([180,0,0]) lid_right();
    translate([0,case_d+60,53.2])rotate([180,0,0])final_optics("cap");
    translate([case_w+95-tray_x,-tray_y,-tray_bottom_z]) tray();
    translate([case_w+130-lcd_cx,case_d+35-lcd_cy,-lcd_bracket_z]) lcd_bracket();
}
else if(part!="check") assembly(part=="exploded");

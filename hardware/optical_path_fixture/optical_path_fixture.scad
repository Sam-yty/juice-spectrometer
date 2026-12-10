// Integrated optical tunnel V1.2 | Tianyi Yu | 2026-11-26
// One integrated black tunnel body; small cuvette cap only.
// Optical compartment only; electronics remain external. Units: mm.
// CERN-OHL-P-2.0. Mechanical reference: Adafruit AS7343 official Eagle PCB.
// part="fixture" exports the body; part="cap" the small sample cap.

/* [View] */
part = "assembly"; // [assembly,fixture,cap,print,cutaway]
cap_lift = 12; // Preview only
wall_t = 2.4;
cap_fit = 0.6; // total lateral clearance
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
sample_clearance = 1;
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
led_face_gap = led_front_height+led_tip_clearance;
led_base_height_proxy = 3; // Schematic split only; total 8 mm is measured
led_back_keepout = 4; // Solder projection reference
led_plug_run = 18; // Cable plug/bend reference; may extend beyond base edge

/* [Drop-in frames] */
frame_wall = 1.6;
frame_slot_extra = 0.6; // Total thickness allowance, 0.3 each face
led_side_gap = 0.4;
sensor_side_gap = 0.25;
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
        translate([led_carrier_x,sample_cy,floor_t]) optical_mask();
        translate([sensor_carrier_x,sample_cy,floor_t]) optical_mask();
        led_drop_frame();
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
    tunnel_segment(led_carrier_x-led_tip_clearance+0.5,sample_cx-holder_x/2+eps);
    tunnel_segment(sample_cx+holder_x/2-eps,sensor_carrier_x+carrier_t+5-2.3);
}
module tunnel(){
    difference(){
        tunnel_raw();
        // Leave the populated sensor edge free along its downward insertion path.
        for(i=[0:3])hull(){
            sensor_front_component(i);
            translate([0,0,35])sensor_front_component(i);
        }
    }
}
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
if(part=="fixture")fixture();
else if(part=="cap")sample_cap();
else if(part=="print"){
    fixture();
    translate([0,90,floor_t+sample_floor+sample_h+0.8+wall_t])
        rotate([180,0,0])sample_cap();
}
else if(part=="cutaway"){
    color([.13,.15,.17])cut_fixture();
    if(show_components)preview_components();
}
else if(part=="assembly"){
    color([.13,.15,.17])fixture();
    color([.23,.25,.27])translate([0,0,cap_lift])sample_cap();
    if(show_components)preview_components();
}

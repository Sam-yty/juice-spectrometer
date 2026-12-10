# Enclosure V8.5 (compact shell)

Source: `spectrophotometer_v1.scad` (OpenSCAD). Set `part` to `base`, `lid_left`, `lid_right`, `tray`, `cap` or
`lcd_bracket` and export each part as STL; the six STL files in this folder were exported this way. `exploded`,
`assembled` and `layout` give the preview renders (`render_*.png`; `enclosure_preview.png` = exploded view).

**Printing:** black PLA, 0.2 mm layers, no supports, the printer's default infill (printed on a Bambu Lab printer).
The black walls enclose the whole optical path, so no tape is needed.
**Fasteners:** 12 × No. 2 × 6.5 mm self-tapping screws: 4 lid corner posts, 4 tray, 2 LCD bracket, 2 LED module.
**Cuvette:** 12 × 12 × 45 mm PMMA, 10 mm path (Kartell 0196100).

## V8.5 changes

Outside size 122.8 × 113.2 × 65 mm (V8.4: 132.5 × 116 × 65). The optics and the electronics keep their relative
positions; only the shell was brought in.

- Front wall (USB side, shared by both compartments) moved in by 2.8 mm; its inner face is 0.3 mm from the front
  edge of the tray / breadboard pocket. The tray front edge is now flush with the pocket (tray_y = 2.7,
  tray_l = 97.5).
- Left outer wall of the optical compartment moved in by 9.7 mm: the inner wall is 1.4 mm from the LED PCB edge
  and 0.55 mm from the cuvette cap; the left edge of the cuvette opening in `lid_left` lies on the inner wall face.
  The 1.2 mm of optical base plate that stuck out of the shell was cut off.
- USB opening moved down by half its height (7 mm); the opening now spans Z 33.1–47.1 mm. The Nano preview model
  in the code was not moved, so in the preview the USB socket and the opening do not line up; the printed part is
  correct.
- Ø6 mm screwdriver holes in the front wall on the axes of the two LED screws (X = 7.3, Z = 12.5 / 27.5), so the
  LED can be screwed in from outside.
- Front-left screw post moved to X = 16 to clear the screwdriver holes; the other three posts are merged into the
  corners.
- The 24 × 30 mm battery-switch opening in the floor partly overlaps the right-front tray post (117, 15.2) in the
  model; this caused no problem in the printed part.

## V8.4: battery switch in the corner (history)

The battery holder's switch faces the floor, with no extra support; the earlier side opening is closed. Access
opening in the floor 24 × 30 mm, centre placed from measurements: 12 mm from the long edge and 7 mm from the short
edge at the cable end, in the corner of that short edge away from the cable exit. The battery holder must be fitted
in this orientation.

Measured: LED PCB side edge to the inside of the middle partition 10 mm; 5 mm left for wire ends. Optical
compartment wall 42 mm high; with the 3 mm lid the top is at 45 mm, the cap top at 53.2 mm (8.2 mm exposed).

The optics are not raised; the electronics lid top is at 65 mm, about 20 mm above the cuvette holder top (45 mm).

Kept: LED, sensor and tube positions; sensor slot 2.0 mm; total cap clearance 0.3 mm; cuvette slot 12.6 mm. The
tray and breadboard sit above the battery holder.

Wiring space budget: 10 mm above the breadboard and 8 mm behind the LCD header (a design budget, not a measured
size). Route the wires to the sides and do not press on the headers.

# Enclosure V8.7 (raised optics, flat lid, no tray)

This is the version that was printed and used for all measurements in the report.

Source: `spectrophotometer_v1.scad` (OpenSCAD). Set `part` to `base`, `lid`, `cap` or `lcd_bracket` and export
each part as STL; the four STL files in this folder are the ones that were printed. `lid.stl` is already turned
over, so it prints top face down. `exploded`, `assembled` and `layout` give the preview renders (`render_*.png`;
`enclosure_preview.png` = exploded view; `preview_v8.7.png` = the original design render).
`assembly_exploded.scad` draws the labelled exploded view with all screws (`render_exploded_full.png`), and
`assembly_steps.scad` draws the assembly steps (`step_1.png` to `step_5.png`) used in the report appendix.

**Printing:** black PLA, 0.2 mm layers, no supports, the printer's default infill (printed on a Bambu Lab printer).
The black walls enclose the whole optical path, so no tape is needed.
**Fasteners:** 8 × No. 2 × 6.5 mm self-tapping screws: 4 lid corner posts, 2 LCD bracket (driven up into the two
posts under the lid), 2 LED module (driven through the front-wall holes).
**Cuvette:** 12 × 12 × 45 mm PMMA, 10 mm path (Kartell 0196100).
**Outside size:** 122.8 × 113.2 × 65 mm. Optical axis at Z = 40 mm above the outside of the floor.

## V8.7 changes: tray removed

- The tray and its four posts were removed. The breadboard's self-adhesive back is stuck directly on top of the
  battery holder; breadboard underside height = floor 3 mm + `battery_h`.
- `battery_h` = 22 mm. This value was not measured, but it sets the height of the breadboard, the Nano and the USB
  socket; if a different battery holder is used, measure it, enter its height and re-export `base`.
- The Nano and USB models move down 6.5 mm, which matches the manual 7 mm drop of the USB opening in V8.5, so
  `usb_open_drop` is back to 0. Opening centre Z = 40.6 mm (0.5 mm higher than V8.6), with 2 mm clearance all round.
- The battery holder has 5 mm high locating ribs on all four sides (the rear one is new), so it cannot slide.
- The breadboard is 85 mm long and the battery holder 70 mm, so the breadboard overhangs the battery by about
  14 mm at the front; the USB end is nearer the front wall.
- Four parts: `base`, `lid`, `cap`, `lcd_bracket`.

## V8.6 changes: flat top

Outside size unchanged (122.8 × 113.2 × 65 mm); both compartments the same height under one flat lid.

- The whole optical path (tunnel, LED, sensor, cuvette holder) is raised 20 mm (`optics_lift = 20`) on a hollow
  ribbed pedestal: frame and ribs 2.4 mm thick, 2 × 4 closed cells, longest bridge about 19 mm.
- The cuvette holder top is at Z = 65 mm, flush with the top of the lid; the cap still stands 8.2 mm proud. The
  optical axis is now at Z = 40 mm.
- Both compartments have 62 mm walls; `lid_left` and `lid_right` were merged into `lid.stl`, exported turned over
  to print top face down. All four lid screws are No. 2 × 6.5 mm.
- The LED screwdriver holes in the front wall moved up with the optics, to Z = 32.5 / 47.5 mm.
- The cable pass-through in the partition is centred on the optical axis (Z 34–46 mm), so the LED and sensor
  wires pass straight through.
- The front edge of the battery-switch opening in the floor moved to the front face of the battery holder
  (Y = 18.7 mm); the opening is now 24 × 22.5 mm, and the narrow 6 mm slot in front of the locating rib is closed.

## V8.5 changes: compact shell (history)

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

# Enclosure V8.7 (raised optics, flat lid, no tray)

This is the printed version.

Source: `spectrophotometer_v1.scad` (OpenSCAD). Set `part` to `base`, `lid`, `cap` or `lcd_bracket` and export
each part as STL; the four STL files in this folder are the ones that were printed. `lid.stl` is already turned
over, so it prints top face down. `exploded`, `assembled` and `layout` give the preview renders (`render_*.png`).
`assembly_exploded.scad` draws the labelled exploded view with all screws (`render_exploded_full.png`), and
`assembly_steps.scad` draws the assembly steps (`step_1.png` to `step_5.png`) used in the report appendix.

**Printing:** black PLA, 0.2 mm layers, no supports, the printer's default infill (printed on a Bambu Lab printer).
The black walls enclose the whole optical path, so no tape is needed.
**Fasteners:** 8 × No. 2 × 6.5 mm self-tapping screws: 4 lid corner posts, 2 LCD bracket (driven up into the two
posts under the lid), 2 LED module (driven through the front-wall holes).
**Cuvette:** 12 × 12 × 45 mm PMMA, 10 mm path (Kartell 0196100).
**Outside size:** 122.8 × 113.2 × 65 mm. Optical axis at Z = 40 mm above the outside of the floor.

## Design notes

- The whole optical path is raised 20 mm (`optics_lift = 20`) on a hollow ribbed pedestal, so both compartments share
  one flat lid. The cuvette holder is flush with the lid (Z = 65 mm) and the cap stands 8.2 mm proud.
- The breadboard's self-adhesive back is stuck on top of the battery holder. Its height is floor 3 mm + `battery_h`.
  `battery_h` = 22 mm was not measured, and it sets the height of the Nano and the USB socket: for a different battery
  holder, measure it, enter its height and re-export `base`.
- The battery holder sits between 5 mm ribs with its switch facing down over the 24 × 22.5 mm opening in the floor.
- The LED screws are reached through two holes in the front wall, at Z = 32.5 and 47.5 mm.
- Clearances: sensor slot 2.0 mm, cuvette slot 12.6 mm, cap 0.3 mm in total.
- Wiring space: about 10 mm above the breadboard and 8 mm behind the LCD header. Route the wires to the sides and do
  not press on the headers.

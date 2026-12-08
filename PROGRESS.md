# Progress

Written for whoever picks this up next, with no memory of the session that produced it.

## What this is

A Wi-Fi survey car, and a page about it. The car does not exist yet: it is a design, a parts list and a build plan. The page is being rebuilt as a scroll-driven 3D film of the car coming apart and going back together.

The current live page is a placeholder that gets replaced, not extended. The repo and the URL stay: https://ahmedsobhy28.github.io/wifi-survey-car/

## The direction, as he described it

1. Landing: the project name and what it does, nothing competing.
2. Scroll: the finished car appears.
3. Scroll: the car comes apart, piece by piece, until only the ESP32 board is left.
4. An arrow comes out of the board, the board turns in 3D, and the arrow points at what the board does.
5. Scroll: the components arrive in build order, one per step, down to the wheels.
6. Then how it works, then other uses.
7. A parts-list download and a PDF explaining how to build the project.
8. It ends on the car.

Everything is real 3D geometry with materials, rendered in Blender. No photo cut-outs, no textured planes. He rejected the cut-out version explicitly.

## Environment

- Blender 4.2.1 LTS, downloaded and extracted to `/downloads/blender/blender-4.2.1-linux-x64/`. If it is missing, re-download `https://download.blender.org/release/Blender4.2/blender-4.2.1-linux-x64.tar.xz` and extract it there.
- Headless Cycles on CPU. Two cores. No display needed.
- Run a scene: `/downloads/blender/blender-4.2.1-linux-x64/blender -b -P 3d/scene/board.py -- <out.png> <width> <samples>`

### Measured render times (2 cores, CPU, denoised)

| Scene | Resolution | Samples | Time |
| --- | --- | --- | --- |
| ESP32 board, ~80 objects | 1024x576 | 40 | 35 s |
| ESP32 board, ~80 objects | 1280x720 | 48 | 62 s |

Budget roughly 60 to 90 seconds a frame at 1280x720 with real geometry. A 48-frame sequence is therefore about an hour of render, which fits in one session.

## What exists

- `3d/scene/board.py` - builds the ESP32-WROOM-32 DevKit board from primitives, sets materials, camera, three lights, and saves `3d/lib/esp32-board.blend`. Real dimensions: 51 x 25.5 x 1.6 mm board, 18 x 25.5 mm module, 2.54 mm pin pitch, 2x15 headers, micro-USB, two tactile buttons, four SMD parts, silkscreen.
- `3d/lib/esp32-board.blend` - the saved model, opens standalone.
- `3d/renders/board-03.png` - the current look: dark FR4, gold plating, black headers, brushed steel shield can.
- `3d/renders/board-01-first-pass.png` - kept only to show what went wrong first: the lights were ten times too hot and every material read as white plastic.

## Where the ESP32 board stands (honest)

Not passing the gate yet. The parent's gate is: render at 1:1 and it should survive a second look as a photograph. At 1200 px it still reads as a good render, not a photograph. What is in now: 51 x 25.5 x 1.6 mm PCB, castellated module edges, 30 square gold posts with chamfered tips and solder fillets, a brushed nickel shield can with laser-etched text, micro-USB with shell, mouth and tongue, buttons, five passives with tinned ends, vias, gold pads, silkscreen.

What is missing for the gate:
- ~~The shield's etching may be mirrored~~ - fixed: the text objects are mirrored on X, the etch reads correctly now. The silkscreen `label()` uses the unmirrored version, which is why one was right and one was wrong.
- ~~Nickel shared with the USB shell~~ - fixed, the USB has its own metal material. The brushed grain on the can is still too coarse: it reads hammered, not brushed. Needs a directional, much finer bump.
- No copper traces under the mask, no solder-mask texture, no micro-scratches, no dust. Everything is too clean and too uniform.
- The board is far sparser than the real one: the reference has ~40 visible passives and silkscreen on every pin. Ours has 5 passives and 5 labels.
- The board is cropped at the left edge; the framing needs another pass.

Comparison sheet: `3d/renders/board-compare.png`, the real part above the model.

## Verified

- Blender installs and renders headless on this box.
- The board geometry builds and renders in 62 s at 1280x720/48 samples.
- Materials read correctly at the exposure now in the script (AgX Base Contrast, exposure -0.4, key 2.2 W at 0.2 m).

## Broken or not right yet

- The shield can still blows out white on its top face at this key angle. It needs either a softer key or a rougher steel.
- The USB connector reads as a pale block; the real part has a dark inner tongue that is not modelled.
- No silkscreen beyond three labels, no copper traces, no vias, no solder fillets on the pins. At the distances the page will show it, that is probably fine; at macro it is not.
- The board has no underside.

## Components

| Component | Script | Blend | Render | State |
| --- | --- | --- | --- | --- |
| ESP32 DevKit board | 3d/scene/board.py | 3d/lib/esp32-board-hi.blend | 3d/renders/board-current.png | two passes in, ~60% to the gate |
| L298N module | 3d/scene/l298n.py | 3d/lib/l298n.blend | 3d/renders/l298n-current.png | blockout, one pass |

### L298N blockout - known gaps

- Terminal blocks are boxes with flat brass discs. Real ones have a wire clamp behind the screw and a square window in the face.
- The eight rectifier diodes are modelled but hidden behind the terminals from this camera; they need placing where they read.
- The capacitors are plain cylinders; the real ones have a printed sleeve and a scored vent cross on the top.
- Silkscreen orientation is wrong here (mirrored). The mirror on X in `label()` is right for the board's etch and wrong for this scene: check the text per scene against the camera, do not copy the flag.
- No copper, no solder fillets, no castellations on the module, no micro-texture on the red mask.

## The CC0 asset route (2026-12-08)

The Innerscene 3D Parts Library publishes CC0 GLB models of most of this parts list, modelled at real-world scale in metres. Downloaded into `3d/assets/`. Measured on import:

| Asset | Objects | Triangles | Size (mm) |
| --- | --- | --- | --- |
| ESP32 DevKit board | 147 | 12,744 | 51.5 x 28.3 x 10.5 |
| L298N module | 54 | 4,562 | 43.0 x 43.0 x 24.6 |
| TT yellow gear motor | 10 | 1,228 | 68.9 x 41.5 x 20.0 |
| Ultrasonic module | 43 | 7,060 | 45.2 x 20.2 x 22.1 |
| 2WD robot car kit | 21 | 3,168 | 190.0 x 210.3 x 71.0 |
| Jumper wire bundle | 50 | 22,540 | 216.8 x 31.2 x 2.5 |

Verdict so far: geometry and silkscreen are better than the hand-built versions (the ESP32 carries a 2K silkscreen texture and 30 individual GPIO pads, pins and insulators; the L298N has the real terminal clamps and printed labels). The materials are flat and the metals read wrong without a proper environment, so the plan is: import the CC0 geometry, keep our own material set, spend the time on surface response, the scene and the disassembly.

`3d/scene/glbcheck.py` renders any GLB on the standard rig for judging; `3d/scene/glbstats.py` prints objects, triangles, dimensions and material names.

## Material rig (2026-12-08, in progress)

`3d/scene/matlib.py` is the shared look for every component: HDRI world (set `ENV_HDR=<path>`), four area cards, one camera framing rule, and `tune_materials()` which keeps each asset's base colour and texture but sets roughness, metallic, anisotropy and a noise bump on top.

Six frames on the L298N so far (`3d/renders/env-l298n-current.png` is the newest). What was ruled out:
- Exposure was blown; fixed with the HDRI, Filmic and -0.5 EV.
- Suspected alpha or transmission from the glTF extensions; unlinked and forced opaque, no change, so that was not it.
- Suspected roughness/metallic driven by the packed glTF texture; unlinked both sockets before setting values, still no visible change.

The honest reading of the identical frames: the metal does not look like plastic because the assets are wrong, it looks that way because the environment is a soft, evenly lit grey studio, so a polished metal reflects grey and reads as flat. The next test is a contrasty environment, a dark surround with three or four bright strip cards, so the fins pick up dark and bright bands. If that still does not change the image, the tuning is not landing at all and the check is to print the resolved roughness and metallic per material in the render log before rendering.

Not started: the kit adaptation (black acrylic, yellow wheels, 18650 holder in place of the AA box), FreeCAD for the STEP parts, any scratch or dust work.

## The palette was the problem (2026-12-08, latest)

The three earlier tests changed nothing because the tuning was landing and the values were already close to what I set (metallic 0.85 vs 1.0, roughness 0.24 vs 0.32). What was wrong was the colour. Every material in the GLB has its base colour driven by a baked swatch texture, and the asset's palette is a pale toy palette: white heatsink, pale green board, cyan terminals.

Checked and ruled out: vertex colours. None of the 54 meshes carries a colour attribute.

The reference photograph settles the real colours, measured with PIL on the original: red solder mask #8d111c, near-black anodised heatsink #1a1a1c, blue nylon terminals #0e529c in the lit areas, near-black IC body #212631, white silkscreen. Note the real module in the photo is the red HW-095, not the green board the asset ships as, and the terminals are blue, not navy or black.

`matlib.py` now has `author_palette()` (explicit base colour, roughness, metallic, anisotropy, bump per material, keyed by asset) and `repaint_silkscreen()`, which keeps the baked board artwork as a mask and repaints it: bright pixels become white ink, everything else becomes the mask colour. That is how the green board became red while keeping its labels.

Current frame: 3d/renders/l298n-palette-current.png, comparison sheet next to it.

Still wrong on this part, in order of how much it costs:
1. The asset has only two terminal blocks (both 2-pin). The real board has four: 2-pin and 3-pin on each side. Geometry gap, not a material one.
2. No rectifier diodes. The real board has eight M7 diodes with silver bands, four down each side.
3. No sleeve printing on the capacitors (220 35V VT), no HW-095 marking, no 6-pin header along the bottom edge.
4. The render is still overlit and flat; the red reads lighter than the photograph. Light energy and exposure need work before any surface detail matters.

## L298N closed for now (2026-12-08)

`3d/scene/l298n_build.py` imports the CC0 module, deletes the asset's two terminal blocks, and adds what the real board has: four KF301-style blocks (2-pin and 3-pin on each side), eight M7 diodes with nickel bands, a 6-pin programming header, and a generated sleeve print for the capacitors (`lib/sleeve.png`, white ink mixed over the black sleeve). Palette from the photograph, silkscreen repainted as a mask. Render 3d/renders/l298n-current.png, comparison 3d/renders/l298n-compare.png.

Honest verdict: the layout, the palette and the parts now match the reference. It does not pass the gate at 1:1. The terminal blocks read as smooth plastic boxes because the wire windows and screw wells are modelled but too shallow to catch light; the eight diodes are in the geometry but sit under the heatsink overhang from this camera, so they do nothing for the silhouette; the surfaces are still uniformly clean. Parked here on the parent's instruction to stop polishing one board. Revisit only if the assembly scene shows this part up close.

Next: the remaining parts, each with a reference-versus-render comparison.

## L298N rebuilt from scratch (2026-12-08, latest)

The library asset was the wrong variant and could not be fixed by painting it: oversized heatsink, two terminal blocks, no chip in the silhouette. `3d/scene/l298n_hw095.py` now builds the board from nothing at real dimensions, 43 x 43 x 1.6 mm:

- PCB with four mounting holes and tinned rings.
- Heatsink: 21 x 20 mm base plate, five thin folded fins 13.5 mm tall, central clamp screw with a slot.
- L298N in a Multiwatt15 package clamped under the heatsink, 19 x 14 mm body, metal tab, fifteen pins with feet.
- Four KF301-style terminal blocks (2-pin and 3-pin per side), wire windows facing the board edge, brass slotted heads sunk in dark wells.
- Eight M7 diodes in two columns flanking the heatsink, black bodies with nickel bands.
- Two 220 uF electrolytics with generated sleeve print.
- 6-pin programming header, six passives.
- Silkscreen as real text geometry: ENA ENB IN1 IN2 IN3 IN4, HW-095, L298N, +12V GND +5V, MOTOR A, MOTOR B.

Verdict against the user's 100% gate: much closer, still not passing. Side by side in 3d/renders/l298n-compare.png. Still wrong, in order: the fins are too tall and too deep so the heatsink reads taller than the photograph; the chip reads as a flat slab rather than a moulded package with a stepped tab; the terminal block screws sit proud of the face instead of truly sunk; the block bodies have no visible wire window from this angle; the silkscreen text collides with the second capacitor; and the whole thing is still too clean, with no solder fillets, flux or wear.

## Next

1. L298N module, then the TT gear motor, the wheel, the chassis plate, the 18650 cell and holder, the MPU6050, the HC-SR04, the jumper wires. One file per component in `3d/scene/`, one `.blend` in `3d/lib/`, one render in `3d/renders/`.
2. The assembly scene: all components in the car's layout, on a shared ground and light rig.
3. The progressive disassembly: one component leaving per scroll step, ending on the board alone.
4. Only then the page rebuild, the parts-list download and the PDF.

## Rules that came from him

- Real 3D geometry and realistic materials. Not photo cut-outs.
- No invented materials: FR4, gold, steel, rubber, plastic, copper.
- Report per component as it lands, with a render.
- The photograph audit of the old page is moot now; the old eight photographs stay in `photos/` only as reference for proportion and colour.

## L298N pass 2 (HW-095) - geometry restructured, still short of the photo
- Heatsink rebuilt as a finned block standing at the back edge (32 x 8 mm, 11 fins 16.5 mm tall) with the
  chip bolted to its front face, as on the real module.
- Multiwatt15: body stands 4.5 mm off the board on 15 legs with bent feet and solder fillets; bright metal
  tab reduced to the thin edge that shows above the body.
- Terminal blocks smaller (7.2 mm per group), screw wells and wire windows cut with booleans.
- Mask darkened to #660d13, roughness raised; black plastic specular tamed so the chip and caps read black.
- Capacitors: matte aluminium tops with a vent cross, sleeve print stacked and rotated to read vertically.
- Remaining gap: part density. The reference board carries two rows of SMD diodes, a mid-board L298N chip,
  a 2-pin header, SMD resistors and several prints that are not modelled yet; the heatsink base plate and
  the terminal screw recesses still read flatter than the photo.
- Density pass: second L298N package mid-board with leads and band, 2-pin header, SMD resistors, diode rows
  moved inboard so they read on both edges.
- Camera matched to the reference: elev 1.42, dist 3.25x, lens 85, whole board in frame with even margin.
- Still not a pass: lower half of the board too empty, diode packages too small and grey, terminal blocks have
  no screw recesses, print density thin.

## HC-SR04, first pass (new owner task: L298N handed off)
- Built from scratch at 45 x 20 x 1.6 mm with two 16 mm cans, 4-pin header, crystal, IC, prints.
- First render is poor: the cans read white instead of turned aluminium, the mesh face is a flat grey disc,
  the mask is too pale, and the camera sits too far and from the wrong side. Fix those before judging.

## HC-SR04 ultrasonic module - in progress (not passing)
- `3d/scene/hcsr04_hw.py`: rebuilt from scratch at datasheet dimensions - PCB 45 x 20 x 1.6 mm,
  two 16 mm transducers 11.6 mm tall with a 14 mm dark mesh face and a rim ring, 4-pin header,
  crystal, small IC, silkscreen (HC-SR04, T, R, VCC GND, trig echo). Square 420/900 px output.
- Camera solved for the reference framing (elev 0.095, side 0.62, front -0.70, lens 85).
- OPEN DEFECT: the near transducer renders a large flat black panel over part of its front face.
  Narrowed down by experiment, not fixed yet:
    * not the mesh disc or the rim ring (both removed, defect identical)
    * not a shadow: identical with all area cards off and a uniform world at 1.6
    * not the material: a pure emission can renders flat and clean, so the surface is there
    * the mesh is closed (0 boundary edges), one material, no modifiers, normals recalculated
    * a material-ID pass confirms the black pixel belongs to `turned_alu` (the can itself)
  Also ruled out since: degenerate/zero-area faces (min area 6.1e-6 m2, none tiny), flipped normals
  (0 inward-facing polys), the cap ngon (TRIFAN caps: identical), a hand-built closed cylinder
  (from_pydata with triangle-fan caps: identical), the Nishita sky world (replaced with a plain
  even studio world: identical), the material (diffuse white: identical), all area cards off
  (identical). A material-ID pass at the same framing confirms the black pixels are turned_alu.
  SOLVED at 20:04 - see the note below.
  PARKED on instruction (19:50) so the eight-part critical path keeps moving; TT motor and wheel next.
  `3d/renders/hcsr04-wip-02.png` is the state at parking.
- `3d/renders/hcsr04-wip-01.png`: the current state, defect visible on the right transducer.

## TT gear motor + 65 mm wheel - first pass (not at the bar)
- `3d/scene/motor_hw.py`: built from scratch at real dimensions. Gearbox 36 across x 46 long x 18 thick,
  motor can D20 x 24 behind it, mounting lugs to 41.5 overall with 2 x D3 holes, output shaft D5.4 with
  two flats 3.7 mm apart, 10 mm long, wheel D65 x 26 with a yellow 5-hole rim, dished hub, black tyre
  and 24 tread blocks. Shaft axis +Y, wheel hub bottoms on the shaft at y = 18 mm.
- `3d/renders/motor-gate-01.png`: side by side with the only reference that exists (redbot.jpg).
- Honest gaps against that photo: the real rim has five wide CURVED slots, this has five round holes;
  the real tyre is a chunky chevron tread with a smooth sidewall, this is finer rectangular blocks;
  the gearbox needs its cast ribs and case screws reading, and its face is hidden behind the wheel at
  this camera. This part has no clean product shot, so the detail is inferred - a compromise, not parity.

### HC-SR04 render defect: solved, it was the camera
The black wedge was never geometry. A clean .blend with two plain cylinders and the same rig reproduced it
exactly, so the part's mesh was never the problem. Cause: at 5 degrees of elevation the camera looks straight
into the 6 mm slot between two 11.6 mm tall cans. That slot is a genuine light trap - every ray reaching it
grazes, so Cycles renders it at zero, while EEVEE's ambient approximation fills it. Rendering in EEVEE made
the black vanish, which is what pointed at the renderer rather than the mesh.
Fix: camera raised to 24 degrees of elevation, which is also how the reference product shot is framed.
Near-black pixels in the frame: 0. `3d/renders/hcsr04-gate-03.png` is the comparison.
Remaining gaps on this part, honestly: the transducer mesh face should read as a big dark circle and currently
reads as chrome; the silkscreen text is modelled but not showing at this exposure; the board red is a touch
bright against the photo.

Update 20:08 - the transducer mesh face now reads correctly: dark disc recessed inside the chrome rim,
specular cut to 0.06 so the card stops sheening off it. `3d/renders/hcsr04-gate-04.png`.
Still open on this part: no perforation pattern in the mesh (needs a hex texture, as the board agent did for
the photo bake), the silkscreen does not show at this exposure, the board red is a touch bright.

## ESP32 DevKit V1 (30-pin) - first pass, in progress
- `3d/scene/esp32_hw.py`: built from scratch at real dimensions. PCB 51.5 x 25.5 x 1.6 mm with four
  D3.2 mounting holes, ESP32-WROOM-32 module 25.5 x 18 x 3.0 with a 19.5 mm shield can and the gold
  meander antenna, micro-USB 9 x 7.5 x 3.2 at the short edge, EN and BOOT tact switches, CH340 with legs,
  regulator, passives, two 15-pin header rows at 2.54 mm pitch, pin labels in silkscreen.
- `3d/renders/esp32-wip-01.png`: current state. Known bad: the header pins stand 11 mm proud, which is too
  tall, the board reads dark grey rather than black, and the camera is further out than the reference.
- Trap for later: `ml.bounds` reads stale object dimensions unless `bpy.context.view_layer.update()` runs
  after the build. Without it one beveled cube reports 1 m and the camera framing collapses.

Update 20:11 - ESP32 second pass: header pins cut to 6 mm above the plastic with a 3 mm stub below the board,
board darkened to #0b0b0e, camera moved in. `3d/renders/esp32-wip-02.png`. Still open: the pin plastic reads as
one long bar instead of 15 separate bodies, the module shield is a plain slab with no etching, the silkscreen
pin labels do not show.

Update 20:13 - 18650 holder, first pass. `3d/scene/battery_hw.py` builds a 4-cell flat holder at real size:
case 78 x 77.5 x 21.8 mm, 1.2 mm ABS walls, 2.2 mm floor, four bays at 19.4 mm pitch with divider ribs,
flat + contact plate with a nipple at one end, coil spring at the other, "18650 / 3.7V / x4" moulded into the
floor, four corner tabs. Render `3d/renders/battery-wip-01.png`.
Open: the springs read a bit coarse, the moulded text sits in one channel instead of all four, no screw holes
in the corner tabs, and the cells themselves are not modelled (the bay is empty).

Update 20:14 - TT motor + wheel second pass. `3d/renders/motor-02.png` supersedes motor-01: the five curved
slots in the yellow rim are now cut as arcs (three overlapping bores per slot) instead of round holes, and the
tyre tread blocks are chunkier and stand proud of the carcass so the silhouette reads as a rubber tyre on a
yellow rim rather than a disc. Still open: the gearbox is a plain box with one rib (real ones are stepped and
ribbed), the tread is straight blocks rather than chevron.

Update 20:34 - TT motor + wheel REBUILT from a proper product reference, not the kit photo.
References saved in `3d/ref/wheel/` with URLs and what each is for. `3d/scene/motor_hw.py` is a
from-scratch rebuild: 65 x 26 mm wheel, 51.6 mm yellow rim with 5 tapered spokes and 5 open
windows, hub boss with a D bore and a raised ring, 7 mm rubber sleeve with 30 staggered lugs,
44 x 36 x 22 mm gearbox with a rounded nose, spine rib and two mounting holes, motor can offset
below the gearbox axis with a black end cap and terminals, double shaft with flats.
Renders: `3d/renders/motor-03.png` (3/4, matching the reference camera), `motor-03-face.png`
(face-on against the face-on reference), `motor-03-vs-ref.png` (side-by-side sheet).
Known gaps vs the reference: rim lip ring is narrower than the part, spokes are straight bars
rather than slightly curved blades, hub is smaller than the part, tread lugs are blockier than
the part's chevron, and the render is grey where the reference is bright white (view transform,
not material).

Update 20:40 - wheel pass 4 (`3d/renders/motor-04*.png`): view transform Standard to match the white reference, spokes are now curved swept blades, rim lip wider, hub resized, tread is paired chevron lugs. Still short: the spokes read thin and fan-like where the part has chunky flat star arms with a raised hub ring; the tread lugs are blockier than the moulded tread; the motor can has no clear end cap shell. Chassis: `chassis_hw.py` is a WIP placeholder only, references in 3d/ref/chassis/ (not good enough, see README).

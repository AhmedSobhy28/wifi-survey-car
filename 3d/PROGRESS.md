- chassis-02: plates rebuilt from SparkFun Shadow Chassis plate photo (cutouts, slots, corner clips traced). Scale assumed 120 mm plate width (SparkFun gives 196x126x44 overall; plate ratio in photo is 1.22, so overall dims not matched). Missing: motor mounts, struts' real shape, encoder/line-follower mounts, snap-on controller mounts, textured surface.
- chassis-04: scaled to SparkFun 196x126 box; plates swapped (plate B with motor slots and hub holes is the TOP deck). Compared with product shot at an approximate camera (not solved). Plates look too long vs product (photo suggests plate ~1.3 ratio) and the plate gap is too tall (real looks ~25-28 mm). 196 mm may include the nub caster / motor mounts overhang.

## QUEUE (Main, 9:00 PM)
1. Chassis: fit plate length to product shot, gap about 25-28 mm, solve camera (solvePnP), curved side struts with hub-hole discs, ABS sparkle, then servo window/slots.
2. Clean references (SparkFun/Adafruit white-background): ESP32 devkit, HC-SR04, 18650 holder. Solve camera for each, re-render, save in 3d/ref/<part>/ with URL + purpose. No "datasheet" claims unless a datasheet is opened and named; say "measured from photo" otherwise.
3. Wheel: tread is discrete angled lugs in two staggered rows with gaps (not a ribbon): model one lug and repeat. Arms: wedge, wide at rim, step at the rim; raised hub boss with lip; dark recess between arms and tyre; count arms vs ref (5). Gearbox: rounded nose, two pin bosses, clear end cap over the can showing the metal can (last).
- Added (Main 9:02): after chassis, quick honest passes for MPU6050 (blue board, chip, header pins), 2x 18650 cells (wrapped cylinders), rocker switch; leave out any that needs a proper reference and say bill-only. Holder: battery-wip-01.png is the only render. Chassis shape decision (RedBot vs Circuits black two-deck) is pending with the user, do not lock RedBot-only dimensions.
- Main 9:23: chassis stays RedBot shape, model fully incl. RedBot-only mounts. Encoder motors approved: do NOT model motor rear end until Main confirms the exact part. Wheel unchanged. Order: chassis, 3 clean-reference passes, wheel, motor rear end last.
- Main 9:28: encoder motor confirmed. Model: TT 1:48 gearbox + rear shaft, 26 mm white encoder disc with 20 radial slots + hub, 4-pin IR slotted sensor board (two IR emitter/receiver pairs straddling disc edge). Model from Makers Electronics product shots (Main's parts agent has the SKU; ask Main for URLs), save refs in 3d/ref/encoder/. Report honestly: does disc+sensor clear the top deck in assembly, can sensor be placed without a bracket (glued). After chassis.
- Main 9:31 PRIORITY: chassis must hold up tonight (say early if not). Then ASSEMBLY next, ahead of all polish: assemble with existing parts + placeholders, hand to page agent, then replace placeholders one at a time.
- assembly-01 (10:10): 3d/scene/assembly.py + assembly_lib.py; GLB 3d/glb/assembly-01.glb (10.3 MB, over budget, needs decimation/texture-free export). Placements driven by PARAMS. Placeholders: cells, buck, BMS, caster. Known: motor cans nearly touch at centre, motor rear ends no encoder yet, chassis weak, top-deck holes under L298N not aligned to real mount holes.
- chassis-05 (10:12): plate length 161 (ratio from photo), gap 30, side struts with hub-hole discs (front) and motor-arc plates (rear). Order from Main: struts, length/gap (done), camera solve, motor mounts, sparkle. GLB must go under 6 MB: decimate L298N, lugs to normal map.
- chassis-06 (10:14): four 22-26 mm pillars (front pair with hub ring at x=+58, rear at x=-18), sides open. Pillars stick out ~5 mm past the plate edge (too proud, real ones are closer). Snap-on top mounts not modelled yet. GLB decimate 0.4 only got 10.3->9.4 MB: size is not polys (check embedded textures/materials). DEC env var in assembly.py.
- chassis-07 (10:16): plates 3.0 mm with 1-segment chamfer, pillars tucked 3 mm inside plate edge, camera elev 0.95 (not solved). GLB: no images embedded (verified); 258k verts. Decimate 0.2 + Draco = 2.1 MB (3d/glb/assembly-02-draco.glb, needs DRACOLoader on the page); without Draco 8.8 MB.
- chassis-10 (10:19): ABS bump texture (scale 900, bump 1.0, dist 1.5mm, spec level .25), key sun upper-left (2.2), pillars tucked 7 mm in and front pair moved to x=42 (inside outline). Sparkle is still faint, top and sides still similar value. TODO GLB: merge by material + weld before decimate; avoid Draco if possible.
- chassis-12 (10:21): white world, Standard view transform, two low side fill lights into the gap, spec level .12. Interior now lit; glints layer not done.
- GLB (10:25): merge by material (864 -> 58 meshes), weld 2e-6, decimate 0.3 -> 5.0 MB, no Draco: 3d/glb/assembly-03.glb. Command: DEC=0.3 blender -b -P assembly.py -- none 100 1 out.glb. Checked render of decimated: wheel lugs, hub, L298N OK. Next: snap-on mounts, encoder parts, glints.
- assembly-parts.glb (10:33): named nodes under identity root: chassis, wheel_l, wheel_r, motor_l, motor_r, board (L298N), esp32, hcsr04, battery_holder, cells, buck, bms, caster. Y-up (Blender exporter). DEC=0.4 per-group ratios. ~5.4 MB. Boards moved fully onto deck (top view assembly-12-top.png).
- motor+encoder rebuild (11:00): the motor was 90 deg out. The can is PERPENDICULAR to the axle, in line with the gearbox's long axis; I had it in line with the axle, making the motor 70 mm long along the wheel axis. Fixed from the dimensioned drawing on the Makers product page (3d/ref/encoder/motor_dual_4.jpg): gearbox 18.8 thick along the axle, 22.5 wide, 64.2 overall, shafts 7.9 (wheel) / 9.8 (rear), boss 7.2x3.6. Wheel track 86 -> 81 so the gearbox sits inside the plate edge and the shaft reaches the hub. Right motor is the same part turned 180 deg about its own axle (rotx param on group()) so both cans point forward.
- encoder (11:00): 26 mm 20-slot disc on the rear shaft + 4-pin board with two towers. Placed by board coords (u along the length from the rim, v across, w through thickness) at a 16 deg down tilt; do NOT set matrix_world on parts before parenting, it applies twice. Verified: disc z 19.6..45.6 (1.1 mm above the bottom plate, 2.9 mm below the deck); sensor board z 19.9..38.4 left, 26.8..45.3 right; board edge 1.35 mm clear of the can. No bracket exists in the parts list: the sensor must be glued to the motor's rear face.
- mounts (11:02): snap-on clips on the top deck for board/esp32/buck/bms, two per board, one shared material, node "mounts". My own design, not measured from the RedBot C/D/G/H parts (kit photo gives shape only).
- HC-SR04: PCB blue (#12406e) instead of red, moved inboard x 62 -> 50 (footprint 28..72, inside the front edge at 80.5). No bracket yet.
- ESP32: PCB lifted to #22242a, roughness 0.30, so it separates from the black deck.
- assembly-parts.glb (11:03): 5.59 MB, 83 meshes, 18 nodes under identity root incl. mounts, encoder_disc_l/r, encoder_sensor_l/r. Commit 4a5eb2a.
- mounts+bracket (11:15): clips are placed from each board's measured footprint (rect_of), 2 mm plates / 9 mm wide, one shared "mount_acrylic" material, node "mounts". Buck moved to (-45,40) and BMS to (-45,-40) so neither overhangs the plate's cut corners. HC-SR04 two-part bracket (cheek + arm + tab + foot each side) sits on the module's mounting holes, inside the "mounts" node so the 18 node names stay stable.
- encoder sensors matched (11:15): the right motor is the left one turned 180 deg about its axle, which carried the glued sensor 7 mm higher. Fixed in the part, not by nudging: the board is now level (ang=0) and the two towers straddle the board symmetrically in height, so the flip moves nothing. Both boards: z 28.1..37.1, centre 32.6 (axle height). Disc 19.6..45.6 unchanged. One honest departure: the real module's towers stand on one face of the PCB.
- assembly-parts.glb (11:15): 5.59 MB, 18 nodes under identity root. Commit d8a0d8c. Hero: 3d/renders/assembly-14-hero.png.
- NEXT: wheel tread pass (Main: still reads faceted, largest surface), motor end cap (clear cap over the can), MPU6050 and rocker switch (both in the parts list, but no reference photo saved yet for either - source a proper product shot first), then the glints pass at the very end, then the chassis comparison pair for the PDF.

## 23:30 — wheel outline, motor end cap, export rebalance

**Wheel radial segments.** The hub, hub ring and both rim lips were the last faceted
outline on the model. Raised: hub 64 -> 160, hub_ring 64 -> 160, lip_out/lip_in 96 -> 192,
shoulder rings 96 -> 144, tyre carcass 128 -> 160. Wheels now export undecimated
(ratio 1.0) so the decimator cannot flatten those circles again.

**Motor end cap** (`motor_hw.py`): translucent frosted cap over the can end, as in
`3d/ref/encoder/motor_dual_1.jpg`. New material `mk_clear` sets Principled alpha 0.42,
blend BLEND, IOR 1.46; the brushed metal can end and the black terminal block read
through it. Terminals rebuilt as a black block inside the cap plus two tin pins poking
out, instead of two floating cubes. GLB exports the cap as alphaMode BLEND.

**Export rebalance** (budget: stay under 6 MB without Draco):
wheel_l/r 1.0, board 0.10, chassis 0.12, mounts 0.15, battery_holder 0.20,
hcsr04 0.25, esp32 0.25, motor_l/r 0.40, everything else 0.30.
Result 5.33 MB / 96,917 triangles, leaving ~0.6 MB for the MPU6050 and the switch.

Note for anyone running the exporter: decimation only happens when `DEC` is set below 1
on the command line (`DEC=0.4 blender -b -P assembly.py -- ...`). Without it the ratios
in `DECR` are ignored and the GLB comes out at 10.5 MB.

## 23:43 — MPU6050 and rocker switch, 20 nodes, 5.43 MB

- `mpu6050_hw.py`: GY-521 at 21 x 16 x 1.6 mm, blue PCB, 1x8 header at 2.54 pitch with
  gold pins, MPU-6050 QFN 4x4x0.9, 662K SOT-23, two 472 resistors, 106A tantalum, LED,
  two 3 mm holes. Reference: 3d/ref/mpu6050/ (ElectroHub page for the exact part).
- `switch_hw.py`: KCD1-11 rocker, bezel 14 x 9 x 1.4 with the rocker opening cut through,
  crowned rocker tilted 7 deg, body 13.2 x 8.2 x 11 dropping through the panel, two pins.
  Reference: 3d/ref/switch/ (Makers page: body 14 x 9, cut-out 13.5 x 8.5).
- Placement on the deck is my choice, not from the parts list: mpu6050 at (6, -58),
  switch at (-62, 0). The page says so next to the mounts caveat.
- GLB now 20 nodes under root, 5.43 MB, no Draco.

## 23:52 — switch bezel made the deck's black

The switch read light grey in the assembly renders. Worked through in this order:
1. Exported GLB: `sw_bezel` base colour 0.001 linear, roughness 0.62; the deck plate's
   `ch_acryl` is 0.001 / 0.55. Same black, so the stored values were never the problem.
2. Second material on the mesh: no. One slot per object, checked in the built scene.
3. Normals / geometry: rendered the switch alone beside a plain cube using its own
   material. Both came out black, so the boolean on the bezel and the bevel are clean.
4. What was left: the switch's own black material has its own roughness/bump, and under
   the assembly's big overhead card it caught the sheen and read grey next to the plate.

Fix: the switch's bezel, rocker and body now use the deck plate's own material
(`ch_acryl`, taken from the chassis part at build time), so the two cannot drift apart
under any lighting. The pins keep their tin. GLB 5.42 MB, still 20 nodes.

## 00:05 — glints verdict, chassis comparison pair

Glints by lighting: tried a tight area light at 7 / 22 / 55 / 200 W and two small bright
cards at 120 and 10 strength. Below ~50 W it is invisible; above that it lifts the black
plate to grey, which is a bad trade when the plate is most of the frame. Nothing committed.
The right lever is material-side (clearcoat or anisotropy on the can, shaft and tin).

Chassis comparison pair: `3d/renders/chassis-compare-2.png` (reference SparkFun Shadow
product photo on the left, the chassis node on the right, camera matched by eye). The
camera in `chassis_hw.py` now takes ELEV / SIDE / FRONT / DIST / LENS from the
environment so the view can be tuned without editing the file.
Known gaps, on the sheet: the reference shows the battery-holder clip and a power-jack
lead that the chassis node does not carry (they are separate parts), the plate texture is
flatter than the real bumpy acrylic, and the camera is matched by eye, not solved.

## 00:16 — material pass: clearcoat on the can/tin/shaft, speckled plate

Clearcoat (KHR_materials_clearcoat) on wh_can 0.55/0.06, wh_tin 0.45/0.10, wh_shaft
0.60/0.04. Plate ch_acryl: noise scale 900 -> 260 at detail 8, bump distance 0.00045,
roughness 0.55 -> 0.46, so the sheen breaks up across the deck.
GLB 5,416,644 bytes, 20 part nodes, names unchanged. No lighting, exposure or framing change.

Verdict: the plate bump reads on the hero; the can still shows a soft sheen rather than a
glint, so the recommendation is to ship without glints. The bump is procedural, so it is in
the PDF render only; the GLB carries flat-ish plate shading.

## State: surface finish differs between the PDF and the page, on purpose

The PDF hero carries the acrylic texture on the deck plate (procedural noise bump in
`ch_acryl`). The live page does not, and that is deliberate, not a bug: glTF cannot carry a
procedural bump, the page model is animated and nobody compares its surface finish against a
photo, and baking a normal map this late would risk the GLB and the page wiring for a
difference only two people would ever see. Do not "fix" it by baking a normal map unless
that call is made again on purpose.

## 01:02 — second-opinion fix list, blocks 1 to 5

1. Hero camera: lens was already 85 mm; the crop came from distance. Moved back from
   2.3 to 3.2 car-lengths, same angle. Whole car in frame. Camera now reads ELEV / SIDE /
   FRONT / DIST / LENS / FOCUS / SIZE from the environment.
2. Green module (the 2S BMS, not the buck): the "white blob" was `bms_strip`, a pale patch
   lying on the PCB face. It is now a thin nickel tab off the end of the board, metallic,
   and the PCB is sunk 0.15 mm into the deck so contact is real and there is no hairline.
   Added two solder pads and a connector. Board colour darkened from #0d6b3c to #0a3f26.
3. Surface character: tyres lost the procedural speckle and went to matte rubber (rough
   0.82), wheel plastic cleaned up, deck keeps the coarse bump and gained a light acrylic
   coat (0.20 / 0.22), mounts are plain matte plastic (rough 0.58 instead of 0.42, which
   was blowing a grey highlight on every clip).
4. L298N screw terminals: the heads were sunk so deep in the wells they disappeared. Now
   1.70 mm heads standing 0.19 mm proud with a proper slot. Verified in a board close-up.
5a. Bottom-edge silkscreen read mirrored because the row was turned a half turn; now reads
   normally from the board's front. Verified.
5b. OPEN. The cap value is off the bare can top (that was the error), but the sleeve print
   was attempted twice and did not appear in the verification render, so it is removed
   rather than left floating. Nothing is printed on the can top now; the sleeve label is
   the remaining piece.
6. HC-SR04 transducers: cans up to 16.4 x 12.4 mm, and the face is now a dark mesh disc
   with two ring grooves behind a bright rim, which is the contrast that makes a transducer
   read. Not yet checked in a close-up.
7. PARTIAL. M3 screws (head + slot) in every mount foot and through the HC-SR04 bracket.
   Still missing: screws through the motor brackets, and standoffs between the plates.
   At hero scale the mount screws read as bright chips rather than fasteners; the steel is
   darkened to #8a8a86 / rough 0.50 but this needs one more look.

## 01:07 — sleeve back, screws smaller and darker

The cap sleeve is a solid dark cylinder again, stopping 0.6 mm short of the can top so the
bare aluminium rim still shows. The hollow-tube version was cut away and the cap rendered as
a bare metal can, which is worse than the misplaced value: it looked like a part with its
skin missing. The "220 35V" print is on the near side of the sleeve now (P() mirrors v, so
the viewer-facing side is v = cv + r; the first two attempts were behind the cap). It reads
as a pale printed mark rather than legible glyphs at close-up range.

Mount screws: heads down to 4.3 mm and darkened to #5e5e5a at rough 0.62, slots 2.6 mm.

Mount-foot screws removed. Judged at hero scale twice: 5.5 mm bright steel and 4.3 mm dark
steel both read as pale chips on the black deck, not as fasteners. They are behind
MOUNT_SCREWS=1 if that call is ever reversed. Only visible hardware now: the screws through
the HC-SR04 bracket.

## 01:18 — the PDF hero

`3d/renders/hero-final.png`, 1000 px at 12 samples. This is the largest single render that
completes inside one command here: 1200/18 and 1300/16 were both cut off by the two-minute
limit, and a four-minute render cannot be backgrounded (detached processes are killed) and
cannot be split into border tiles (a single 1400/40 quarter tile runs about three minutes).
`render_final.sh` holds the full-settings command for a machine with no per-command limit.

The motor cans are not visible in the hero (they sit behind the wheels), so the can crop for
the PDF comes from the clearcoat pass render. A fresh part render of the motor blew out to
white under that part's own lighting and needs a relight before it is used again.

## 01:21 — GLB re-exported from the current model

`3d/glb/assembly-parts.glb`, 5,400,348 bytes, 20 part nodes under `root`, 157 nodes total,
same export settings as before (DEC=0.4, no Draco). This is the first export since 7c3c215,
so it carries every model fix: BMS seating and nickel tab, cap sleeves, terminal screws,
unmirrored silkscreen, HC-SR04 transducers, separated materials, no mount screws.
The page needs a cache-bust, nothing else.

## 02:16 — jumper wires modelled

New part `3d/scene/jumper_hw.py`, node name `jumpers`, placed on the rear deck at
(2, -30) with the leads lying across the deck. Four leads, each solved to exactly 200 mm
along the insulation: a lateral S-bend carries the slack over a 175 mm span with a 12 mm
lift at the middle, so they read as loose leads rather than sticks or a hoop. Muted rainbow
(muted red, orange, yellow, green PVC), a black 1-pin housing at each end and the metal pin
showing.

Materials follow the file's conventions (mk() with the same noise-bump rig, no new lights).
Export DECR 0.55 for this node. GLB now 5,545,068 bytes, 21 part nodes (one more than the
20 before, because this is a new part), 164 nodes total, root at identity.

## 02:18 — final hero with the jumper wires

`3d/renders/hero-final.png`, 1000 px / 12 samples, same settings as the shipped hero, now
with the four leads on the rear deck. This is the file the PDF hero is rebuilt from.

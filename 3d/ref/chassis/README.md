# Chassis references
- digitparts_2wd_sheet.png: maker's sheet, http://blog.digit-parts.com/pdf/2wdrc.pdf. Plate ~4.2 mm acrylic, length ~180 mm, height ~65 mm, M3 hardware. Gives size only, no dimensioned drawing, and it shows a clear round plate, not the user's black clipped one.
- redbot_user_car.jpg: the user's own car (kit photo). Only usable for outline and layer count. NOT a sufficient reference for hole layout. chassis_hw.py is a placeholder built on it, so hole positions are guesses. Need a proper top-down product shot of the black clipped-corner body before the chassis counts.

## UPDATE: confirmed SparkFun RedBot Shadow Chassis (ROB-13301)
- shadow_product.jpg: https://www.sparkfun.com/shadow-chassis.html (13301-Action01.jpg), white background product shot, 3/4 view. Purpose: overall form, plate stack, struts, clipped corners, surface texture.
- shadow_kit_parts_annotated.jpg: https://cdn.sparkfun.com/assets/learn_tutorials/3/3/7/Redbot_Kit-00_annotated_updated.jpg (from https://learn.sparkfun.com/tutorials/assembly-guide-for-redbot-with-shadow-chassis/all). Plates A (top) and B (bottom) laid flat, near top-down: hole and slot layout.
- shadow_plates_crop.png: 3x crop of plates A and B from the above.
- Stated size: 196 L x 126 W x 44 H mm (53.25 with nub caster). Wheels in the kit photo (L) have 5 arms.

## STATE at end of run (8:48 PM) - next run starts here
- Corner count: both plates in shadow_plates_crop.png are octagons with a clip at all 4 corners (8 vertices). chassis_hw.py OUTLINE already has that. Clip size in px: top edge 250..590 of plate width 168..738 (about 80 px along width, 55 px along length). Re-check against the product shot once the camera is solved.
- Scale: width 126 mm. Plate length NOT 196: fit to the product shot (photo plan ratio about 1.3). 196 is the envelope with caster and motor mounts. chassis_hw.py currently still uses 196 (SCY) and must change.
- Top deck = plate B (motor slots, hub pattern, servo window). Bottom deck = plate A. Plate gap about 25-28 mm, not 38.
- TODO order: 1 solve camera against shadow_product.jpg (find 4+ plate-corner correspondences, use cv2.solvePnP, then set the Blender camera from it); 2 side struts: tall curved pillars with a hub-hole disc at the base (the discs at both sides in the product shot, 8-hole ring plus centre hole); 3 ABS sparkle texture; 4 servo window and slots after.
- Do not lock RedBot-only parts (snap-on controller mounts) until Main says what he can buy.

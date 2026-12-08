# Encoder + power references

Makers Electronics product pages (URLs from Main, 10:11 PM). Photos pulled 10:35 PM with a
browser session because the site's image URLs are behind a JS challenge that curl cannot pass.

## Motor, dual shaft (1:48, 600 rpm)
https://makerselectronics.com/product/dc-geared-motor-148-600-rpm-dual-axis-most-popular-model/
- motor_dual_1.jpg - product photo, can and both shaft stubs visible. Shows the can axis is
  PERPENDICULAR to the axle, in line with the gearbox's long axis. This is the photo that
  corrected the motor model.
- motor_dual_2.jpg - end-on along the axle, both shafts.
- motor_dual_3.jpg - 3/4 from the can end.
- motor_dual_4.jpg - dimensioned drawing (one of the product images, not a datasheet).
  Gearbox 18.8 thick along the axle, 22.5 wide, shaft 11.2 from the top face, lower
  mounting-hole row at 31.8, 64.2 overall to the end of the can, shaft 5.4 with two flats
  protruding 7.9 (wheel side) / 9.8 (rear side), boss 7.2 x 3.6, mounting holes 1.9 at 17.5.
  Every motor dimension in motor_hw.py comes from this drawing.

## Encoder disc, 20 slots, 26 mm
https://makerselectronics.com/product/encoder-wheel-20-slots-26mm/
- disc_1.jpg .. disc_4.jpg - product photos. Disc is a plain pale disc with 20 radial slots
  and a small hub; no printed markings.

## IR encoder sensor, 4 pin
https://makerselectronics.com/product/ir-photoelectric-encoder-sensor-4pin/
- sensor_1.jpg - product photo. Blue PCB, 4-pin header at one end, two black towers at the
  other with a slot between them for the disc edge, LM393 comparator and two resistors
  between them.
- sensor_2.jpg, sensor_3.jpg, sensor_4.jpg - additional angles.

## Power (not modelled yet)
- 2S BMS: https://makerselectronics.com/product/lithium-battery-charger-protection-module-bms-2s-8a-7-4v-with-nickel-strip/
- 5V buck: https://circuits-elec.com/products/dc-dc-buck-step-down-module-usb

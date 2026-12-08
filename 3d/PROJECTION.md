# Photo projection and bake, as used on the L298N board

The board surface is the reference photograph itself: the photo is projected
onto the board's top plane from the camera that was solved from that photo,
then baked to a texture. Everything solid (heatsink, chip, caps, blocks,
diodes) stays real geometry with real materials.

## Order of work

1. Solve the camera from the photo. Pick four points on the board whose real
   positions are known (the four mounting holes work well), read their pixel
   positions off the photo, fit a homography, decompose it to lens and pose.
   On this board: 54.166 mm on a 36 mm sensor, camera 77 mm away at 67 degrees
   elevation, principal point (401.5, 550.0). Check it by rendering four
   emissive markers at the known points and measuring the error: if they land
   more than a couple of pixels out, the solve is wrong, stop and redo it.
2. Measure the layout off a rectified top-down warp of the photo, in real
   millimetres, and build the geometry to those numbers. The projection only
   registers if the mesh is where the photo says it is.
3. Project: for each vertex of the board's top face, take the camera matrix,
   transform the world point into camera space, divide by depth, and map the
   result through the lens and sensor to 0..1 UVs. Assign the photo to the
   board's top face only.
4. Render a parts silhouette: hide the board, keep every part, set the world
   to plain white with no lights. Every pixel that is not white is a place
   where the photo shows a part, not board surface.
5. Bake with a mask. For each texel of a square texture covering the board's
   top in millimetres, project it into the photo and sample bilinearly. Texels
   that fall on a part pixel (or off the photo) are holes.
6. Inpaint the holes by diffusion: repeatedly replace each hole texel with the
   mean of its filled neighbours. On this board only 29% of the top was
   directly visible, so most of the texture is inpainted. It reads correctly
   at a glance but it is not photographic, so keep it in its own file
   (`3d/tex/board_tex.png`) that can be swapped wholesale.
7. In texture mode, hide the flat print and the copper strips: the texture
   already carries them, and leaving the geometry in doubles the detail.
8. Use planar UVs on the board top (x/43, 1 - v/43) when rendering with the
   baked texture. Do not keep the camera-projected UVs for anything that
   moves; they are only correct from the one camera.

## The trap

Reading `cam.matrix_world` immediately after setting `cam.rotation_euler`
gives a stale matrix, because Blender has not updated the depsgraph yet. The
projection then samples a rotated, magnified patch of the photo and looks
almost plausible. Call `bpy.context.view_layer.update()` first, or build the
rotation matrix from your own solved values instead of reading it back.

## What makes a photo usable

- Measurable corners: four points whose real positions you know and whose
  pixels you can pick accurately. No corners, no camera, no projection.
- Known real dimensions of the object, so the mesh can be built to scale.
- One flat-ish face carrying the detail you want; the projection is only
  correct on surfaces at the height the photo shows.
- Even, unremarkable lighting is fine, but hard shadows bake in as paint.

## Limits

A baked planar texture does not smear as the object turns; coverage is what
breaks. On this board: correct to about 15 degrees of yaw, usable to 25
degrees, and past 40 degrees the holes and the untextured side walls dominate.
Pitch is worse than yaw, because the photo was taken at 67 degrees elevation
and its texels are already stretched along that direction. A second photo from
another azimuth, or a top-down shot, is what would extend the range.

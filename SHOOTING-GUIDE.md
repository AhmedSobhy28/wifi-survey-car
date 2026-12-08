# Shooting the build photos

Eight steps, two photos each, sixteen frames. Phone camera, nothing else.

## Before you start

- **Landscape.** Turn the phone sideways for every shot.
- **Same spot.** Pick one table, one corner of it, and shoot all eight steps there. The page reads as one sequence only if the light and the background never change.
- **One light, from the left.** A window or a desk lamp on the left of the car. Turn the room light off if you can, so there is one shadow, not three.
- **Dark, plain background.** A black T-shirt, a dark grey sheet of paper, the back of a laptop lid. Nothing with text or pattern on it.
- **Wipe the lens** before the first shot and once in the middle. Phone lenses pick up fingerprints and it shows as haze.
- **Distance:** about 40 cm away, phone held at chest height, tilted down roughly 30 degrees. Close enough that the car fills the frame, far enough that nothing is cut off.
- **Two shots per step:** one wide shot of the whole car as it stands, then one close-up of the thing that step is about. The wide shot is what the page shows; the close-up is the backup and the detail.
- Take a third shot if the first looks wrong. It costs two seconds and saves a rebuild.

## The eight steps

### Step 01 — Kit check
- **What:** every part laid out on the table, still in its bag where it came bagged. Chassis plates, two motors, wheels, caster, driver board, ESP32, IMU, sonar, cells, holder, wires.
- **Angle:** straight down from above, the whole layout inside the frame.
- **Light:** the lamp on the left, no shadow across the middle.
- **Distance:** far enough that every part is in frame with a finger-width of space around the group.
- **Shots:** 1 wide from above, 1 close-up of the ESP32 board alone.
- **File:** `step-01.jpg`

### Step 02 — Motors and wheels
- **What:** the chassis with both motors clipped in, wheels pressed on, caster fitted. Nothing else mounted yet.
- **Angle:** three-quarter from the front-left, low enough to see the wheels standing.
- **Light:** from the left, so the right side of the chassis falls into shadow and the shape reads.
- **Distance:** 40 cm, car filling about 80% of the frame.
- **Shots:** 1 wide three-quarter, 1 close-up of a wheel on its shaft.
- **File:** `step-02.jpg`

### Step 03 — Battery and switch
- **What:** the two-cell holder screwed down and the switch in place, leads cut to length.
- **Angle:** same three-quarter as step 02, so the change is obvious when the two photos sit next to each other.
- **Light:** same as step 02. Do not move the lamp.
- **Distance:** same as step 02.
- **Shots:** 1 wide, 1 close-up of the switch and the lead going into it.
- **File:** `step-03.jpg`

### Step 04 — Motor driver
- **What:** the L298N mounted, four motor wires landed on OUT1–OUT4.
- **Angle:** three-quarter, tilted a little higher so the terminal block is visible.
- **Light:** from the left, and shade the board with your hand if the metal terminals blow out white.
- **Distance:** 35 cm, the driver filling the middle of the frame.
- **Shots:** 1 wide, 1 close-up of the terminal block with the four wires.
- **File:** `step-04.jpg`

### Step 05 — ESP32 mounted
- **What:** the ESP32 on its standoffs above the driver, USB end reachable.
- **Angle:** three-quarter from the USB end, so the port is clearly pointing at the edge.
- **Light:** from the left. Tilt the phone slightly so the board's silkscreen catches the light and stays readable.
- **Distance:** 30 cm, board filling half the frame.
- **Shots:** 1 wide, 1 close-up of the USB end and the space in front of it.
- **File:** `step-05.jpg`

### Step 06 — Logic wiring
- **What:** all the jumpers in: IN1–IN4, the IMU on I2C, the sonar on its two pins.
- **Angle:** straight down from above. This is the one step where top-down beats three-quarter, because the point is which wire goes where.
- **Light:** lamp on the left and slightly raised so the wires cast small shadows and separate from each other.
- **Distance:** 40 cm from above, whole car in frame.
- **Shots:** 1 wide from above, 1 close-up of the ESP32 header with the wires in it.
- **File:** `step-06.jpg`

### Step 07 — First power-up
- **What:** the car on blocks, switch on, laptop or phone showing the serial monitor next to it.
- **Angle:** three-quarter from the front-right, screen readable in the corner of the frame.
- **Light:** lamp on the left, and turn the screen brightness up so it does not read as a grey rectangle.
- **Distance:** 50 cm, car and screen both in frame.
- **Shots:** 1 wide with the screen, 1 close-up of a wheel spinning (a little motion blur is good here).
- **File:** `step-07.jpg`

### Step 08 — On the floor
- **What:** the finished car on the floor, cables tied down, nothing loose.
- **Angle:** low, almost at wheel height, looking slightly up at the car. This is the hero shot.
- **Light:** whatever the room gives you, but keep the car between you and the light so the edges catch it.
- **Distance:** 60 cm, car in the lower third of the frame with floor in front of it.
- **Shots:** 3 — one low hero, one from behind showing the cable tidy, one straight down. Pick the best for the page.
- **File:** `step-08.jpg`

## When you are done

Drop the eight files into `build/photos/`, keeping the names. Open `build/index.html?calibrate=1` and click each part you want labelled; it prints the coordinates to paste into `build/manifest.js`. Nothing else changes.

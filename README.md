# Wi-Fi Survey Car

An ESP32 car that drives a route, logs the Wi-Fi networks it passes and turns the log into a signal map. This repo is the build page for it: eight assembly steps, photographed one by one, plus the photography plan for shooting them.

**Live:** https://ahmedsobhy28.github.io/wifi-survey-car/

![The build page, desktop](preview/desktop.png)

## Status

Design and parts stage. The parts list is settled, the page is built and the shooting plan is written. The car is not assembled yet, the firmware is not written and the photos in `photos/` are marked placeholders, not renders or stand-ins from another board.

## What the car does

| | |
|---|---|
| **Drive** | A 2WD chassis follows a route across a floor, so every reading comes from a known point. |
| **Scan** | The ESP32 sweeps 2.4 GHz and records each network: name, channel and signal strength where the car stood. |
| **Map** | The log lands in a dashboard that lays the signal over the route, so a dead spot shows up as a dead spot. |

## How the page works

- The photo stage sticks on the left while the eight steps scroll past on the right. The step nearest the middle of the screen takes over the stage: cross-fade, staggered hotspot dots, counter and progress meter.
- Below 900px the sticky stage is dropped and each step carries its own photo inline, so a heading is never hidden behind an image.
- Every photo slot is a fixed 4:3 frame with `object-fit: cover` and a per-step focal point, so a photo of any size drops in without a layout shift.
- `?calibrate=1` turns the photo into a click target that prints hotspot coordinates in percentages, ready to paste into the manifest.
- Reduced motion turns every transition off. With JavaScript off the page still lists the steps.

## Files

```
index.html            the page
style.css             all styling
manifest.js           the eight steps: title, text, file, focal point, hotspots
build.js              the stage: which step is active, hotspot entry, calibrate mode
photos/               eight placeholder frames, 1600x1200, 4:3
fonts/                Space Grotesk, JetBrains Mono (self-hosted, no CDN)
SHOOTING-GUIDE.md     what to photograph for each step: angle, light, distance, shots
```

No build step and no dependencies. Open `index.html`, or serve the folder with any static server.

## Swapping in the real photos

1. Shoot the sixteen frames described in [SHOOTING-GUIDE.md](SHOOTING-GUIDE.md): one wide and one close-up per step.
2. Save the wide shot of each step as `photos/step-01.jpg` ... `photos/step-08.jpg`, landscape, 1600x1200 or larger.
3. If a shot is framed differently, set `focal` for that step in `manifest.js` ("50% 50%" is centre, "60% 40%" moves the crop right and up).
4. Re-pick the hotspot dots: open `index.html?calibrate=1`, click the part, copy the numbers into `manifest.js`.
5. Set `placeholder: false` in `manifest.js`. The "Placeholder photos" badge and the per-step file line both disappear.

## Roadmap

- [ ] Order the parts
- [ ] Assemble, shooting each step
- [ ] Firmware: motor control, route, scan log over serial and Wi-Fi
- [ ] Dashboard: signal map over the route

## Credits

Fonts: Space Grotesk and JetBrains Mono, both under the SIL Open Font License. The page is plain HTML, CSS and JavaScript.

# Wi-Fi Survey Car - build page

An ESP32 car that drives a route, logs the Wi-Fi networks it passes and turns the log into a signal map. This repo is the build page for it: eight parts, photographed one by one, on a pinned stage.

Live: https://ahmedsobhy28.github.io/wifi-survey-car/

## Status

Design and parts stage. The parts list is settled, the page is built, and the photographs in `photos/` are real photographs of the real parts, credited in [CREDITS.md](CREDITS.md). The car itself is not assembled yet, so the eight chapters show each part on its own rather than the assembly in progress. Those shots replace these as the build happens.

## What the car does

- **Drive** - a 2WD chassis follows a set route, so every reading comes from a known point.
- **Scan** - the ESP32 sweeps 2.4 GHz and records each network it finds: name, channel and signal strength at that point.
- **Map** - the log lands in a dashboard that lays the signal over the route.

## How the page works

- One stage holds the viewport. The eight chapters scroll over it, and the chapter you are on decides which photograph is showing, how far it is scaled and where the light falls. The change happens inside the image, not only in the text.
- Nothing switches at a boundary: every photograph's opacity, scale and offset is a continuous function of scroll position, so the transition reads as one move.
- A soft light follows the pointer across the stage, and the active photograph shifts a few pixels against the frame. Depth, not tilt.
- No dependencies, no build step, no framework. `manifest.js` holds the content, `build.js` the behaviour, `style.css` the design.
- Under 760px the type drops to the bottom of the frame and the photograph keeps the top half, so nothing is ever covered.
- `prefers-reduced-motion` turns the movement off and leaves a plain cross-fade.

## File map

```
index.html            the page
style.css             all of the design
manifest.js           the eight chapters: photograph, title, line, list
build.js              pinned stage, scroll-driven transitions, pointer light
photos/               eight photographs, 1600x1200, 4:3
CREDITS.md            every photograph: author, licence, link, what changed
SHOOTING-GUIDE.md     what to photograph for each step: angle, light, distance, shots
fonts/                Space Grotesk and JetBrains Mono, self-hosted
logo.svg              the mark
.nojekyll             so GitHub Pages serves the files as they are
```

## Swapping in new photographs

1. Photograph the step, landscape, 4:3, 1600x1200 or larger.
2. Save it as `photos/step-01.jpg` ... `photos/step-08.jpg`, keeping the number of the chapter it belongs to.
3. Nothing else changes. Every frame is a fixed 4:3 box, so a new photograph drops in with no layout shift.
4. If the photograph is not yours, add it to `CREDITS.md` with author, licence and a link before committing.

## Licence

The page code is Ahmed Sobhy's. The photographs are not: each one keeps its own licence, listed in [CREDITS.md](CREDITS.md).

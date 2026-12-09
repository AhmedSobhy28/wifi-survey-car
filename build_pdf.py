import csv, html, os

ROOT = os.path.dirname(os.path.abspath(__file__))
# the file that is served from the site, so the PDF cannot disagree with it
SRC = os.path.join(ROOT, "parts.csv")

def esc(s):
    return html.escape(s, quote=False)

with open(SRC, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

# short, faithful labels for the table (the CSV's own wording, trimmed)
short = {
    "ESP32 board": "ESP32 38-pin dev board, Wi-Fi + Bluetooth, CP2102 USB",
    "Motor driver": "L298N dual H-bridge motor driver module",
    "Chassis": "Circuits \"2 WD Robot (2Layer)\": two-deck plate chassis, 2 gear motors, 2x 65 mm wheels, caster",
    "Chassis the page renders (reference only, not the Egypt buy)":
        "SparkFun RedBot Shadow Chassis ROB-13301, 196x126x44 mm, plates and mounts only, no motors or wheels",
    "Drive motor (encoder build)": "DC geared motor 1:48 dual axis, the yellow TT gearbox with a second shaft out the back for the encoder disc",
    "Encoder disc (encoder build)": "Encoder wheel, 20 slots, 26 mm, pushes onto the rear shaft",
    "Encoder sensor (encoder build)": "IR photoelectric encoder sensor, 4 pin, pulses each time a slot passes it",
    "5V supply for the ESP32": "DC-DC buck step-down module, 6-24 V in, fixed 5.1-5.2 V out, 3 A",
    "Gyro / accelerometer": "GY-521 MPU6050 6-axis module",
    "Ultrasonic sensor (optional)": "HC-SR04 distance sensor (optional; 5 V module, Echo needs a divider)",
    "Battery cells": "EVE ICR18650 3.6 V 2550 mAh 14.3 A, sold new",
    "Battery holder": "18650 holder, 2 slot, with wire leads",
    "Battery protection (2S BMS)": "Lithium protection board, 2S 8A 7.4 V, with nickel strip",
    "Motor noise suppression (ceramic)": "100nF 50 V ceramic capacitor, one across each motor's terminals",
    "Motor supply reservoir (electrolytic)": "470uF 35 V electrolytic capacitor across the motor supply",
    "Power switch": "KCD1-11 on/off rocker switch, 2 pin",
    "Jumper wires": "20 cm male-to-female jumper wire",
    "18650 charger": "HD-0688 charger for 18650, 2 cell",
}
store_short = {
    "Circuits Electronics": "Circuits",
    "ElectroHub": "ElectroHub",
    "Makers Electronics": "Makers",
    "SparkFun (USA)": "SparkFun (USA)",
}

part_rows = [r for r in rows if r["Part"] in short]
money_rows = [r for r in rows if r["Part"] in ("PARTS SUBTOTAL", "COURIER", "LANDED TOTAL")]
note_rows = [r for r in rows if r["Part"] == "NOTE"]

def stock_cell(r):
    s = (r.get("Stock checked Dec 8") or "").strip()
    if s.lower().startswith("in stock"):
        return "In stock" + (", COD" if "cash on delivery" in s.lower() else "")
    return s

table1 = "".join(
    "<tr><td class=p>" + esc(r["Part"]) + "</td>"
    "<td>" + esc(short[r["Part"]]) + "</td>"
    "<td class=n>" + esc(r["Qty"]) + "</td>"
    "<td class=n>" + esc(r["Unit price (EGP)"]) + "</td>"
    "<td class=n>" + esc(r["Line total (EGP)"]) + "</td>"
    "<td>" + esc(store_short.get(r["Store"], r["Store"])) + "</td>"
    "<td>" + esc(stock_cell(r)) + "</td></tr>"
    for r in part_rows
)

money_label = {
    "PARTS SUBTOTAL": "Parts subtotal",
    "COURIER": "Courier",
    "LANDED TOTAL": "Landed total",
}
table2 = "".join(
    "<tr" + (" class=total" if r["Part"] == "LANDED TOTAL" else "") + ">"
    "<td class=p>" + esc(money_label[r["Part"]]) + "</td>"
    "<td>" + esc(r["What to buy"]) + "</td>"
    "<td class=n>" + esc(r["Line total (EGP)"]) + "</td>"
    "</tr>"
    for r in money_rows
)

notes = [
    "The chassis is not the SparkFun RedBot the page renders. The Circuits plates are plain rectangles "
    "with a rounded front; the RedBot is 196 x 126 x 44 mm with clipped corners. Close to the render, "
    "not the same part, and it will not match the model exactly. The material is also uncertain: the "
    "listing's own text says the chassis components are made of wood, while the product photo shows black "
    "plates, so treat the colour and the material as unknown until the box arrives. The RedBot row is "
    "listed so the render and the shopping list can be compared; it is not in the total.",
    "The cells are bare. The EVE cell is an industrial cell with no protection circuit of its own, so a 2S 8A "
    "protection board goes in with them: B- to the negative end cell, BM to the midpoint, B+ to the positive "
    "end cell, load from P+ and P-. It covers over-discharge, over-current and short circuit on the car, and it "
    "sits outside the charging path, so the cells are unprotected while they are out for charging. For a "
    "build-ready car, use a protected 2S pack with a matched charger instead: the board stays in circuit and the "
    "cells balance as they charge, and no bare cell is handled. The one soldered joint in the power section is "
    "the midpoint wire on the holder's series link.",
    "The L298N's own 5 V rail is not used. Its 78M05 regulator needs about 7 V in to hold 5 V, and a two-cell "
    "pack runs 8.4 V full down to about 6.0 V flat, so the rail works on a fresh pack and browns out as the "
    "pack drains, which is the worst way to fail mid-run. A fixed 5 V 3 A buck module replaces it. Fixed "
    "rather than adjustable on purpose: an adjustable module with no meter is a board killer for a beginner.",
    "Two 100nF ceramics sit across the motor terminals and one 470uF electrolytic across the motor supply at "
    "the L298N, watching the polarity stripe. The brushes arc as a motor turns and the ceramics shunt that "
    "noise before it reaches the ESP32; the electrolytic absorbs the current spike when the motors start, "
    "which is the moment the ESP32 would otherwise reset.",
    "The cells are EVE, not Samsung 30Q. 2,550 mAh and 14.3 A is more than two TT motors and an ESP32 "
    "will ever pull, so the 30Q's high-drain rating buys nothing here, and the swap saves 210 EGP.",
    "The charger is in the total on purpose. The cells are the only consumable item in the bill, and "
    "without a charger the car runs once and cannot be recharged.",
    "Three shops means three orders and three deliveries. The Makers courier rate was read on a "
    "cells-only cart of 190.00, so the small parts on that order may move it a little; confirm at checkout.",
    "The encoder kit is 150 EGP on the Makers order that is already going there, so it adds no courier: "
    "two dual-axis motors at 60, two 20-slot discs at 10 and two IR sensors at 80. The two motors may be "
    "unnecessary: the chassis already includes a pair of plain TT motors, and if those turn out to have a "
    "rear shaft when the box arrives, the kit drops from 150 to 90. That is 60 kept for the price of one look.",
    "The encoder sensor has no bracket, clip or standoff anywhere in the parts list: it is glued to the "
    "motor's rear face. On the chassis in the 3D model the 20-slot disc clears the bottom plate by 1.1 mm and "
    "the top deck by 2.9 mm, and that gap is worth checking with a rule before the glue sets: the plates on the "
    "shopping list are a different outline from the modelled ones, so the real clearance is not measured.",
    "The snap-on clips in the 3D model are the modeller's own design, not a measured RedBot part. The "
    "SparkFun photo shows their general shape but gives no dimensions, so the clips that arrive with the "
    "chassis will not be these exact shapes.",
    "The GY-521 is drawn at 21 x 16 mm, which is the standard footprint of that module, not a dimension "
    "measured off the listing: the shop page does not state the board size. Where the IMU and the rocker "
    "switch sit on the deck is the modeller's choice, because the parts list does not say where either "
    "mounts. Treat those two positions as illustrative, in the same way as the clips above.",
]
notes_html = "".join("<li>" + esc(n) + "</li>" for n in notes)

note_row_html = "".join("<p class=note>" + esc(r["Note"]) + "</p>" for r in note_rows)

# ---------- part by part ----------
def img(src):
    return "<img class=ph src='file://" + os.path.join(ROOT, src) + "'>"

def partno(n, name):
    return "<p class=partno><span>" + str(n) + "</span>" + esc(name) + "</p>"


board_row = (
    "<div class=part>" + partno(4, "L298N driver") + "<div class=row>"
    "<div class=cell>" + img("3d/refs/l298n-reference.png") +
    "<div class=cap>Reference photograph - L298N module</div></div>"
    "<div class=cell>" + img("3d/renders/hw095-final.png") +
    "<div class=cap>Model - the same module, rebuilt to the photo</div></div>"
    "</div>"
    "<p class=note>The board is the one part where the model was checked against a real photograph and "
    "corrected until the two matched: terminal block positions, the heatsink fins, the screw heads, the "
    "print on the board. It is the standard to hold the other parts to.</p></div>"
)

esp32_row = (
    "<div class=part>" + partno(5, "ESP32 board") + "<div class=row>"
    "<div class=cell>" + img("3d/renders/esp32-wip-02.png") +
    "<div class=cap>Model - ESP32 dev board</div></div>"
    "<div class=cell empty><div class=cap>No reference photograph in hand</div></div>"
    "</div><p class=note>No reference photograph has been checked against this model yet. Treat it as a "
    "shape at real dimensions, not as a likeness of the board you would buy. The model is the 30-pin shape; "
    "the board on the shopping list is the 38-pin version: same chip, two extra pins. The extra pins are not "
    "in the same places on every board, so check the pinout of the board you receive against the model before "
    "you wire it.</p></div>"
)

chassis_row = (
    "<div class=part>" + partno(1, "Chassis") + "<div class=row>"
    "<div class='cell wide'>" + img("3d/renders/hero-final.png") +
    "<div class=cap>The car as modelled, on the SparkFun Shadow chassis</div>"
    "</div></div>"
    "<p class=note>Compared with the SparkFun product photo, the chassis node has no battery-holder "
    "clip and no power-jack lead, because those are separate parts in the assembly. The real plate is bumpy acrylic and the "
    "render's is flatter. And the camera is matched by eye, not solved.</p></div>"
)

hcsr04_row = (
    "<div class=part>" + partno(12, "HC-SR04") + "<div class=row>"
    "<div class=cell>" + img("3d/renders/hcsr04-03.png") +
    "<div class=cap>Model - HC-SR04 ultrasonic sensor</div></div>"
    "<div class=cell empty><div class=cap>No reference photograph in hand</div></div>"
    "</div><p class=note>Built at real dimensions, but no reference photograph has been checked against "
    "it yet, and one transducer can still render with a shading defect.</p></div>"
)

bill_only = (
    "<p class=note>The two battery cells are the only lines on the bill with no model yet. The MPU6050 and the "
    "rocker switch are modelled now, and no render of either is in this document; the 18650 holder has a "
    "first-pass model that is not shown here yet. Nothing is padded to fill the gap.</p>"
)

connections = [
    ("Battery pack &rarr; protection board &rarr; switch &rarr; motor driver", "Two 18650 cells sit in the holder with a 2S 8A protection board across them: B- to the negative end cell, BM to the midpoint, B+ to the positive end cell, load taken from P+ and P-. The rocker switch then feeds both the L298N's supply input and the buck, so it cuts the whole car."),
    ("Pack &rarr; switch &rarr; 5 V buck &rarr; ESP32", "A fixed 5 V 3 A buck module takes the pack voltage from the switched positive line, the same one that feeds the driver, and feeds the ESP32's 5V pin, with grounds common. Both branches hang off the switch, which is what makes the rocker cut the whole car. The L298N's own +5V terminal is not used at all."),
    ("Motor driver &rarr; the two gear motors", "Each motor takes its two wires to one output pair on the L298N. The driver reverses a motor by swapping which side of its output pair is driven."),
    ("ESP32 &rarr; motor driver, logic side", "Four logic lines run from the ESP32 to the driver's four input pins, two per motor. The ESP32 never drives a motor directly; it only tells the driver which way to turn."),
    ("Encoder discs &rarr; ESP32", "Each motor's rear shaft carries a 20-slot disc read by an IR sensor, one channel per wheel. The ESP32 counts pulses, so distance is pulses times the wheel circumference over 20. The sensor does not sense direction, so direction comes from what the ESP32 commanded."),
    ("ESP32 &rarr; MPU6050", "Two signal lines (I2C clock and data) plus power and ground. The gyro gives the car's heading so a turn can be measured rather than guessed."),
    ("ESP32 &rarr; HC-SR04 (optional; do not connect Echo directly)", "Trigger and echo lines plus power and ground, if the distance sensor is fitted. The common HC-SR04 runs from 5 V and its Echo output is a 5 V signal, while the ESP32's GPIOs are rated to 3.6 V, so Echo must not go to a pin directly: divide it down with two resistors or use a level shifter. Confirm which variant the shop is selling, because some are 3.3 V capable, before this goes into the build. The Trig line is fine at 3.3 V."),
    ("ESP32 &rarr; the network", "Nothing physical. The ESP32 joins a Wi-Fi network and sends each scan result to the dashboard over it."),
]
conn_html = "".join(
    "<div class=conn><div class=ch>" + a + "</div><div class=cb>" + esc(b) + "</div></div>"
    for a, b in connections
)

steps = [
    ("Fit the motors to the chassis", "Mount both gear motors in the chassis brackets and press the wheels on. Nothing electrical yet."),
    ("Mount the driver and the ESP32", "Fix the L298N and the ESP32 to the chassis deck so their pin rows stay reachable and no header touches metal."),
    ("Wire the protection board and the power path", "Battery holder to the protection board (B-, BM, B+, load from P+/P-), solder the midpoint wire to the holder's series link, then the switch, and take both the driver's supply input and the buck's input from the switched side, so the rocker kills the motors and the ESP32 together. Fit the 470uF electrolytic across the motor supply at the driver, watching the polarity stripe. Leave the ESP32 unpowered until this path is checked with a meter."),
    ("Power the ESP32 from the buck module", "Pack positive after the protection board to VIN+, pack negative to VIN-, 5 V out to the ESP32's 5V pin, grounds common. The L298N's +5V terminal stays unused."),
    ("Wire the motors", "One motor per output pair, with a 100nF ceramic soldered across each motor's two terminals. Lift the car off the bench before the first powered test, so a wrong direction cannot run it off the table."),
    ("Fit the encoder discs and sensors", "Press a 20-slot disc on each motor's rear shaft. The sensor has no bracket, clip or standoff in the parts list, so glue it to the back of the motor with the disc edge running between its two black towers. Check the clearance before the glue sets: in the model the disc sits 1.1 mm above the bottom plate's top face and 2.9 mm below the top deck, with no room to shim it, but those figures come from the modelled chassis, not from the plates on the shopping list, so measure the gap on the real plates first. Both sensors sit level at the wheel axle height, 32.6 mm above the ground in the model, each spanning 28.1 to 37.1 mm."),
    ("Wire the logic", "ESP32 to the driver's inputs, then the MPU6050, then the HC-SR04 if fitted, with its Echo line through a divider or a level shifter and never straight into a pin. Check each connection before moving to the next."),
    ("Power up and test one thing at a time", "First that the ESP32 boots and joins Wi-Fi, then that each wheel turns the way the firmware asks, then that a scan comes back."),
    ("Fit the battery pack last", "Once the car drives and scans on the bench, mount the cells so the weight sits over the driven axle."),
]
steps_html = "".join(
    "<div class=step><div class=sn>" + str(i + 1) + "</div><div><div class=sh>" + esc(a) + "</div><div class=sb>" + esc(b) + "</div></div></div>"
    for i, (a, b) in enumerate(steps)
)

CSS = """
@page { size: A4; margin: 17mm 16mm 16mm 16mm; }
* { box-sizing: border-box; }
body { margin:0; font-family: Helvetica, Arial, sans-serif; color:#15161a; font-size:10.4pt; line-height:1.5; }
.eyebrow { font-size:8pt; letter-spacing:.18em; text-transform:uppercase; color:#0a7f8c; font-weight:700; }
h1 { font-size:34pt; line-height:1.05; letter-spacing:-.02em; margin:10px 0 12px; }
h2 { font-size:15pt; letter-spacing:-.01em; margin:0 0 8px; break-after:avoid; page-break-after:avoid; }
h2 .num { color:#0a7f8c; font-weight:700; margin-right:8px; }
section { margin-top:16px; }
.lede { font-size:12.2pt; line-height:1.5; color:#2a2c33; margin:0 0 10px; }
p { margin:0 0 8px; }
.standfirst { border-left:3px solid #0a7f8c; padding-left:12px; margin:14px 0 0; font-size:10.6pt; color:#2a2c33; }
table { width:100%; border-collapse:collapse; font-size:8.6pt; }
th { text-align:left; font-size:7.4pt; letter-spacing:.1em; text-transform:uppercase; color:#6a6d78; border-bottom:1px solid #15161a; padding:0 5px 5px 0; font-weight:700; }
td { padding:5px 5px 5px 0; border-bottom:1px solid #dfe1e6; vertical-align:top; }
td.p { font-weight:700; width:19%; }
td.n { text-align:right; white-space:nowrap; }
tr.total td { border-bottom:none; border-top:1px solid #15161a; font-weight:700; padding-top:7px; }
.conn { border-top:1px solid #dfe1e6; padding:7px 0 6px; }
.ch { font-weight:700; font-size:10pt; }
.cb { color:#3b3e47; font-size:9.6pt; }
.step { display:flex; gap:10px; border-top:1px solid #dfe1e6; padding:5px 0 4px; }
.stepwrap { break-inside:avoid; }
.sn { font-weight:700; color:#0a7f8c; font-size:13pt; line-height:1.2; min-width:18px; }
.sh { font-weight:700; font-size:10pt; }
.sb { color:#3b3e47; font-size:9.6pt; }
.notesblk { break-inside:auto; page-break-inside:auto; }
.part { break-inside:avoid; page-break-inside:avoid; margin-bottom:10px; }
.row { display:flex; gap:12px; margin:6px 0 4px; page-break-inside:avoid; }
.cell { flex:1; min-width:0; }
.cell.empty { border:1px dashed #c8cbd3; border-radius:2px; display:flex; align-items:center; justify-content:center; min-height:50mm; }
img.ph { display:block; max-height:50mm; max-width:100%; width:auto; margin:0 auto; background:#f2f3f5; }
.cap { font-size:8pt; color:#6a6d78; margin-top:4px; }
.partno { font-weight:700; font-size:10.6pt; margin:8px 0 2px; }
.partno span { color:#0a7f8c; margin-right:7px; }
.cell.wide { flex:0 0 100%; }
.cell.wide img.ph { width:100%; max-width:100%; max-height:none; }
.note { font-size:9.2pt; color:#3b3e47; }
.warn { border-left:3px solid #b0472e; padding:5px 0 5px 10px; margin:10px 0 6px; font-size:9.4pt; color:#3b3e47; }
ul { margin:0 0 8px; padding-left:16px; }
li { margin-bottom:4px; font-size:9.4pt; color:#2a2c33; }
.foot { margin-top:8px; border-top:1px solid #dfe1e6; padding-top:6px; font-size:8.4pt; color:#6a6d78; break-before:avoid; page-break-before:avoid; }
.pb { page-break-before:always; }
"""

head = (
    "<!doctype html><html lang=en><head><meta charset=utf-8><title>Wi-Fi Survey Car - build notes</title>"
    "<style>" + CSS + "</style></head><body>"
)

cover = (
    "<div class=eyebrow>Project &middot; Wi-Fi Survey Car</div>"
    "<h1>Build notes</h1>"
    "<p class=lede>The parts, how they connect, and the order they go on.</p>"
    "<div class=standfirst>This is a design study. The car has not been assembled, the firmware is not "
    "written and the dashboard does not exist yet. What follows is the plan for building it, not a record "
    "of a build.</div>"
)

s1 = (
    "<section><h2><span class=num>1</span>What this is</h2>"
    "<p>A small two-wheel car that carries a Wi-Fi radio around a space and logs what it hears. The ESP32 "
    "scans for networks, records the signal strength at each point, and sends the results back over Wi-Fi "
    "to a dashboard that draws them on a map of the space.</p>"
    "<p>The car does not drive itself. The operator steers it along the route they want covered, and each "
    "reading is tagged with where along that route it was taken. That is what makes the map repeatable: "
    "the route is driven the same way again, not computed by the car.</p>"
    "<p>The car also counts its own travel. A 20-slot disc sits on each motor's rear shaft and an IR sensor "
    "reads it, so distance is pulses times the wheel circumference over 20. One channel per wheel counts but "
    "does not sense direction, so direction comes from what the ESP32 commanded. That anchors the map to the "
    "route and refines it by the wheel count. It does not make the car know exactly where it is, because dead "
    "reckoning drifts.</p>"
    "<p>Everything in this document describes the design as it stands. Every price was checked on "
    "8 December, and the stock column says what was found.</p></section>"
)

s2 = (
    "<section><h2><span class=num>2</span>Blocks and connections</h2>"
    "<p>Six blocks and eight connections, wired in a fixed shape: power, drive, radio, sensing. The exact pin assignment is set "
    "in the firmware he writes, so this document names the signals that pass between blocks and leaves the "
    "pin numbers to the code.</p>"
    + conn_html +
    "<p class=note>Two of these blocks are optional. The gyro gives heading, which makes a turn "
    "measurable; the ultrasonic sensor gives distance to whatever is in front. The car works without "
    "either, and the map is looser without the gyro.</p></section>"
)

s3 = (
    "<section><h2><span class=num>3</span>Parts</h2>"
    "<p>Seventeen parts across three Cairo shops, plus one reference row for a part bought abroad. Prices in "
    "EGP, checked on 8 December. The three shops are Circuits, ElectroHub and Makers.</p>"
    "<table><thead><tr><th>Part</th><th>What to buy</th><th class=n>Qty</th><th class=n>Unit</th>"
    "<th class=n>Line</th><th>Store</th><th>Stock</th></tr></thead><tbody>"
    + table1 + "</tbody></table>"
    "<h2 style='margin-top:16px;font-size:12pt'>What it comes to</h2>"
    "<table><thead><tr><th>Line</th><th>What it is</th><th class=n>EGP</th></tr></thead><tbody>"
    + table2 + "</tbody></table>"
    "<p class=warn><b>Prototype only.</b> The two bare cells are a bench setup. The protection board covers the "
    "car while it runs; it is out of circuit the moment the cells come out to charge, and a cradle charges "
    "each cell on its own with no balancing between the two and no temperature cutoff on the cheap ones. "
    "Charge them in sight, on something that will not burn, and never overnight.</p>"
    "<div class=notesblk><p class=note style='margin-top:10px'>Read the list with these things in mind:</p>"
    "<ul>" + notes_html + "</ul>"
    + note_row_html + "</div></section>"
)

s4 = (
    "<section><h2><span class=num>4</span>Part by part</h2>"
    "<p>Each part, its model beside its reference. Only the board has a reference photograph in hand so "
    "far; the other rows say in words how far to trust them rather than showing a picture that is not the "
    "same part.</p>"
    + chassis_row + board_row + esp32_row + hcsr04_row + bill_only + "</section>"
)

s5 = (
    "<section class=pb><h2><span class=num>5</span>Build order</h2>"
    "<p>Mechanical first, then power, then logic. Each step ends with something that can be checked "
    "before the next one starts.</p><div class=stepwrap>" + steps_html + "</div></section>"
)

s6 = (
    "<section class=pb><h2><span class=num>6</span>What is not done</h2>"
    "<ul>"
    "<li>The car has not been built. No part has been bought for it.</li>"
    "<li>The firmware does not exist. It will set the pin assignment, the scan interval and how each "
    "reading is tagged with its position.</li>"
    "<li>The dashboard does not exist. Nothing draws the map yet.</li>"
    "<li>The wheel count is the only thing the car measures about itself, and it drifts. Nothing on this "
    "list measures heading over a long run, so two passes over the same route will not line up to the "
    "centimetre.</li>"
    "<li>The models on the project page are models. The board was checked against a photograph and "
    "corrected; the rest are still waiting for theirs.</li>"
    "</ul>"
    "<div class=foot>Wi-Fi Survey Car &middot; build notes &middot; 8 December 2026 &middot; "
    "design study, not a finished build</div></section>"
)

doc = head + cover + s1 + s2 + s3 + s4 + s5 + s6 + "</body></html>"

out_html = os.path.join(ROOT, "_build_pdf.html")
with open(out_html, "w", encoding="utf-8") as f:
    f.write(doc)
print("html bytes", len(doc), "part rows", len(part_rows), "money rows", len(money_rows))

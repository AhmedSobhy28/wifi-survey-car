import csv, html, os

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = "/downloads/parts-list-c695e283.csv"

def esc(s):
    return html.escape(s, quote=False)

with open(SRC, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

# short, faithful labels for the table (the CSV's own wording, trimmed)
short = {
    "ESP32 board": "ESP32 38-pin dev board, Wi-Fi + Bluetooth, CP2102 USB",
    "Motor driver": "L298N dual H-bridge motor driver module",
    "Chassis": "Circuits \"2 WD Robot (2Layer)\": black two-deck plate chassis, 2 gear motors, 2x 65 mm wheels, caster",
    "Chassis the page renders (reference only, not the Egypt buy)":
        "SparkFun RedBot Shadow Chassis ROB-13301, 196x126x44 mm, plates and mounts only, no motors or wheels",
    "Gyro / accelerometer": "GY-521 MPU6050 6-axis module",
    "Ultrasonic sensor (optional)": "HC-SR04 distance sensor (optional)",
    "Battery cells": "EVE ICR18650 3.6 V 2550 mAh 14.3 A, sold new",
    "Battery holder": "18650 holder, 2 slot, with wire leads",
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
    "<td class=n>" + esc(r["Line total (EGP)"] if r["Part"] != "LANDED TOTAL" else r["Unit price (EGP)"]) + "</td>"
    "</tr>"
    for r in money_rows
)

notes = [
    "The chassis is not the SparkFun RedBot the page renders. The Circuits plates are plain rectangles "
    "with a rounded front; the RedBot is 196 x 126 x 44 mm with clipped corners. Close to the render, "
    "not the same part, and it will not match the model exactly. The RedBot row is listed so the render "
    "and the shopping list can be compared; it is not in the total.",
    "The cells are EVE, not Samsung 30Q. 2,550 mAh and 14.3 A is more than two TT motors and an ESP32 "
    "will ever pull, so the 30Q's high-drain rating buys nothing here, and the swap saves 210 EGP.",
    "The charger is in the total on purpose. The cells are the only consumable item in the bill, and "
    "without a charger the car runs once and cannot be recharged.",
    "Three shops means three orders and three deliveries. The Makers courier rate was read on a "
    "cells-only cart of 190.00, so the small parts on that order may move it a little; confirm at checkout.",
]
notes_html = "".join("<li>" + esc(n) + "</li>" for n in notes)

note_row_html = "".join("<p class=note>" + esc(r["Note"]) + "</p>" for r in note_rows)

# ---------- part by part ----------
def img(src):
    return "<img class=ph src='file://" + os.path.join(ROOT, src) + "'>"

board_row = (
    "<div class=part><div class=row>"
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
    "<div class=part><div class=row>"
    "<div class=cell>" + img("3d/renders/esp32-wip-02.png") +
    "<div class=cap>Model - ESP32 dev board</div></div>"
    "<div class=cell empty><div class=cap>No reference photograph in hand</div></div>"
    "</div><p class=note>No reference photograph has been checked against this model yet. Treat it as a "
    "shape at real dimensions, not as a likeness of the board you would buy. The model is also a 30-pin "
    "board, and the board on the shopping list is the 38-pin version: same chip, two extra pins, same "
    "wiring.</p></div>"
)

chassis_row = (
    "<div class=part><div class=row>"
    "<div class=cell empty><div class=cap>Model in progress - not ready to show</div></div>"
    "<div class=cell empty><div class=cap>No reference photograph in hand</div></div>"
    "</div><p class=note>The chassis is modelled and being corrected tonight, not unmodelled. It is the "
    "SparkFun RedBot shape, taken from SparkFun's own product shot and plate photo; the outline and the "
    "plate proportions are still being corrected against them. It is not ready to show, which is why "
    "there is no frame here yet.</p></div>"
)

hcsr04_row = (
    "<div class=part><div class=row>"
    "<div class=cell>" + img("3d/renders/hcsr04-03.png") +
    "<div class=cap>Model - HC-SR04 ultrasonic sensor</div></div>"
    "<div class=cell empty><div class=cap>No reference photograph in hand</div></div>"
    "</div><p class=note>Built at real dimensions, but no reference photograph has been checked against "
    "it yet, and one transducer can still renders with a shading defect.</p></div>"
)

bill_only = (
    "<p class=note>Three parts are on the bill only, with no model yet: the MPU6050, the two battery cells "
    "and the rocker switch. The 18650 holder has a first-pass model that is not shown here yet. Nothing is "
    "padded to fill the gap.</p>"
)

connections = [
    ("Battery pack &rarr; switch &rarr; motor driver", "Two 18650 cells in the holder feed the L298N module's supply input through the rocker switch, so the switch cuts the whole car."),
    ("Motor driver &rarr; the two gear motors", "Each motor takes its two wires to one output pair on the L298N. The driver reverses a motor by swapping which side of its output pair is driven."),
    ("ESP32 &rarr; motor driver, logic side", "Four logic lines run from the ESP32 to the driver's four input pins, two per motor. The ESP32 never drives a motor directly; it only tells the driver which way to turn."),
    ("ESP32 &rarr; MPU6050", "Two signal lines (I2C clock and data) plus power and ground. The gyro gives the car's heading so a turn can be measured rather than guessed."),
    ("ESP32 &rarr; HC-SR04 (optional)", "Trigger and echo lines plus power and ground, if the distance sensor is fitted."),
    ("ESP32 &rarr; the network", "Nothing physical. The ESP32 joins a Wi-Fi network and sends each scan result to the dashboard over it."),
]
conn_html = "".join(
    "<div class=conn><div class=ch>" + a + "</div><div class=cb>" + esc(b) + "</div></div>"
    for a, b in connections
)

steps = [
    ("Fit the motors to the chassis", "Mount both gear motors in the chassis brackets and press the wheels on. Nothing electrical yet."),
    ("Mount the driver and the ESP32", "Fix the L298N and the ESP32 to the chassis deck so their pin rows stay reachable and no header touches metal."),
    ("Wire the power path", "Battery holder to switch to the driver's supply input. Leave the ESP32 unpowered until this path is checked with a meter."),
    ("Wire the motors", "One motor per output pair. Lift the car off the bench before the first powered test, so a wrong direction cannot run it off the table."),
    ("Wire the logic", "ESP32 to the driver's inputs, then the MPU6050, then the HC-SR04 if fitted. Check each connection before moving to the next."),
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
section { margin-top:20px; }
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
.step { display:flex; gap:10px; border-top:1px solid #dfe1e6; padding:7px 0 6px; }
.stepwrap { break-inside:avoid; }
.sn { font-weight:700; color:#0a7f8c; font-size:13pt; line-height:1.2; min-width:18px; }
.sh { font-weight:700; font-size:10pt; }
.sb { color:#3b3e47; font-size:9.6pt; }
.notesblk { break-inside:avoid; page-break-inside:avoid; }
.part { break-inside:avoid; page-break-inside:avoid; margin-bottom:10px; }
.row { display:flex; gap:12px; margin:6px 0 4px; page-break-inside:avoid; }
.cell { flex:1; min-width:0; }
.cell.empty { border:1px dashed #c8cbd3; border-radius:2px; display:flex; align-items:center; justify-content:center; min-height:50mm; }
img.ph { display:block; max-height:50mm; max-width:100%; width:auto; margin:0 auto; background:#f2f3f5; }
.cap { font-size:8pt; color:#6a6d78; margin-top:4px; }
.note { font-size:9.2pt; color:#3b3e47; }
ul { margin:0 0 8px; padding-left:16px; }
li { margin-bottom:4px; font-size:9.4pt; color:#2a2c33; }
.foot { margin-top:18px; border-top:1px solid #dfe1e6; padding-top:8px; font-size:8.4pt; color:#6a6d78; }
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
    "<p>Everything in this document describes the design as it stands. Every price was checked on "
    "8 December, and the stock column says what was found.</p></section>"
)

s2 = (
    "<section><h2><span class=num>2</span>Blocks and connections</h2>"
    "<p>Six blocks, wired in a fixed shape: power, drive, radio, sensing. The exact pin assignment is set "
    "in the firmware he writes, so this document names the signals that pass between blocks and leaves the "
    "pin numbers to the code.</p>"
    + conn_html +
    "<p class=note>Two of these blocks are optional. The gyro gives heading, which makes a turn "
    "measurable; the ultrasonic sensor gives distance to whatever is in front. The car works without "
    "either, and the map is looser without the gyro.</p></section>"
)

s3 = (
    "<section class=pb><h2><span class=num>3</span>Parts</h2>"
    "<p>Ten parts across three Cairo shops, plus one reference row for a part bought abroad. Prices in "
    "EGP, checked on 8 December. The three shops are Circuits, ElectroHub and Makers.</p>"
    "<table><thead><tr><th>Part</th><th>What to buy</th><th class=n>Qty</th><th class=n>Unit</th>"
    "<th class=n>Line</th><th>Store</th><th>Stock</th></tr></thead><tbody>"
    + table1 + "</tbody></table>"
    "<h2 style='margin-top:16px;font-size:12pt'>What it comes to</h2>"
    "<table><thead><tr><th>Line</th><th>What it is</th><th class=n>EGP</th></tr></thead><tbody>"
    + table2 + "</tbody></table>"
    "<div class=notesblk><p class=note style='margin-top:10px'>Read the list with these four things in mind:</p>"
    "<ul>" + notes_html + "</ul>"
    + note_row_html + "</div></section>"
)

s4 = (
    "<section><h2><span class=num>4</span>Part by part</h2>"
    "<p>Each part, its model beside its reference. Only the board has a reference photograph in hand so "
    "far; the other rows say in words how far to trust them rather than showing a picture that is not the "
    "same part.</p>"
    + board_row + esp32_row + chassis_row + hcsr04_row + bill_only + "</section>"
)

s5 = (
    "<section class=pb><h2><span class=num>5</span>Build order</h2>"
    "<p>Mechanical first, then power, then logic. Each step ends with something that can be checked "
    "before the next one starts.</p><div class=stepwrap>" + steps_html + "</div></section>"
)

s6 = (
    "<section><h2><span class=num>6</span>What is not done</h2>"
    "<ul>"
    "<li>The car has not been built. No part has been bought for it.</li>"
    "<li>The firmware does not exist. It will set the pin assignment, the scan interval and how each "
    "reading is tagged with its position.</li>"
    "<li>The dashboard does not exist. Nothing draws the map yet.</li>"
    "<li>Position along the route is recorded by the operator, not measured by the car. There are no "
    "wheel encoders in this parts list, so the car cannot know how far it has travelled on its own.</li>"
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

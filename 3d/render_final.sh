#!/bin/sh
# Full-settings hero for the PDF, then the motor-can close-up and its crop.
# The hero render alone runs about four minutes, so it is started first and left alone.
set -e
B=/downloads/blender/blender-4.2.1-linux-x64/blender
cd /downloads/esp32-car/3d
$B -b -P scene/assembly.py -- renders/hero-final.png 1400 40
$B -b -P scene/motor_hw.py -- renders/motor-final.png 900 16
python3 - <<'PY'
from PIL import Image
im = Image.open('renders/motor-final.png')
w, h = im.size
im.crop((int(w*0.56), int(h*0.37), int(w*0.98), int(h*0.70))).resize((int(w*0.42*2), int(h*0.33*2)), Image.LANCZOS).save('renders/motor-final-crop.png')
print('crop done')
PY

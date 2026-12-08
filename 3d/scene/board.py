import bpy, math, sys, time
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT = ARGS[0] if ARGS else '/downloads/blender/renders/board-hi.png'
RES = int(ARGS[1]) if len(ARGS) > 1 else 1100
SAMP = int(ARGS[2]) if len(ARGS) > 2 else 48
MM = 0.001
L, Wd, T = 51*MM, 25.5*MM, 1.6*MM

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES*9/16)
sc.view_settings.look = 'AgX - Base Contrast'; sc.view_settings.exposure = -0.35
sc.cycles.max_bounces = 8
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.013, 0.014, 0.017, 1)

def mat(name, col, rough=0.4, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    return m

FR4   = mat('FR4',    (0.012, 0.021, 0.023), 0.26, 0.0, 0.6)
GOLD  = mat('Gold',   (0.90, 0.70, 0.33),    0.18, 1.0)
NICK  = mat('Nickel', (0.40, 0.41, 0.42),    0.50, 1.0)
ETCH  = mat('Etch',   (0.30, 0.31, 0.32),    0.55, 1.0)
PLAST = mat('Plastic',(0.012, 0.012, 0.014), 0.48, 0.0)
WHITE = mat('Silk',   (0.82, 0.82, 0.80),    0.50, 0.0)
CHIP  = mat('Chip',   (0.026, 0.026, 0.028), 0.40, 0.0)
TIN   = mat('Solder', (0.66, 0.67, 0.69),    0.26, 1.0)

def box(name, sx, sy, sz, loc, m, bevel=0.0, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name
    ob.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        md = ob.modifiers.new('b','BEVEL'); md.width = bevel; md.segments = 2
        md.limit_method = 'ANGLE'; md.angle_limit = math.radians(40)
        bpy.ops.object.modifier_apply(modifier=md.name)
    ob.data.materials.append(m); return ob

def cyl(name, r, h, loc, m, verts=24, rot=(0,0,0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.object; ob.name = name
    if bevel > 0:
        md = ob.modifiers.new('b','BEVEL'); md.width = bevel; md.segments = 2
        bpy.ops.object.modifier_apply(modifier=md.name)
    ob.data.materials.append(m); return ob

# ---------- PCB ----------
box('pcb', L, Wd, T, (0,0,0), FR4, bevel=0.35*MM)
# exposed gold pads under the headers
for side, y in (('a', -Wd/2 + 1.9*MM), ('b', Wd/2 - 1.9*MM)):
    for i in range(15):
        box('pad_%s%d' % (side, i), 1.7*MM, 1.7*MM, 0.10*MM,
            (-L/2 + 2.2*MM + i*2.54*MM, y, T/2 + 0.02*MM), GOLD, bevel=0.15*MM)
# vias
for i in range(9):
    x = -L/2 + 8*MM + i*4.6*MM
    cyl('via%d' % i, 0.45*MM, 0.14*MM, (x, 4.4*MM, T/2 + 0.03*MM), GOLD, verts=12)
    cyl('via2_%d' % i, 0.45*MM, 0.14*MM, (x, -4.4*MM, T/2 + 0.03*MM), GOLD, verts=12)

# ---------- ESP32 module ----------
ml, mw = 25.5*MM, 18*MM
cx = L/2 - ml/2 - 1.5*MM
box('mod_pcb', ml, mw, 0.8*MM, (cx, 0, T/2 + 0.4*MM), FR4, bevel=0.18*MM)
# castellated half-holes along both long edges
for i in range(11):
    yy = -mw/2 + 1.6*MM + i*1.5*MM
    for sx in (-1, 1):
        cyl('cast%d%d' % (i, sx), 0.42*MM, 0.9*MM,
            (cx + sx*(ml/2 - 0.2*MM), yy, T/2 + 0.4*MM), GOLD, verts=14, rot=(0, math.radians(90), 0))
# shield can, brushed, with etched face
can_l = 14.6*MM
can_x = cx - (ml - can_l)/2 + 0.6*MM
box('shield', can_l, mw - 0.7*MM, 2.7*MM, (can_x, 0, T/2 + 0.8*MM + 1.35*MM), NICK, bevel=0.22*MM)
box('shield_lip', can_l - 0.9*MM, mw - 1.6*MM, 0.30*MM, (can_x, 0, T/2 + 0.8*MM + 2.72*MM), NICK, bevel=0.12*MM)
# antenna keep-out: bare meander at the open end
for i in range(7):
    box('ant%d' % i, 6.4*MM, 0.30*MM, 0.09*MM,
        (cx + ml/2 - 5.0*MM, -mw/2 + 2.4*MM + i*1.9*MM, T/2 + 0.82*MM), GOLD, bevel=0.03*MM)
for i in range(6):
    box('antv%d' % i, 0.30*MM, 1.9*MM, 0.09*MM,
        (cx + ml/2 - 8.2*MM + (i % 2)*6.4*MM, -mw/2 + 3.35*MM + i*1.9*MM, T/2 + 0.82*MM), GOLD, bevel=0.03*MM)

def etch(txt, size, loc, rot=(0,0,0), depth=0.03*MM):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = txt; ob.data.size = size; ob.data.extrude = depth
    ob.data.align_x = 'CENTER'; ob.data.align_y = 'CENTER'
    ob.scale = (-1, 1, 1)
    ob.data.materials.append(ETCH); return ob

etch('ESP32-WROOM-32', 2.2*MM, (can_x, 1.5*MM, T/2 + 0.8*MM + 2.90*MM))
etch('FCC ID: 2AC7Z-ESPWROOM32', 1.0*MM, (can_x, -3.6*MM, T/2 + 0.8*MM + 2.90*MM))
etch('CE 211-161007', 1.1*MM, (can_x, -6.4*MM, T/2 + 0.8*MM + 2.90*MM))

# ---------- pin headers with real posts ----------
for side, y in (('a', -Wd/2 + 1.9*MM), ('b', Wd/2 - 1.9*MM)):
    box('hdr_%s' % side, 15*2.54*MM, 2.54*MM, 2.5*MM,
        (-L/2 + 2.2*MM + 7*2.54*MM, y, T/2 + 1.25*MM), PLAST, bevel=0.14*MM)
    for i in range(15):
        px = -L/2 + 2.2*MM + i*2.54*MM
        box('post_%s%d' % (side, i), 0.64*MM, 0.64*MM, 2.9*MM, (px, y, T/2 + 2.6*MM), GOLD, bevel=0.035*MM)
        box('posttip_%s%d' % (side, i), 0.64*MM, 0.64*MM, 0.22*MM, (px, y, T/2 + 4.05*MM), GOLD, bevel=0.05*MM)
        cyl('solder_%s%d' % (side, i), 0.55*MM, 0.30*MM, (px, y, T/2 + 0.16*MM), TIN, verts=14)

# ---------- micro USB: shell, tongue, interior ----------
USBM = mat('USBmetal', (0.44, 0.45, 0.46), 0.38, 1.0)
box('usb_shell', 7.4*MM, 5.6*MM, 2.5*MM, (-L/2 + 4.2*MM, 0, T/2 + 1.15*MM), USBM, bevel=0.30*MM)
box('usb_mouth', 1.4*MM, 4.2*MM, 1.5*MM, (-L/2 + 0.95*MM, 0, T/2 + 1.15*MM), PLAST, bevel=0.10*MM)
box('usb_tongue', 1.2*MM, 3.0*MM, 0.45*MM, (-L/2 + 0.75*MM, 0, T/2 + 1.05*MM), mat('Tongue',(0.06,0.05,0.05),0.5), bevel=0.05*MM)
for i in range(5):
    box('usb_pin%d' % i, 0.9*MM, 0.28*MM, 0.10*MM, (-L/2 + 0.8*MM, -1.2*MM + i*0.6*MM, T/2 + 1.30*MM), GOLD, bevel=0.02*MM)

# ---------- buttons ----------
for nm, x in (('boot', -L/2 + 12.5*MM), ('en', -L/2 + 16.5*MM)):
    box(nm, 3.9*MM, 3.0*MM, 1.4*MM, (x, -Wd/2 + 6.0*MM, T/2 + 0.70*MM), NICK, bevel=0.14*MM)
    box(nm + '_cap', 2.2*MM, 1.6*MM, 0.45*MM, (x, -Wd/2 + 6.0*MM, T/2 + 1.55*MM), PLAST, bevel=0.08*MM)

# ---------- passives ----------
for i, (x, y, sx, sy) in enumerate([(-L/2 + 20*MM, 6.0*MM, 3.0, 2.4),
                                   (-L/2 + 24*MM, 6.0*MM, 2.0, 1.6),
                                   (-L/2 + 20*MM, -7.5*MM, 2.4, 2.0),
                                   (-L/2 + 26*MM, -7.5*MM, 3.4, 2.6),
                                   (-L/2 + 30*MM, 6.0*MM, 1.6, 1.2)]):
    box('smd%d' % i, sx*MM, sy*MM, 0.55*MM, (x, y, T/2 + 0.28*MM), CHIP, bevel=0.06*MM)
    for s in (-1, 1):
        box('smdt%d%d' % (i, s), 0.35*MM, sy*MM*0.9, 0.25*MM, (x + s*sx*MM*0.45, y, T/2 + 0.15*MM), TIN, bevel=0.03*MM)

# ---------- dense passive field ----------
import random
random.seed(11)
k = 0
for xi in range(6):
    for yi in range(3):
        x = -22.0*MM + xi*3.5*MM
        y = -7.0*MM + yi*6.8*MM
        if x < -18.5*MM and abs(y) < 4.5*MM:   # keep clear of the USB
            continue
        if abs(y) > 8.6*MM:                     # keep clear of the headers
            continue
        sx = random.choice((1.6, 2.0, 2.6))*MM
        sy = random.choice((0.8, 1.25))*MM
        box('r%d' % k, sx, sy, 0.45*MM, (x, y, T/2 + 0.23*MM), CHIP, bevel=0.05*MM)
        for sgn in (-1, 1):
            box('rt%d%d' % (k, sgn), 0.30*MM, sy*0.92, 0.22*MM,
                (x + sgn*sx*0.45, y, T/2 + 0.12*MM), TIN, bevel=0.03*MM)
        k += 1
print('passives', k)

# ---------- silkscreen ----------
def label(txt, size, loc, rot=(0,0,0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = txt; ob.data.size = size; ob.data.extrude = 0.015*MM
    ob.data.align_x = 'CENTER'; ob.data.align_y = 'CENTER'
    ob.data.materials.append(WHITE); return ob

label('ESP32', 2.0*MM, (-L/2 + 12.0*MM, 0.5*MM, T/2 + 0.015*MM))
label('BOOT', 1.0*MM, (-L/2 + 12.5*MM, -Wd/2 + 3.3*MM, T/2 + 0.015*MM))
label('EN',   1.0*MM, (-L/2 + 16.5*MM, -Wd/2 + 3.3*MM, T/2 + 0.015*MM))
label('3V3 GND D15 D2', 0.85*MM, (-L/2 + 12.0*MM, Wd/2 - 3.6*MM, T/2 + 0.015*MM))
label('USB',  0.85*MM, (-L/2 + 8.6*MM, 0.4*MM, T/2 + 0.015*MM), rot=(0,0,math.radians(90)))

# ---------- camera + lights ----------
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 62
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 11.0
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
focus = bpy.data.objects.new('focus', None); sc.collection.objects.link(focus)
focus.location = (-0.004, 0, 0.005)
cam_d.dof.focus_object = focus
cam.location = (-0.040, -0.094, 0.052)
tr = cam.constraints.new('TRACK_TO'); tr.target = focus
tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

def light(name, energy, size, loc, col=(1,1,1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = col
    ob = bpy.data.objects.new(name, d); sc.collection.objects.link(ob); ob.location = loc
    c = ob.constraints.new('TRACK_TO'); c.target = focus
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'; return ob

light('key',  2.0, 0.50, (-0.19, -0.15, 0.16))
light('fill', 0.45, 0.80, ( 0.22, -0.10, 0.08), (0.72,0.84,1.0))
light('rim',  1.0, 0.40, ( 0.05,  0.19, 0.11), (0.85,0.90,1.0))

# grain on the shield
for nm in ('shield', 'shield_lip'):
    ob = bpy.data.objects[nm]; m = ob.data.materials[0]; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    n1 = nt.nodes.new('ShaderNodeTexWave'); n1.wave_type = 'BANDS'; n1.bands_direction = 'Y'
    n1.inputs['Scale'].default_value = 340.0; n1.inputs['Distortion'].default_value = 0.6
    n1.inputs['Detail'].default_value = 2.0
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.14
    nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

pcb = bpy.data.objects['pcb']; m = pcb.data.materials[0]; nt = m.node_tree
b = nt.nodes['Principled BSDF']
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5200
nz.inputs['Detail'].default_value = 4
bp2 = nt.nodes.new('ShaderNodeBump'); bp2.inputs['Strength'].default_value = 0.05
nt.links.new(nz.outputs['Fac'], bp2.inputs['Height']); nt.links.new(bp2.outputs['Normal'], b.inputs['Normal'])

bpy.ops.wm.save_as_mainfile(filepath='/downloads/blender/lib/esp32-board-hi.blend')
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER_OK %.1fs' % (time.time()-t0))

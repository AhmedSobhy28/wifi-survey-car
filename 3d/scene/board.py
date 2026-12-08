import bpy, math, sys, time
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT = ARGS[0] if ARGS else '/downloads/blender/renders/board-01.png'
RES = int(ARGS[1]) if len(ARGS) > 1 else 1024
SAMP = int(ARGS[2]) if len(ARGS) > 2 else 48

MM = 0.001
L, Wd, T = 51*MM, 25.5*MM, 1.6*MM     # ESP32 DevKit board

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES*9/16)
sc.view_settings.look = 'AgX - Base Contrast'
sc.view_settings.exposure = -0.4
sc.cycles.max_bounces = 6

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.012, 0.013, 0.016, 1)

def mat(name, col, rough=0.4, metal=0.0, spec=0.5, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    return m

FR4   = mat('FR4',   (0.017, 0.028, 0.030), 0.34, 0.0, 0.55)
GOLD  = mat('Gold',  (0.86, 0.66, 0.31),    0.22, 1.0)
STEEL = mat('Steel', (0.55, 0.56, 0.58),    0.40, 1.0)
USBST = mat('USBSteel', (0.30, 0.31, 0.33), 0.44, 1.0)
PLAST = mat('Plastic',(0.013, 0.013, 0.015),0.52, 0.0)
WHITE = mat('Silk',  (0.80, 0.81, 0.80),    0.55, 0.0)
CHIP  = mat('Chip',  (0.030, 0.030, 0.033), 0.42, 0.0)

def box(name, sx, sy, sz, loc, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object; ob.name = name
    ob.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        md = ob.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2
        bpy.ops.object.modifier_apply(modifier=md.name)
    ob.data.materials.append(m)
    return ob

# --- PCB ---
box('pcb', L, Wd, T, (0, 0, 0), FR4, bevel=0.4*MM)

# --- ESP32-WROOM-32 module: PCB + shield can ---
mw, ml = 18*MM, 25.5*MM
box('mod_pcb', ml, mw, 0.8*MM, (L/2 - ml/2 - 1.5*MM, 0, T/2 + 0.4*MM), FR4, bevel=0.2*MM)
cx = L/2 - ml/2 - 1.5*MM
# shield can over the lower 2/3 of the module (antenna end stays open)
can_l = 17*MM
box('shield', can_l, mw - 0.6*MM, 2.6*MM, (cx + (ml - can_l)/2 - 1.0*MM, 0, T/2 + 0.8*MM + 1.3*MM), STEEL, bevel=0.25*MM)
# slight top inset so the can reads as stamped, not a solid block
box('shield_top', can_l - 1.6*MM, mw - 2.2*MM, 0.35*MM,
    (cx + (ml - can_l)/2 - 1.0*MM, 0, T/2 + 0.8*MM + 2.6*MM), STEEL, bevel=0.2*MM)
# antenna keep-out area: bare copper meander hint
for i in range(5):
    box('ant%d' % i, 1.0*MM, 0.35*MM, 0.12*MM,
        (cx + ml/2 - 4.2*MM, -mw/2 + 3.2*MM + i*2.0*MM, T/2 + 0.85*MM), GOLD, bevel=0.05*MM)

# --- pin headers: 2 rows of 15, 2.54 pitch ---
pitch = 2.54*MM
for side, y in (('a', -Wd/2 + 1.9*MM), ('b', Wd/2 - 1.9*MM)):
    box('hdr_' + side, 15*pitch, 2.54*MM, 2.5*MM,
        (-L/2 + 2.2*MM + 7*pitch, y, T/2 + 1.25*MM), PLAST, bevel=0.15*MM)
    for i in range(15):
        box('pin_%s%d' % (side, i), 0.64*MM, 0.64*MM, 3.2*MM,
            (-L/2 + 2.2*MM + i*pitch, y, T/2 + 1.0*MM), GOLD, bevel=0.05*MM)

# --- micro USB at the left end ---
box('usb', 7.6*MM, 5.6*MM, 2.6*MM, (-L/2 + 4.2*MM, 0, T/2 + 1.1*MM), USBST, bevel=0.35*MM)
box('usb_slot', 2.0*MM, 3.4*MM, 0.9*MM, (-L/2 + 0.9*MM, 0, T/2 + 1.1*MM), PLAST, bevel=0.1*MM)

# --- buttons ---
for nm, x in (('boot', -L/2 + 12.5*MM), ('en', -L/2 + 16.5*MM)):
    box(nm, 3.9*MM, 3.0*MM, 1.5*MM, (x, -Wd/2 + 6.0*MM, T/2 + 0.75*MM), PLAST, bevel=0.15*MM)
    box(nm + '_cap', 2.2*MM, 1.6*MM, 0.5*MM, (x, -Wd/2 + 6.0*MM, T/2 + 1.6*MM), STEEL, bevel=0.1*MM)

# --- a few SMD parts for scale ---
for i, (x, y, sx, sy) in enumerate([(-L/2 + 20*MM, 6.0*MM, 3.0, 2.4),
                                   (-L/2 + 24*MM, 6.0*MM, 2.0, 1.6),
                                   (-L/2 + 20*MM, -7.5*MM, 2.4, 2.0),
                                   (-L/2 + 26*MM, -7.5*MM, 3.4, 2.6)]):
    box('smd%d' % i, sx*MM, sy*MM, 0.55*MM, (x, y, T/2 + 0.28*MM), CHIP, bevel=0.06*MM)

# --- silkscreen labels ---
def label(txt, size, loc, rot=(0,0,0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = txt
    ob.data.size = size
    ob.data.extrude = 0.02*MM
    ob.data.align_x = 'CENTER'; ob.data.align_y = 'CENTER'
    ob.data.materials.append(WHITE)
    return ob

label('ESP32', 1.9*MM, (-L/2 + 12.0*MM, 0, T/2 + 0.02*MM))
label('BOOT', 1.1*MM, (-L/2 + 12.5*MM, -Wd/2 + 3.4*MM, T/2 + 0.02*MM))
label('EN',   1.1*MM, (-L/2 + 16.5*MM, -Wd/2 + 3.4*MM, T/2 + 0.02*MM))

# brushed steel on the shield can
def brush(ob, scale=900.0, strength=0.25):
    m = ob.data.materials[0]; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 6
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
for nm in ('shield', 'shield_top'):
    brush(bpy.data.objects[nm])

# --- camera ---
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 70
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
focus = bpy.data.objects.new('focus', None); sc.collection.objects.link(focus)
focus.location = (0, 0, 0.004)
cam_d.dof.focus_object = focus
cam.location = (-0.055, -0.105, 0.062)
tr = cam.constraints.new('TRACK_TO'); tr.target = focus
tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

def light(name, kind, energy, size, loc, col=(1,1,1)):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.size = size; d.color = col
    ob = bpy.data.objects.new(name, d); sc.collection.objects.link(ob); ob.location = loc
    c = ob.constraints.new('TRACK_TO'); c.target = focus
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return ob

light('key',  'AREA', 2.2, 0.55, (-0.20, -0.16, 0.16))
light('fill', 'AREA', 0.55, 0.80, ( 0.22, -0.10, 0.08), (0.72, 0.84, 1.0))
light('rim',  'AREA', 1.1, 0.45, ( 0.06,  0.20, 0.12), (0.85, 0.90, 1.0))

bpy.ops.wm.save_as_mainfile(filepath='/downloads/blender/lib/esp32-board.blend')
sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
t0 = time.time()
bpy.ops.render.render(write_still=True)
print('RENDER_OK %.1fs' % (time.time()-t0))

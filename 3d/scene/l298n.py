import bpy, math, sys, time
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT = ARGS[0] if ARGS else '/downloads/blender/renders/l298n-01.png'
RES = int(ARGS[1]) if len(ARGS) > 1 else 1024
SAMP = int(ARGS[2]) if len(ARGS) > 2 else 40
MM = 0.001; B = 43*MM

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

RED   = mat('PCBred',  (0.26, 0.016, 0.014), 0.30, 0.0, 0.6)
BLUE  = mat('BlueTerm',(0.010, 0.045, 0.22), 0.40, 0.0, 0.45)
BLACK = mat('BlackPl', (0.010, 0.010, 0.011), 0.48, 0.0, 0.4)
HS    = mat('Heatsink',(0.045, 0.046, 0.050), 0.40, 1.0)
ALU   = mat('Alu',     (0.66, 0.67, 0.69),    0.26, 1.0)
BRASS = mat('Brass',   (0.72, 0.55, 0.24),    0.26, 1.0)
DIO   = mat('Diode',   (0.018, 0.018, 0.020), 0.32, 0.0, 0.6)
CAP   = mat('Cap',     (0.026, 0.028, 0.032), 0.38, 0.0, 0.5)
SILK  = mat('Silk',    (0.80, 0.80, 0.78),    0.50, 0.0)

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

box('pcb', B, B, 1.6*MM, (0,0,0), RED, bevel=0.35*MM)
# heatsink block with fins
hs_w, hs_h = 20*MM, 17*MM
box('hs_base', hs_w, 3.2*MM, hs_h, (0, B/2 - 8.5*MM, 1.6*MM/2 + hs_h/2), HS, bevel=0.25*MM)
for i in range(9):
    box('fin%d' % i, 1.0*MM, 11*MM, hs_h*0.90,
        (-hs_w/2 + 1.3*MM + i*2.4*MM, B/2 - 8.5*MM - 7.0*MM, 1.6*MM/2 + hs_h*0.47), HS, bevel=0.12*MM)
box('chip', 17*MM, 3.4*MM, 4.4*MM, (0, B/2 - 11.2*MM, 1.6*MM/2 + 2.5*MM), BLACK, bevel=0.18*MM)
# terminal blocks
def terminal(name, x, y, ways, rot=0.0):
    w = ways*7.4*MM
    box(name, w, 8.4*MM, 8.2*MM, (x, y, 1.6*MM/2 + 4.1*MM), BLUE, bevel=0.28*MM, rot=(0,0,rot))
    for i in range(ways):
        ox = -w/2 + 3.7*MM + i*7.4*MM
        cyl(name+'_s%d' % i, 1.7*MM, 1.0*MM, (x+ox*math.cos(rot), y+ox*math.sin(rot), 1.6*MM/2 + 8.3*MM), BRASS, verts=20)
        cyl(name+'_h%d' % i, 0.85*MM, 1.3*MM, (x+ox*math.cos(rot), y+ox*math.sin(rot), 1.6*MM/2 + 8.5*MM), BLACK, verts=6)
terminal('term_a', -B/2 + 5.0*MM, 0, 3, math.radians(90))
terminal('term_b',  B/2 - 5.0*MM, 0, 3, math.radians(90))
terminal('term_p',  0, -B/2 + 5.0*MM, 2, 0)
# capacitors
for nm, x, y in (('cap1', -5.5*MM, -4.0*MM), ('cap2', 6.0*MM, -9.5*MM)):
    cyl(nm, 3.9*MM, 11*MM, (x, y, 1.6*MM/2 + 5.5*MM), CAP, bevel=0.25*MM)
    cyl(nm+'_t', 3.9*MM, 0.5*MM, (x, y, 1.6*MM/2 + 11.1*MM), ALU, bevel=0.08*MM)
# diodes
for i in range(4):
    for s, y in ((0, -14.0*MM), (1, 13.0*MM)):
        cyl('d%d_%d' % (s,i), 1.3*MM, 5.0*MM, (-9*MM + i*6*MM, y, 1.6*MM/2 + 1.3*MM), DIO, verts=16, rot=(0, math.radians(90), 0))
        cyl('db%d_%d' % (s,i), 1.31*MM, 0.8*MM, (-9*MM + i*6*MM + 1.8*MM, y, 1.6*MM/2 + 1.3*MM), ALU, verts=16, rot=(0, math.radians(90), 0))
# logic header
box('hdr', 10.2*MM, 2.54*MM, 2.5*MM, (0, 7.5*MM, 1.6*MM/2 + 1.25*MM), BLACK, bevel=0.14*MM)
for i in range(4):
    box('hp%d' % i, 0.64*MM, 0.64*MM, 3.0*MM, (-3.81*MM + i*2.54*MM, 7.5*MM, 1.6*MM/2 + 1.1*MM), BRASS, bevel=0.04*MM)
# corner holes
for sx in (-1,1):
    for sy in (-1,1):
        cyl('h%d%d' % (sx,sy), 1.5*MM, 2.4*MM, (sx*(B/2 - 2.8*MM), sy*(B/2 - 2.8*MM), 0), ALU, verts=20)
# silkscreen
def label(txt, size, loc, rot=(0,0,0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object; ob.data.body = txt; ob.data.size = size
    ob.data.extrude = 0.015*MM; ob.data.align_x='CENTER'; ob.data.align_y='CENTER'
    ob.scale = (-1,1,1); ob.data.materials.append(SILK); return ob
label('L298N', 3.0*MM, (0, -2.5*MM, 1.6*MM/2 + 0.02*MM))
label('OUT1 OUT2 OUT3 OUT4', 0.9*MM, (0, 10.5*MM, 1.6*MM/2 + 0.02*MM))

# camera + lights
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 62
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 11.0
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
focus = bpy.data.objects.new('focus', None); sc.collection.objects.link(focus)
focus.location = (0, 0, 0.008)
cam_d.dof.focus_object = focus
cam.location = (-0.046, -0.092, 0.088)
tr = cam.constraints.new('TRACK_TO'); tr.target = focus
tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def light(name, energy, size, loc, col=(1,1,1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = col
    ob = bpy.data.objects.new(name, d); sc.collection.objects.link(ob); ob.location = loc
    c = ob.constraints.new('TRACK_TO'); c.target = focus
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'; return ob
light('key',  2.0, 0.50, (-0.20, -0.16, 0.17))
light('fill', 0.5, 0.80, ( 0.23, -0.11, 0.09), (0.72,0.84,1.0))
light('rim',  1.1, 0.40, ( 0.05,  0.20, 0.12), (0.85,0.90,1.0))

bpy.ops.wm.save_as_mainfile(filepath='/downloads/blender/lib/l298n.blend')
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER_OK %.1fs' % (time.time()-t0))

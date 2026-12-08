import bpy, bmesh, math, random, sys
from mathutils import Vector

OUT = sys.argv[-3] if len(sys.argv) > 3 else "/tmp/motor.png"
W = int(sys.argv[-2]) if len(sys.argv) > 3 else 1000
S = int(sys.argv[-1]) if len(sys.argv) > 3 else 40
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = S
sc.cycles.use_denoising = True
sc.render.resolution_x = W
sc.render.resolution_y = int(W * 0.56)
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'

def mat(name, base, rough=0.5, metal=0.0, spec=0.5, bump=0.0, bscale=200.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if bump:
        tex = m.node_tree.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = bscale
        tex.inputs["Detail"].default_value = 6.0
        bp = m.node_tree.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.0004
        m.node_tree.links.new(tex.outputs["Fac"], bp.inputs["Height"])
        m.node_tree.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

YELLOW = mat("wheel_yellow", (0.62, 0.44, 0.06), 0.42, 0.0, 0.5, 0.35, 320)
RUBBER = mat("tread_rubber", (0.030, 0.030, 0.033), 0.78, 0.0, 0.3, 0.5, 420)
STEEL  = mat("motor_can", (0.42, 0.43, 0.44), 0.34, 1.0, 0.5, 0.05, 900)
BRASS  = mat("brass", (0.62, 0.46, 0.16), 0.30, 1.0)
NYLON  = mat("nylon_white", (0.80, 0.80, 0.78), 0.52, 0.0, 0.5, 0.1, 500)
COPPER = mat("copper", (0.68, 0.35, 0.20), 0.35, 1.0)
PLASTIC_BLACK = mat("plastic_black", (0.045, 0.045, 0.048), 0.55, 0.0, 0.45, 0.15, 600)
TIN = mat("tin", (0.72, 0.72, 0.70), 0.28, 1.0)

def cube(name, size, loc, rot=(0,0,0), bevel=0.0, seg=2, m=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    if m: ob.data.materials.append(m)
    return ob

def cyl(name, r, d, loc, rot=(0,0,0), verts=64, m=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.object; ob.name = name
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL'); md.width = bevel; md.segments = 2
    if m: ob.data.materials.append(m)
    return ob

# ---- wheel: 65 mm dia, 26 mm wide, treaded
WHEEL_R = 0.0325
WHEEL_W = 0.026
wx = 0.0
wy = 0.0
wz = WHEEL_R
# hub body (yellow), slight dish
hub = cyl("hub", WHEEL_R - 0.0035, WHEEL_W - 0.004, (wx, wy, wz), rot=(math.pi/2, 0, 0), m=YELLOW, bevel=0.0006)
# outer tread ring: black rubber with lugs
bpy.ops.mesh.primitive_torus_add(major_radius=WHEEL_R - 0.0025, minor_radius=0.0055,
                                 location=(wx, wy, wz), rotation=(math.pi/2, 0, 0),
                                 major_segments=96, minor_segments=24)
ring = bpy.context.object; ring.name = "tread"; ring.data.materials.append(RUBBER)
ring.scale = (1, 1, 1)
# tread lugs around the rim
for i in range(28):
    a = i * 2 * math.pi / 28
    lug = cube("lug%d" % i, (0.0055, WHEEL_W - 0.003, 0.0035),
               (wx + (WHEEL_R - 0.001) * math.cos(a), wy + (WHEEL_R - 0.001) * math.sin(a), wz),
               rot=(0, 0, a), bevel=0.0006, m=RUBBER)
# spokes on the outer face
for i in range(6):
    a = i * math.pi / 3
    sp = cube("spoke%d" % i, (0.010, 0.0016, WHEEL_W * 0.35),
              (wx + 0.014 * math.cos(a), wy + 0.014 * math.sin(a), wz),
              rot=(0, 0, a), bevel=0.0003, m=YELLOW)
# inner face recess ring
cyl("hub_ring", 0.0125, 0.002, (wx, wy - WHEEL_W/2 + 0.0008, wz), rot=(math.pi/2,0,0), m=YELLOW, bevel=0.0004)
# axle hole + shaft
cyl("axle", 0.0015, 0.030, (wx, wy, wz), rot=(math.pi/2,0,0), verts=24, m=STEEL)
# ---- TT gearbox motor: body 70 x 46 x 18 mm, shaft 5.4 mm dia
mx = 0.0
my = -(WHEEL_W/2 + 0.030)
mz = wz
body = cube("motor_body", (0.046, 0.070, 0.018), (mx, my, mz), bevel=0.0012, m=STEEL)
# gearbox housing (yellow-ish plastic on TT motors is the gearbox cover)
gb = cube("gearbox", (0.046, 0.022, 0.018), (mx, my + 0.046, mz), bevel=0.0010, m=NYLON)
# shaft housing boss
cyl("boss", 0.0055, 0.010, (mx, my + 0.060, mz), rot=(math.pi/2,0,0), m=NYLON, bevel=0.0004)
# output shaft, D-flat
cyl("shaft", 0.0027, 0.016, (mx, my + 0.068, mz), rot=(math.pi/2,0,0), verts=32, m=STEEL)
cube("shaft_flat", (0.0012, 0.016, 0.0054), (mx - 0.0022, my + 0.068, mz), m=STEEL)
# terminals
for i, sx in enumerate((-0.010, 0.010)):
    cube("term%d" % i, (0.0035, 0.0012, 0.010), (mx + sx, my - 0.0355, mz + 0.001), m=TIN)
# can seams / rivets
for i in range(4):
    a = math.pi/2 + i*math.pi/2
    cyl("rivet%d" % i, 0.0011, 0.0012, (mx + 0.0231*math.cos(a), my - 0.030 + 0.0, mz + 0.0091), m=TIN)
# wires from terminals
for i, sx in enumerate((-0.010, 0.010)):
    for j in range(6):
        t = j / 5.0
        cyl("w%d_%d" % (i, j), 0.0009, 0.0011,
            (mx + sx + 0.0012*t, my - 0.037 - 0.0011*j, mz + 0.004 + 0.0006*j),
            rot=(0.5, 0, 0), verts=12, m=COPPER if i == 0 else TIN)

# ---- ground
bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
gp = bpy.context.object
gm = mat("ground", (0.055, 0.056, 0.060), 0.62, 0.0, 0.4, 0.25, 900)
gp.data.materials.append(gm)

# ---- camera
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 100
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
target = Vector((0.0, my + 0.02, wz * 0.92))
cam.location = target + Vector((0.085, -0.135, 0.062))
d = (target - cam.location)
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = d.length
cam_data.dof.aperture_fstop = 8.0
sc.camera = cam

# ---- lights
def area(name, loc, size, power, rot_to=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size
    ld.energy = power
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    sc.collection.objects.link(o)
    if rot_to is not None:
        dd = (Vector(rot_to) - o.location)
        o.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()
    return o
area("key", (-0.16, -0.18, 0.20), 0.22, 34, (0, 0, 0.03))
area("fill", (0.20, -0.06, 0.10), 0.26, 10, (0, 0, 0.03))
area("rim", (0.06, 0.18, 0.14), 0.20, 18, (0, 0, 0.02))
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.045, 0.048, 0.055, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55

sc.render.filepath = OUT
bpy.ops.wm.save_as_mainfile(filepath="/downloads/blender/lib/motor.blend")
bpy.ops.render.render(write_still=True)
print("DONE", OUT)

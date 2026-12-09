"""TT gearmotor + 65 mm yellow wheel, rebuilt from a proper product reference.

Reference set (saved in 3d/ref/wheel/):
  motor_tbd.jpg  - 4096 px product shot of the exact part, wheel 3/4 from the tyre
                   side (tread and gearbox moulding readable)
  t2.jpg         - face-on wheel, wheel fills the frame (rim spoke geometry)
  motor_eh.jpg   - 3/4 face view with the motor in shot

Dimensions (standard part, cross-checked against the reference proportions):
  wheel 65 mm OD x 26 mm wide, yellow rim 56 mm OD, 5 spokes, 5 open windows,
  hub boss 14 mm with a D bore, rubber sleeve 4.5 mm thick with a staggered lug tread.
  gearbox 36 x 44 x 22 mm, motor can 20 mm x 26 mm, shaft 5.4 mm with two flats,
  double shaft, total length 70 mm from the wheel centre.

  blender -b -P motor_hw.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, importlib.util
from mathutils import Vector, Matrix

# the shared look lives beside these scripts so a fresh clone can build without
# anything outside the repo; the old absolute path is only a fallback
import os as _os
_ml = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "matlib.py")
if not _os.path.exists(_ml):
    _ml = "/downloads/blender/matlib.py"
spec = importlib.util.spec_from_file_location("matlib", _ml)
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--")+1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
M = {}

R_TYRE = 32.5 * MM
R_RIM = 25.8 * MM          # rim lip OD
W_WHEEL = 26.0 * MM
R_HUB = 6.2 * MM
SPOKES = 5
N_LUG = 30                 # tread lugs around the circumference

GB_L, GB_W, GB_T = 44.0 * MM, 36.0 * MM, 22.0 * MM
CAN_R, CAN_L = 10.0 * MM, 26.0 * MM
X_WHEEL_IN = W_WHEEL / 2   # +13


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.08, scale=700, aniso=0.0, coat=0.0, coatrough=0.08):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if metallic > 0.5:
        b.inputs["Anisotropic"].default_value = aniso or 0.35
    if coat > 0.0:
        for k, v in (("Coat Weight", coat), ("Coat Roughness", coatrough)):
            if k in b.inputs:
                b.inputs[k].default_value = v
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.55
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00015
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def mk_clear(name, hexcolor, alpha, rough=0.28):
    """Frosted translucent plastic: the metal can end reads through it."""
    m = mk(name, hexcolor, 0.0, rough, 0.03, 900)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Alpha"].default_value = alpha
    b.inputs["IOR"].default_value = 1.46
    for attr, val in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED"),
                      ("show_transparent_back", False)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


def init():
    # tyre: matte rubber, no procedural speckle (the tread blocks carry the detail)
    M["rubber"] = mk("wh_rubber", "#141416", 0.0, 0.82, 0.0, 2400)
    M["yellow"] = mk("wh_yellow", "#f4d400", 0.0, 0.30, 0.0, 1400)
    M["yellow_d"] = mk("wh_yellow_dark", "#dcbd00", 0.0, 0.38, 0.0, 1200)
    M["can"] = mk("wh_can", "#c9c9c6", 1.0, 0.26, 0.04, 1600, 0.30, coat=0.55, coatrough=0.06)
    M["cap"] = mk("wh_cap", "#17171a", 0.0, 0.45, 0.05, 900)
    M["cap_t"] = mk_clear("wh_cap_translucent", "#e6e8e6", 0.42, 0.30)
    M["tin"] = mk("wh_tin", "#bdbdb8", 1.0, 0.34, 0.04, 1500, coat=0.45, coatrough=0.10)
    M["shaft"] = mk("wh_shaft", "#d8d8d4", 1.0, 0.22, 0.03, 1600, coat=0.60, coatrough=0.04)
    M["white"] = mk("wh_white", "#e8e6e0", 0.0, 0.38, 0.04, 900)
    M["disc"] = mk("wh_disc", "#e9e9e4", 0.0, 0.30, 0.03, 1500)
    M["disc_d"] = mk("wh_disc_dark", "#cfcfca", 0.0, 0.40, 0.04, 1200)
    M["pcb"] = mk("wh_pcb", "#1c4f8c", 0.0, 0.45, 0.05, 1800)
    M["black"] = mk("wh_black", "#141416", 0.0, 0.42, 0.05, 1100)


def cube(name, dims, loc, rot=(0, 0, 0), bevel=0.0, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = dims
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = 2
    if mat:
        ob.data.materials.append(mat)
    return ob


def cyl(name, r, d, loc, rot=(0, 0, 0), verts=64, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.object
    ob.name = name
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = 2
    if mat:
        ob.data.materials.append(mat)
    return ob


def ring(name, r_in, r_out, x0, x1, mat, verts=96):
    """Annulus between r_in and r_out, axis along X, from x0 to x1."""
    ob = cyl(name, r_out, x1 - x0, ((x0 + x1) / 2, 0, 0), rot=(0, math.pi / 2, 0), verts=verts, mat=mat)
    cutter = cyl(name + "_c", r_in, (x1 - x0) + 0.002, ((x0 + x1) / 2, 0, 0),
                 rot=(0, math.pi / 2, 0), verts=verts)
    cut(ob, cutter)
    return ob


def cut(target, cutter):
    md = target.modifiers.new("cut", 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cutter
    md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def blade(name, r0, r1, w0, w1, x0, x1, mat, curve=0.20, segs=7):
    """Swept spoke blade: a curved plate from r0 to r1 in the wheel plane."""
    verts, faces = [], []
    for i in range(segs + 1):
        t = i / float(segs)
        r = r0 + (r1 - r0) * t
        w = w0 + (w1 - w0) * t
        ang = curve * (t ** 1.7)
        py, pz = r * math.sin(ang), r * math.cos(ang)
        ty, tz = math.cos(ang), -math.sin(ang)
        for x in (x0, x1):
            for sgn in (-1, 1):
                verts.append((x, py + sgn * (w / 2) * ty, pz + sgn * (w / 2) * tz))
    for i in range(segs):
        b = i * 4
        n = b + 4
        faces += [(b, b + 1, n + 1, n), (b + 2, b + 3, n + 3, n + 2),
                  (b + 1, b + 3, n + 3, n + 1), (b, b + 2, n + 2, n)]
    faces += [(0, 1, 3, 2), (segs * 4, segs * 4 + 1, segs * 4 + 3, segs * 4 + 2)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def place(ob, mtx):
    ob.matrix_world = mtx


def build_wheel():
    xf = -W_WHEEL / 2                      # outboard face
    xi = W_WHEEL / 2                       # inboard face
    # rubber sleeve: smooth carcass, then additive staggered lugs
    tyre_ob = ring("tyre", R_RIM - 0.6 * MM, R_TYRE - 1.5 * MM, xf, xi, M["rubber"], verts=160)
    R_LUG = R_TYRE - 1.5 * MM + 0.55 * MM
    pitch = 2 * math.pi / N_LUG
    for i in range(N_LUG):
        for side, dx in ((0, -6.6 * MM), (1, 6.6 * MM)):
            th = i * pitch
            base = 26.0 if side == 0 else -26.0
            tilt = (base if i % 2 == 0 else -base) * math.pi / 180.0
            lug = cube("lug%d_%d" % (i, side), (7.6 * MM, 3.9 * MM, 2.0 * MM),
                       (0, 0, 0), bevel=0.45 * MM, mat=M["rubber"])
            bpy.context.view_layer.objects.active = lug
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            mtx = (Matrix.Rotation(th, 4, 'X') @ Matrix.Translation((dx, 0, R_LUG))
                   @ Matrix.Rotation(tilt, 4, 'Z'))
            place(lug, mtx)
    for sx in (-1, 1):
        ring("shoulder%d" % sx, R_TYRE - 3.4 * MM, R_TYRE - 1.2 * MM,
             (xf if sx < 0 else xi - 3.2 * MM), (xf + 3.2 * MM if sx < 0 else xi), M["rubber"], verts=144)
    # rim: outboard lip, inboard lip, spokes, hub
    ring("lip_out", R_RIM - 5.0 * MM, R_RIM, xf, xf + 6.5 * MM, M["yellow"], verts=192)
    ring("lip_in", R_RIM - 5.0 * MM, R_RIM, xi - 6.5 * MM, xi, M["yellow"], verts=192)
    for i in range(SPOKES):
        th = i * 2 * math.pi / SPOKES
        b = blade("spoke%d" % i, R_HUB - 1.0 * MM, R_RIM - 3.6 * MM,
                  7.6 * MM, 11.5 * MM, xf + 0.6 * MM, xf + 5.2 * MM, M["yellow"], curve=0.13)
        b.rotation_euler = (th, 0, 0)
        # rib sits on the outboard face of the blade
        for o in b.children:
            pass
    ring("hub_ring", R_HUB, R_HUB + 1.6 * MM, xf + 0.2 * MM, xf + 1.6 * MM, M["yellow"], verts=160)
    # hub boss + D bore
    hub = cyl("hub", R_HUB, 12.0 * MM, (xf + 6.0 * MM, 0, 0), rot=(0, math.pi / 2, 0),
              verts=160, mat=M["yellow"], bevel=0.5 * MM)
    bore = cyl("bore", 2.8 * MM, 16 * MM, (0, 0, 0), rot=(0, math.pi / 2, 0), verts=96)
    flat = cube("flat", (16 * MM, 0.7 * MM, 5.9 * MM), (0, 0, 2.35 * MM))
    cut(hub, bore)
    cut(hub, flat)


def build_motor():
    """1:48 TT gearbox, dual shaft, encoder disc + IR sensor.

    Dimensions from the dimensioned drawing on the Makers Electronics product page
    (3d/ref/encoder/motor_dual_4.jpg): gearbox 18.8 thick along the axle, 22.5 wide,
    shaft 11.2 from the top face and 31.8 from the lower mounting-hole row, 64.2 overall
    to the end of the can; shaft 5.4 mm with two flats, protruding 7.9 (wheel side) and
    9.8 (rear side), boss 7.2 x 3.6 at each face.
    The can axis is PERPENDICULAR to the axle (see motor_dual_1.jpg), in line with the
    gearbox's long axis: the gearbox runs from +11.2 to -32 along that axis, the can
    beyond it. Local frame: axle along x, +x inboard toward the chassis centre.
    """
    X0, X1 = 18.0 * MM, 36.8 * MM          # gearbox faces: outboard, inboard
    XC = (X0 + X1) / 2
    Y_TOP, Y_BOT = 11.2 * MM, -32.0 * MM   # gearbox along the can axis
    HZ = 11.25 * MM                        # half of the 22.5 mm width
    CAN_L = 21.0 * MM
    Y_CAN = Y_BOT - CAN_L                  # -53
    CAN_R = 11.25 * MM
    # gearbox body, chamfered on the two long edges
    gb = cube("gearbox", (X1 - X0, Y_TOP - Y_BOT, 2 * HZ),
              (XC, (Y_TOP + Y_BOT) / 2, 0), bevel=0.9 * MM, mat=M["yellow"])
    for sy in (-1, 1):
        ch = cube("gb_ch%d" % (sy + 1), ((X1 - X0) + 6 * MM, 12 * MM, 12 * MM),
                  (XC, Y_TOP + 2.2 * MM, sy * (HZ + 1.2 * MM)), rot=(math.pi / 4, 0, 0))
        cut(gb, ch)
    # rounded shoulder at the output end and the ring round the shaft boss
    for sy in (-1, 1):
        cyl("gb_round%d" % (sy + 1), 4.2 * MM, (X1 - X0) - 2.0 * MM,
            (XC, Y_TOP - 1.0 * MM, sy * (HZ - 4.2 * MM)),
            rot=(0, math.pi / 2, 0), verts=48, mat=M["yellow"])
    cyl("gb_ring", 7.6 * MM, 2.2 * MM, (X0 + 1.1 * MM, 0, 0),
        rot=(0, math.pi / 2, 0), verts=64, mat=M["yellow"], bevel=0.4 * MM)
    # two pin bosses and the 17.5 mm mounting-hole pair on the large face
    for sz in (-1, 1):
        cyl("gb_pin%d" % (sz + 1), 1.6 * MM, 4.0 * MM,
            (XC + 1.0 * MM, Y_BOT + 1.2 * MM, sz * 9.0 * MM),
            rot=(0, math.pi / 2, 0), verts=24, mat=M["yellow"])
    for sz in (-1, 1):
        cut(gb, cyl("gh%d" % (sz + 1), 0.95 * MM, (X1 - X0) + 4 * MM,
                    (XC, Y_BOT + 0.0 * MM, sz * 8.75 * MM), rot=(0, math.pi / 2, 0), verts=24))
    # moulded rib down the middle of the outer face
    cube("gb_spine", (1.6 * MM, (Y_TOP - Y_BOT) * 0.62, 8.0 * MM),
         (X1 - 0.8 * MM, (Y_TOP + Y_BOT) / 2, 0), bevel=0.4 * MM, mat=M["yellow"])
    # motor can: perpendicular to the axle, in line with the gearbox long axis
    cyl("can", CAN_R, CAN_L, (XC, Y_BOT - CAN_L / 2, 0), rot=(math.pi / 2, 0, 0),
        verts=64, mat=M["can"])
    # translucent end cap over the can end (motor_dual_1.jpg): the brushed metal
    # can end and the black terminal block read through the frosted plastic.
    cyl("can_cap", CAN_R + 0.45 * MM, 4.2 * MM, (XC, Y_CAN - 1.6 * MM, 0),
        rot=(math.pi / 2, 0, 0), verts=64, mat=M["cap_t"], bevel=0.7 * MM)
    cube("term_block", (5.6 * MM, 2.6 * MM, 3.4 * MM),
         (XC, Y_CAN - 1.3 * MM, 0), bevel=0.3 * MM, mat=M["cap"])
    for sz in (-1, 1):
        cyl("term%d" % (sz + 1), 0.55 * MM, 3.6 * MM,
            (XC + sz * 1.8 * MM, Y_CAN - 2.6 * MM, 0),
            rot=(math.pi / 2, 0, 0), verts=20, mat=M["tin"])
    # output shaft: 3.6 boss then 5.4 with two flats, 7.9 out of the face
    cyl("boss_w", 3.6 * MM, 3.6 * MM, (X0 - 1.8 * MM, 0, 0), rot=(0, math.pi / 2, 0),
        verts=48, mat=M["shaft"], bevel=0.3 * MM)
    ax = cyl("shaft_w", 2.7 * MM, 7.9 * MM, (X0 - 3.95 * MM, 0, 0), rot=(0, math.pi / 2, 0),
             verts=48, mat=M["shaft"])
    for sz in (-1, 1):
        cut(ax, cube("axf%d" % (sz + 1), (12 * MM, 12 * MM, 0.7 * MM),
                     (X0 - 4.0 * MM, 0, sz * 2.35 * MM)))
    # rear shaft (encoder end): 9.8 out of the back face
    cyl("boss_r", 3.6 * MM, 3.6 * MM, (X1 + 1.8 * MM, 0, 0), rot=(0, math.pi / 2, 0),
        verts=48, mat=M["shaft"], bevel=0.3 * MM)
    ar = cyl("shaft_r", 2.7 * MM, 9.8 * MM, (X1 + 4.9 * MM, 0, 0), rot=(0, math.pi / 2, 0),
             verts=48, mat=M["shaft"])
    for sz in (-1, 1):
        cut(ar, cube("arf%d" % (sz + 1), (12 * MM, 12 * MM, 0.7 * MM),
                     (X1 + 5.0 * MM, 0, sz * 2.35 * MM)))
    build_encoder(X1)


DISC_R = 13.0 * MM
DISC_X = 46.0 * MM          # disc plane, on the rear shaft
DISC_T = 1.5 * MM
N_SLOT = 20


def build_encoder(x1):
    """26 mm / 20 slot disc on the rear shaft + 4-pin IR sensor board straddling it."""
    # disc: annulus, 20 radial slots, hub
    d = cyl("encoder_disc", DISC_R, DISC_T, (DISC_X, 0, 0), rot=(0, math.pi / 2, 0),
            verts=128, mat=M["disc"])
    cut(d, cyl("dc", 2.4 * MM, DISC_T + 2 * MM, (DISC_X, 0, 0), rot=(0, math.pi / 2, 0), verts=48))
    for i in range(N_SLOT):
        th = i * 2 * math.pi / N_SLOT
        c = cube("sl%d" % i, (DISC_T + 2 * MM, 1.7 * MM, 6.0 * MM), (DISC_X, 0, 0))
        c.rotation_euler = (th, 0, 0)
        c.location = (DISC_X, -9.6 * MM * math.sin(th), 9.6 * MM * math.cos(th))
        bpy.context.view_layer.update()
        cut(d, c)
    cyl("encoder_hub", 4.4 * MM, 4.4 * MM, (DISC_X, 0, 0), rot=(0, math.pi / 2, 0),
        verts=48, mat=M["disc_d"], bevel=0.4 * MM)
    # sensor board: 12 wide along the axle, 30 long, tipped 16 deg down so the board's
    # outer edge lands flat on the gearbox back face and clears the can.
    ang = math.radians(0.0)   # level: the board clears the can in y, so no tilt is needed
    R = 13.0 * MM                      # the board starts at the disc rim
    ca, sa = math.cos(ang), math.sin(ang)

    def bpos(u, v, w):
        """board coords -> part coords: u along the length from the rim, v across the
        width, w through the thickness."""
        return (DISC_X + v,
                -R * ca - u * ca - w * sa,
                -R * sa - u * sa + w * ca)

    cube("enc_pcb", (12.0 * MM, 30.0 * MM, 1.6 * MM), bpos(15.0 * MM, 0, 0),
         rot=(ang, 0, 0), bevel=0.3 * MM, mat=M["pcb"])
    for sx in (-1, 1):
        # towers straddle the board symmetrically in height: the disc enters the gap
        # between them in x, so this keeps the module identical whichever way round it
        # is glued to the motor, and both sides of the car read the same
        cube("enc_tower%d" % (sx + 1), (3.8 * MM, 6.5 * MM, 9.0 * MM),
             bpos(3.25 * MM, sx * 4.0 * MM, 0.0), rot=(ang, 0, 0),
             bevel=0.35 * MM, mat=M["black"])
    cube("enc_ic", (3.0 * MM, 4.0 * MM, 1.2 * MM), bpos(13.0 * MM, -2.6 * MM, 1.4 * MM),
         rot=(ang, 0, 0), mat=M["black"])
    for i, uu in enumerate((9.5, 17.0)):
        cube("enc_res%d" % i, (1.6 * MM, 2.0 * MM, 0.6 * MM),
             bpos(uu * MM, 3.4 * MM, 1.1 * MM), rot=(ang, 0, 0), mat=M["black"])
    for i in range(4):
        cube("enc_pin%d" % i, (0.64 * MM, 5.5 * MM, 0.64 * MM),
             bpos(27.6 * MM, (-2.1 + i * 1.4) * MM, -0.5 * MM), rot=(ang, 0, 0), mat=M["tin"])


def build():
    build_wheel()
    build_motor()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = W
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0

    init()
    build()
    bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    print('BOUNDS', tuple(round(v, 4) for v in mn), tuple(round(v, 4) for v in mx))
    ctr = (mn + mx) / 2
    size = max(mx - mn)

    ml.setup_world(sc, 0.60)
    w = sc.world
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD':
            nt.nodes.remove(n)
    _out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    _bg = nt.nodes.new("ShaderNodeBackground")
    _bg.inputs[0].default_value = (0.97, 0.97, 0.96, 1.0)
    _bg.inputs[1].default_value = 1.25
    nt.links.new(_bg.outputs[0], _out.inputs[0])

    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 2.6)), (size * 2.0, size * 2.0), 1.05, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.4, size * 1.2)), (size * 1.7, size * 1.1), 0.50, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.2, size * 0.5, size * 1.1)), (size * 1.3, size * 0.9), 0.32, ctr)
    ml.frame(sc, ctr, size, elev=0.45, side=-0.62, front=-0.80, dist=2.95, lens=85, fstop=16)

    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()

"""L298N HW-095, third pass: photo parity against 3d/refs/l298n-reference.png.

Everything here is measured off the photograph rather than a generic board:

  - the camera is solved from the photo's four board corners (homography ->
    intrinsics and extrinsics), so the render is the same view, same lens,
    same framing, not an eyeballed three-quarter
  - the layout was read off a rectified top-down warp of the photo and is
    written below in board millimetres (x right, v down from the top edge)
  - the heatsink is the extrusion the photo shows: a finned block along the
    back edge with the chip's tab bolted to its front face and the body
    hanging forward on fifteen legs
  - caps are bare aluminium cans with the value printed on the can top
  - eight SMA diodes with cathode bands, M7 print and silk brackets
  - solder fillets on every pad, vias, copper under the mask, worn edge

  blender -b -P l298n_hw095.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, os, importlib.util
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ML = os.path.join(HERE, "matlib.py")
if not os.path.exists(ML):
    ML = "/downloads/blender/matlib.py"
spec = importlib.util.spec_from_file_location("matlib", ML)
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

a = sys.argv[sys.argv.index("--") + 1:]
OUT, W, S = a[0], int(a[1]), int(a[2])

MM = 0.001
BOARD = 43.0
T = 1.6
TOP = T
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"

# camera, solved from the photo (see docstring). Blender frame: x right,
# y = 43 - v (up the photo), z out of the board.
CAM_C = Vector((24.8322, 43.0 - 27.0463, 71.0771)) * MM
CAM_R = Matrix(((0.99540992, 0.08734420, -0.03911629),
                (0.08629821, -0.99588481, -0.02767796),
                (-0.04137283, 0.02417525, -0.99885126)))
CAM_LENS = 54.166
RES_Y = 1100


def P(x, v, z=0.0):
    """board millimetres (x right, v down the photo, z up) -> blender metres"""
    return (x * MM, (BOARD - v) * MM, z * MM)


M = {}


def srgb(h):
    return ml.srgb(h)


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.06, scale=700, var=0.0, spec=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except Exception:
        pass
    if metallic > 0.5:
        try:
            b.inputs["Anisotropic"].default_value = 0.3
        except Exception:
            pass
    if coat:
        try:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Coat Roughness"].default_value = 0.16
        except Exception:
            pass
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.62
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00008
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if var:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = scale * 0.1
        n2.inputs["Detail"].default_value = 5.0
        rng = nt.nodes.new("ShaderNodeMapRange")
        rng.inputs["To Min"].default_value = max(0.02, rough - var)
        rng.inputs["To Max"].default_value = rough + var
        nt.links.new(n2.outputs["Fac"], rng.inputs["Value"])
        nt.links.new(rng.outputs["Result"], b.inputs["Roughness"])
    return m


def init():
    # solder mask over copper: deep red, slight satin, uneven
    M["mask"] = mk("mask_red", "#8e1a28", 0.0, 0.50, 0.05, 340, var=0.09, spec=0.22)
    M["mask2"] = mk("mask_over_copper", "#9c2130", 0.0, 0.44, 0.04, 420, var=0.06, spec=0.24)
    M["cop"] = mk("copper_under_mask", "#7d1a27", 0.0, 0.62, 0.02, 520, var=0.04, spec=0.10)
    M["ink"] = mk("silk_ink", "#e9e7e1", 0.0, 0.5, 0.02, 1200)
    M["inkworn"] = mk("silk_ink_worn", "#cfcac2", 0.0, 0.55, 0.02, 1200)
    M["anod"] = mk("anodised_black", "#2a2724", 0.55, 0.36, 0.05, 900, var=0.10, coat=0.22)
    M["anod_d"] = mk("anodised_dark", "#1e1c1a", 0.45, 0.40, 0.05, 900, coat=0.16)
    M["blue"] = mk("nylon_blue", "#0f3468", 0.0, 0.46, 0.05, 620, var=0.06, spec=0.30, coat=0.18)
    M["steel"] = mk("steel_screw", "#8a8c8e", 1.0, 0.36, 0.03, 1400, var=0.10)
    M["tin"] = mk("solder_tin", "#b6b7b4", 1.0, 0.30, 0.05, 1600)
    M["tin_d"] = mk("tin_dull", "#9a9b98", 1.0, 0.42, 0.05, 1600)
    M["alu"] = mk("alu_bright", "#c6c7c2", 1.0, 0.24, 0.03, 900, var=0.06)
    M["alu_top"] = mk("alu_can_top", "#a2a39e", 1.0, 0.46, 0.06, 700, var=0.10)
    M["epoxy"] = mk("epoxy_black", "#0c0c10", 0.0, 0.52, 0.02, 900, spec=0.32)
    M["epoxy2"] = mk("epoxy_dark", "#14141a", 0.0, 0.48, 0.03, 900, spec=0.35)
    M["print"] = mk("print_dark", "#141416", 0.0, 0.66, 0.02, 1200)
    M["printgrey"] = mk("print_grey", "#7d7f80", 0.0, 0.6, 0.02, 1200)
    M["fr4"] = mk("fr4_edge", "#b9a184", 0.0, 0.55, 0.05, 800)
    M["hole"] = mk("hole_dark", "#050506", 0.0, 0.8, 0.0)
    M["tan"] = mk("ceramic_tan", "#8d6b4a", 0.0, 0.5, 0.04, 900)
    M["tab"] = mk("tab_metal", "#d6cdbe", 0.45, 0.34, 0.02, 1300)
    M["scuff"] = mk("mask_scuff", "#b05460", 0.0, 0.30, 0.03, 900)
    M["dust"] = mk("dust", "#2b2721", 0.0, 0.72, 0.05, 1400)
    M["steel_d"] = mk("steel_dark", "#7a7d80", 0.92, 0.33, 0.03, 1400, var=0.12)
    M["green"] = mk("smd_green", "#3f6b3a", 0.0, 0.45, 0.04, 900)


def cube(name, size, loc, rotz=0.0, bevel=0.0, mat=None, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rotz))
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = seg
        md.limit_method = 'ANGLE'
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=md.name)
    if mat:
        ob.data.materials.append(mat)
    return ob


def cyl(name, r, d, loc, rot=(0, 0, 0), verts=48, mat=None, bevel=0.0):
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


def cut(target, cutter):
    md = target.modifiers.new("cut", 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.solver = 'EXACT'
    md.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


_font = None


def font():
    global _font
    if _font is None:
        try:
            _font = bpy.data.fonts.load(FONT)
        except Exception:
            _font = None
    return _font


def text(body, cap_mm, loc, rotz=0.0, mat=None, track=1.0, roty=0.0):
    """raised silk: cap_mm is the cap height, not the em size"""
    cu = bpy.data.curves.new(name="txt", type='FONT')
    cu.body = body
    cu.size = (cap_mm / 0.70) * MM
    cu.extrude = 0.000012
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = track
    f = font()
    if f:
        cu.font = f
    ob = bpy.data.objects.new("silk_" + body[:12], cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0, roty, rotz)
    if mat:
        ob.data.materials.append(mat)
    return ob


def fillet(name, r, d, loc, mat, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=d, location=loc,
                                     rotation=rot, major_segments=24, minor_segments=8)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    ob.data.materials.append(mat)
    return ob


def line(name, x0, v0, x1, v1, w, z, mat, thick=0.02):
    """silk line on the board between two points in board mm"""
    dx, dy = (x1 - x0), (v1 - v0)
    ln = math.hypot(dx, dy) * MM
    ang = math.atan2(-dy, dx)
    cx, cv = (x0 + x1) / 2, (v0 + v1) / 2
    return cube(name, (ln, w * MM, thick * MM), P(cx, cv, z), rotz=ang, mat=mat)


def rect(name, x0, v0, x1, v1, w, z, mat, thick=0.02):
    line(name + "_n", x0, v0, x1, v0, w, z, mat, thick)
    line(name + "_s", x0, v1, x1, v1, w, z, mat, thick)
    line(name + "_w", x0, v0, x0, v1, w, z, mat, thick)
    line(name + "_e", x1, v0, x1, v1, w, z, mat, thick)


def pad(name, x, v, sx, sv, z=TOP, mat=None, fil=0.0):
    """SMD pad: bright tin plate with a slight raised fillet on the edges"""
    p = cube(name, (sx * MM, sv * MM, 0.05 * MM), P(x, v, z + 0.025), mat=mat or M["tin"], bevel=0.01 * MM)
    if fil:
        cube(name + "_f", ((sx + fil) * MM, (sv + fil) * MM, 0.02 * MM), P(x, v, z + 0.008), mat=mat or M["tin"])
    return p


def build():
    init()

    # ------------------------------------------------ board
    pcb = cube("PCB", (BOARD * MM, BOARD * MM, T * MM), P(21.5, 21.5, T / 2), bevel=0.10 * MM, seg=3, mat=M["mask"])
    pcb.data.materials.append(M["fr4"])          # sides show the cut FR4
    pcb.data.materials[1] = M["fr4"]
    # assign side faces (normal not +Z / -Z) to the FR4 material
    for poly in pcb.data.polygons:
        if abs(poly.normal.z) < 0.5:
            poly.material_index = 1

    for sx in (-1, 1):
        for sv in (-1, 1):
            hx, hv = 21.5 + sx * 18.9, 21.5 + sv * 18.9
            cut(pcb, cyl("mh_cut", 1.30 * MM, T * 3, P(hx, hv, T / 2), verts=40))
            bpy.ops.mesh.primitive_torus_add(major_radius=1.62 * MM, minor_radius=0.32 * MM,
                                             location=P(hx, hv, TOP + 0.012), major_segments=48, minor_segments=10)
            ring = bpy.context.object
            ring.name = "mh_ring"
            ring.scale = (1, 1, 0.22)
            ring.data.materials.append(M["ink"])

    # ------------------------------------------------ copper under the mask
    traces = [
        # fan-out from the fifteen legs down to the blocks
        (12.3, 17.2, 12.3, 22.2, 0.6), (14.9, 17.2, 14.9, 21.0, 0.6),
        (17.5, 17.2, 17.5, 21.4, 0.6), (20.1, 17.2, 20.1, 21.2, 0.6),
        (22.7, 17.2, 22.7, 21.0, 0.6), (25.3, 17.2, 25.3, 21.4, 0.6),
        (27.9, 17.2, 27.9, 21.0, 0.6), (30.5, 17.2, 30.5, 21.4, 0.6),
        # power rails down the flanks
        (9.0, 18.0, 9.0, 24.2, 2.6), (34.2, 18.0, 34.2, 25.2, 2.6),
        (9.0, 24.2, 5.6, 24.2, 2.6), (34.2, 25.2, 38.4, 25.2, 2.4),
        # caps and regulator
        (19.6, 27.8, 19.6, 31.4, 3.2), (23.0, 25.2, 23.0, 28.2, 1.2),
        (30.6, 26.8, 30.6, 31.0, 1.6), (33.4, 31.0, 38.8, 31.0, 2.0),
        (38.6, 31.0, 38.6, 34.4, 1.4),
        # lower half
        (21.0, 34.0, 21.0, 38.0, 3.0), (12.6, 34.2, 12.6, 35.2, 3.0),
        (6.9, 34.0, 6.9, 35.2, 2.6), (2.2, 34.2, 2.2, 35.8, 3.4),
        (39.0, 34.6, 39.0, 38.0, 2.6), (2.2, 35.8, 6.4, 35.8, 2.4),
        # diode columns and a few signals
        (4.1, 19.6, 4.1, 21.4, 1.4), (38.9, 19.6, 38.9, 22.0, 1.4),
        (10.4, 20.4, 17.2, 20.4, 0.5), (24.0, 20.2, 30.2, 20.2, 0.5),
        (17.6, 29.6, 24.0, 29.6, 0.5), (11.4, 28.4, 16.6, 28.4, 0.5),
        (35.0, 35.6, 40.4, 35.6, 0.5), (7.2, 21.8, 7.2, 22.4, 1.2),
    ]
    for i, (x0, v0, x1, v1, w) in enumerate(traces):
        dx, dv = (x1 - x0), (v1 - v0)
        ln = math.hypot(dx, dv) * MM
        ang = math.atan2(-dv, dx)
        cube("trace%d" % i, (ln, w * MM, 0.05 * MM),
             P((x0 + x1) / 2, (v0 + v1) / 2, TOP + 0.012), rotz=ang,
             bevel=0.025 * MM, mat=M["cop"])

    # vias: dark barrels with a bright rim
    vias = [(7.6, 12.7), (7.9, 13.6), (7.5, 21.6), (8.2, 19.6), (10.6, 20.4), (17.9, 19.4),
            (20.6, 19.9), (24.2, 19.4), (28.0, 19.6), (31.8, 20.0), (33.4, 20.4),
            (36.2, 20.2), (39.6, 19.4), (41.2, 20.6), (33.9, 22.0), (34.4, 24.6),
            (22.6, 27.4), (22.4, 29.4), (20.9, 30.2), (18.0, 29.6), (17.4, 27.4),
            (10.2, 31.2), (9.4, 32.4), (13.4, 29.8), (15.6, 30.2), (19.0, 29.4),
            (21.8, 35.6), (23.4, 36.2), (19.2, 37.4), (16.0, 37.2), (11.0, 37.0),
            (3.4, 37.0), (5.0, 34.8), (2.2, 32.6), (40.6, 37.2), (37.4, 37.4),
            (35.6, 36.2), (30.6, 37.6), (27.4, 37.2), (33.0, 33.4), (25.0, 29.6)]
    for i, (x, v) in enumerate(vias):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.46 * MM, minor_radius=0.15 * MM,
                                         location=P(x, v, TOP + 0.014), major_segments=18, minor_segments=6)
        ring = bpy.context.object
        ring.name = "viaring%d" % i
        ring.scale = (1, 1, 0.30)
        ring.data.materials.append(M["cop"])
        cyl("via%d" % i, 0.27 * MM, 0.06 * MM, P(x, v, TOP + 0.016), verts=16, mat=M["hole"])

    # ------------------------------------------------ heatsink: finned extrusion
    HSX0, HSX1 = 5.5, 36.0
    HSV0, HSV1 = -1.3, 6.4
    HS_TOP = 18.0
    cube("hs_base", ((HSX1 - HSX0) * MM, (5.0 - HSV0) * MM, 1.6 * MM),
         P((HSX0 + HSX1) / 2, (HSV0 + 5.0) / 2, TOP + 0.8), bevel=0.10 * MM, mat=M["anod"])
    for i in range(7):
        x = 6.35 + i * 4.70
        cube("hs_fin%d" % i, (1.00 * MM, (5.0 - HSV0) * MM, (HS_TOP - 2.6) * MM),
             P(x, (HSV0 + 5.0) / 2, 2.6 + (HS_TOP - 2.6) / 2), bevel=0.34 * MM, seg=3, mat=M["anod"])
    # the two outer walls run forward past the fins, the chip sits between them
    for x0, x1 in ((HSX0, 6.9), (34.6, HSX1)):
        cube("hs_wall", ((x1 - x0) * MM, (13.4 - HSV0) * MM, (HS_TOP - 1.6) * MM),
             P((x0 + x1) / 2, (HSV0 + 13.4) / 2, 1.6 + (HS_TOP - 1.6) / 2), bevel=0.32 * MM, seg=3, mat=M["anod"])

    # ------------------------------------------------ Multiwatt15 bolted to the front face
    body_v0, body_v1 = 6.9, 11.5
    cube("chip_body", (21.2 * MM, (body_v1 - body_v0) * MM, 2.4 * MM),
         P(20.5, (body_v0 + body_v1) / 2, 4.4 + 1.2), bevel=0.12 * MM, mat=M["epoxy"])
    # the moulded lip along the top edge, the only bright line on the package
    cube("chip_lip", (21.0 * MM, 0.55 * MM, 0.40 * MM),
         P(20.5, body_v0 + 0.28, 4.4 + 2.4 - 0.20), bevel=0.07 * MM, mat=M["epoxy2"])
    # bright tab, clamped under a screw
    cube("chip_tab", (15.9 * MM, 1.70 * MM, 1.0 * MM), P(21.45, 5.80, 5.1), bevel=0.07 * MM, mat=M["tab"])
    cyl("tab_screw", 1.10 * MM, 0.60 * MM, P(21.45, 5.80, 5.75), verts=40, mat=M["tab"], bevel=0.03 * MM)
    for ang in (0.0, math.pi / 2):
        cube("tab_slot", (1.60 * MM, 0.34 * MM, 0.30 * MM), P(21.45, 5.80, 6.02), rotz=ang, mat=M["hole"])
    cyl("tab_washer", 1.50 * MM, 0.12 * MM, P(21.45, 5.80, 5.52), verts=40, mat=M["tab"])

    # fifteen legs from the package front edge down to their pads
    for i in range(15):
        x = 12.3 + i * 1.28
        # horizontal run out of the package
        cube("pin%d" % i, (0.52 * MM, 4.0 * MM, 0.26 * MM), P(x, 13.5, 4.55), mat=M["tin_d"])
        # the bend and the drop to the board
        cube("pind%d" % i, (0.52 * MM, 0.28 * MM, 2.9 * MM), P(x, 15.55, 3.10), mat=M["tin_d"])
        pad("pinpad%d" % i, x, 16.85, 0.85, 1.15, mat=M["tin"], fil=0.20)
        fillet("pinfil%d" % i, 0.34 * MM, 0.10 * MM, P(x, 16.0, TOP + 0.10), M["tin"], scale=(1, 1.4, 1))

    # ------------------------------------------------ silk around the chip
    line("chip_silk_n", 9.9, 12.55, 31.1, 12.55, 0.16, TOP + 0.02, M["inkworn"])
    line("chip_silk_w", 9.7, 6.5, 9.7, 12.6, 0.16, TOP + 0.02, M["inkworn"])
    line("chip_silk_e", 31.3, 6.5, 31.3, 12.6, 0.16, TOP + 0.02, M["inkworn"])

    # ------------------------------------------------ electrolytic capacitors
    for i, (cx, cv) in enumerate(((14.9, 25.3), (27.6, 33.5))):
        r, h = 3.42, 10.6
        # black plastic base, the can sits in it
        cyl("cap%d_base" % i, 4.00 * MM, 0.55 * MM, P(cx, cv, TOP + 0.27), verts=56, mat=M["epoxy"])
        # bare aluminium can, value printed on the top
        cyl("cap%d_can" % i, r * MM, h * MM, P(cx, cv, TOP + 0.5 + h / 2), verts=64, mat=M["alu_top"], bevel=0.10 * MM)
        # sleeve tube, its rim standing 0.5 mm proud of the can top: the far inner
        # wall is the dark crescent the photo shows on the far side of each cap
        # solid dark sleeve, stopping 0.6 mm short of the can top so the bare aluminium
        # rim still shows. The hollow tube version was cut away and the cap rendered as a
        # bare metal can, which reads as a part with its skin missing
        cyl("cap%d_sleeve" % i, (r + 0.30) * MM, (h - 0.6) * MM, P(cx, cv, TOP + 0.5 + (h - 0.6) / 2),
            verts=64, mat=M["epoxy2"], bevel=0.08 * MM)
        # vent score across the can top
        cube("cap%d_vent" % i, (1.9 * MM, 0.14 * MM, 0.03 * MM), P(cx, cv, TOP + 0.5 + h + 0.005), mat=M["print"])
        cube("cap%d_vent2" % i, (0.14 * MM, 1.9 * MM, 0.03 * MM), P(cx, cv, TOP + 0.5 + h + 0.005), mat=M["print"])
        # the value is printed on the sleeve, running up the side of the can, the way a
        # real electrolytic carries it. P() mirrors v (y = BOARD - v), so the face toward
        # the viewer is at v = cv + r, not cv - r: the first two attempts put the label on
        # the far side of the cap, behind it.
        text("220 35V", 1.40, P(cx, cv + (r + 0.30) + 0.14, TOP + 0.5 + h * 0.52),
             roty=-math.pi / 2, rotz=math.pi / 2, mat=M["ink"])
        for ang in (0.0, math.pi):
            pad("cap%dpad%d" % (i, int(ang)), cx + 4.5 * math.cos(ang + 0.5), cv + 4.5 * math.sin(ang + 0.5),
                1.6, 2.4, mat=M["tin"])
        fillet("cap%d_fil" % i, 3.55 * MM, 0.16 * MM, P(cx, cv, TOP + 0.06), M["tin"], scale=(1, 1, 0.5))
        fillet("cap%d_silk" % i, 4.10 * MM, 0.09 * MM, P(cx, cv, TOP + 0.012), M["ink"], scale=(1, 1, 0.22))

    # ------------------------------------------------ eight SMA diodes
    for i in range(4):
        v = 8.4 + i * 3.0
        for side, x, band in ((-1, 4.1, -1), (1, 38.9, 1)):
            tag = "D%d%s" % (i, "L" if side < 0 else "R")
            cube(tag + "_body", (4.25 * MM, 2.25 * MM, 2.15 * MM), P(x, v, TOP + 1.08),
                 bevel=0.12 * MM, mat=M["epoxy"])
            cube(tag + "_band", (0.62 * MM, 2.28 * MM, 2.18 * MM),
                 P(x + band * 1.62, v, TOP + 1.09), bevel=0.06 * MM, mat=M["steel"])
            for e in (-1, 1):
                pad(tag + "_pad%d" % e, x + e * 2.5, v, 1.15, 1.9, mat=M["tin"], fil=0.2)
                fillet(tag + "_fil%d" % e, 0.30 * MM, 0.09 * MM, P(x + e * 1.85, v, TOP + 0.06), M["tin"],
                       scale=(1, 2.4, 1))
            if side > 0:
                text("M7", 0.78, P(x - band * 0.35, v, TOP + 2.18), rotz=math.pi / 2, mat=M["printgrey"])
            # silk bracket
            line(tag + "_s1", x - 2.9, v - 1.55, x + 2.9, v - 1.55, 0.14, TOP + 0.02, M["inkworn"])
            line(tag + "_s2", x - 2.9, v + 1.55, x + 2.9, v + 1.55, 0.14, TOP + 0.02, M["inkworn"])
            line(tag + "_s3", x + 2.9, v - 1.55, x + 2.9, v + 1.55, 0.14, TOP + 0.02, M["inkworn"])

    # ------------------------------------------------ terminal blocks
    def terminal(name, x0, x1, v0, v1, wells, wires, dividers, h=5.7):
        w, d = (x1 - x0), (v1 - v0)
        body = cube(name + "_body", (w * MM, d * MM, h * MM), P((x0 + x1) / 2, (v0 + v1) / 2, TOP + h / 2),
                    bevel=0.45 * MM, seg=3, mat=M["blue"])
        # a slight step in the top face, as the moulded part has
        cube(name + "_step", (w * MM, (d * 0.22) * MM, 0.35 * MM),
             P((x0 + x1) / 2, v0 + d * 0.11, TOP + h - 0.1), bevel=0.1 * MM, mat=M["blue"])
        for (wx, wv) in wells:
            cut(body, cyl(name + "_well", 2.28 * MM, 4.6 * MM, P(wx, wv, TOP + h - 2.3), verts=40))
            # the screw head sits sunk in the well
            # the head sits a shade proud of the moulding so it reads as a screw from any
            # angle; sunk fully in the well it vanished and the block looked solid blue
            cyl(name + "_head", 1.70 * MM, 1.65 * MM, P(wx, wv, TOP + h - 0.62), verts=40, mat=M["steel_d"],
                bevel=0.08 * MM)
            for ang in (0.0, math.pi / 2):
                cube(name + "_slot", (1.52 * MM, 0.34 * MM, 0.30 * MM), P(wx, wv, TOP + h + 0.19), rotz=ang,
                     mat=M["hole"])
            cyl(name + "_csk", 1.72 * MM, 0.35 * MM, P(wx, wv, TOP + h - 4.35), verts=40, mat=M["hole"])
        for (wx, wv) in wires:
            cut(body, cyl(name + "_wire", 0.72 * MM, 3.2 * MM, P(wx, wv, TOP + h - 1.2), verts=28))
            cyl(name + "_wirein", 0.70 * MM, 0.2 * MM, P(wx, wv, TOP + h - 2.9), verts=28, mat=M["hole"])
        for dx in dividers:
            cut(body, cube(name + "_div", (0.55 * MM, d * 0.72 * MM, 2.4 * MM), P(dx, (v0 + v1) / 2, TOP + h - 0.6)))
        rect(name + "_silk", x0 - 0.35, v0 - 0.35, x1 + 0.35, v1 + 0.35, 0.14, TOP + 0.02, M["inkworn"])

    terminal("TB_L", 0.4, 7.6, 22.6, 34.2, [(2.9, 25.0), (2.9, 31.4)], [(5.7, 25.0), (5.7, 31.4)], [])
    terminal("TB_R", 35.4, 42.6, 23.0, 34.2, [(40.2, 25.1), (40.2, 31.4)], [(37.4, 25.1), (37.4, 31.4)], [])
    terminal("TB_B", 4.5, 21.0, 35.7, 43.0, [(6.9, 39.9), (12.5, 39.9), (18.1, 39.9)],
             [(7.0, 36.9), (12.6, 36.9), (18.2, 36.9)], [9.7, 15.3])

    # ------------------------------------------------ 78M05 in TO-252
    cube("reg_body", (6.6 * MM, 5.0 * MM, 2.3 * MM), P(28.1, 23.9, TOP + 1.15), bevel=0.14 * MM, mat=M["epoxy2"])
    cube("reg_tab", (2.6 * MM, 4.2 * MM, 0.35 * MM), P(32.6, 23.95, TOP + 0.18), bevel=0.05 * MM, mat=M["tin"])
    pad("reg_tabpad", 32.9, 23.95, 3.0, 4.6, mat=M["tin"], fil=0.3)
    for k in range(3):
        v = 22.4 + k * 1.6
        cube("reg_lead%d" % k, (1.5 * MM, 0.55 * MM, 0.22 * MM), P(23.9, v, TOP + 0.16), mat=M["tin"])
        pad("reg_pad%d" % k, 23.5, v, 1.0, 0.9, mat=M["tin"])
    text("78M05", 0.95, P(28.0, 23.9, TOP + 2.32), rotz=math.pi / 2, mat=M["printgrey"])
    text("GK1C", 0.80, P(29.6, 23.9, TOP + 2.32), rotz=math.pi / 2, mat=M["printgrey"])
    cyl("reg_dot", 0.42 * MM, 0.06 * MM, P(30.4, 22.4, TOP + 2.31), verts=24, mat=M["print"])
    line("reg_silk", 23.9, 21.0, 33.4, 21.0, 0.14, TOP + 0.02, M["inkworn"])

    # ------------------------------------------------ 6-pin programming header
    cube("hdr_body", (13.6 * MM, 1.8 * MM, 1.1 * MM), P(28.2, 41.2, TOP + 0.55), bevel=0.08 * MM, mat=M["epoxy"])
    for k in range(6):
        x = 21.9 + k * 2.54
        cube("hdr_pin%d" % k, (0.68 * MM, 0.68 * MM, 0.45 * MM), P(x, 41.2, TOP + 1.25), mat=M["tin"])
    for x in (20.9, 35.5):
        cube("hdr_post%d" % int(x), (1.25 * MM, 3.7 * MM, 2.3 * MM), P(x, 40.4, TOP + 1.15), bevel=0.1 * MM,
             mat=M["epoxy2"])
        pad("hdr_postpad%d" % int(x), x, 39.4, 0.7, 0.7, z=TOP + 2.3, mat=M["tin"])

    # ------------------------------------------------ jumper, resistor, small parts
    cube("jmp_body", (5.6 * MM, 2.4 * MM, 2.4 * MM), P(9.5, 32.4, TOP + 1.2), bevel=0.1 * MM, mat=M["epoxy"])
    cube("jmp_clip", (2.6 * MM, 1.2 * MM, 0.5 * MM), P(9.5, 32.4, TOP + 2.45), mat=M["tin"])
    for k in (-1, 1):
        cube("jmp_pin%d" % k, (0.6 * MM, 0.6 * MM, 0.5 * MM), P(9.5 + k * 1.27, 32.4, TOP + 2.3), mat=M["tin"])
        pad("jmp_pad%d" % k, 9.5 + k * 1.27, 33.9, 1.2, 1.0, mat=M["tin"])
    rect("jmp_silk", 6.4, 30.6, 12.6, 34.4, 0.14, TOP + 0.02, M["inkworn"])

    cube("r102_body", (3.2 * MM, 1.7 * MM, 0.55 * MM), P(15.5, 32.3, TOP + 0.28), mat=M["epoxy"])
    for k in (-1, 1):
        cube("r102_cap%d" % k, (0.7 * MM, 1.7 * MM, 0.55 * MM), P(15.5 + k * 1.9, 32.3, TOP + 0.28), mat=M["tin"])
    text("102", 0.65, P(15.5, 32.3, TOP + 0.58), mat=M["printgrey"])
    rect("r102_silk", 13.5, 31.3, 17.5, 33.3, 0.13, TOP + 0.02, M["inkworn"])

    cube("led_body", (1.4 * MM, 2.6 * MM, 0.8 * MM), P(19.1, 32.6, TOP + 0.4), mat=M["green"])
    for k in (-1, 1):
        cube("led_end%d" % k, (1.45 * MM, 0.6 * MM, 0.82 * MM), P(19.1, 32.6 + k * 1.35, TOP + 0.41), mat=M["tin"])
    rect("led_silk", 18.2, 30.9, 20.0, 34.3, 0.13, TOP + 0.02, M["inkworn"])

    # scattered passives around the regulator and the caps, as on the board
    for i, (x, v, rot) in enumerate(((22.9, 22.1, 0.0), (22.9, 25.4, 0.0), (22.1, 23.8, math.pi / 2),
                                     (31.6, 28.6, 0.0), (24.4, 27.6, math.pi / 2), (26.6, 28.4, 0.0),
                                     (33.8, 33.0, math.pi / 2), (20.6, 27.0, math.pi / 2))):
        cube("smp%d_b" % i, (1.6 * MM, 0.85 * MM, 0.45 * MM), P(x, v, TOP + 0.23), rotz=rot, mat=M["tan"])
        for k in (-1, 1):
            dx = k * 0.95 * math.cos(rot)
            dv = -k * 0.95 * math.sin(rot)
            cube("smp%d_e%d" % (i, k), (0.5 * MM, 0.9 * MM, 0.46 * MM), P(x + dx, v + dv, TOP + 0.24),
                 rotz=rot, mat=M["tin"])

    # ------------------------------------------------ silkscreen text
    text("HW-095", 1.55, P(36.6, 35.35, TOP + 0.02), mat=M["ink"])
    # this row read mirrored on the bottom edge because it was turned a half turn; it
    # reads normally from the board's own front
    text("ENA ENB IN1 IN2 IN3 IN4", 0.90, P(28.2, 42.55, TOP + 0.02), mat=M["ink"])

    # ------------------------------------------------ wear: only what this camera sees
    cube("edge_b", (40.6 * MM, 0.14 * MM, 0.34 * MM), P(21.5, 42.95, 1.44), mat=M["tin"])
    cube("edge_r", (0.14 * MM, 40.2 * MM, 0.34 * MM), P(42.95, 21.5, 1.44), mat=M["tin"])
    for k in range(9):
        cube("edge_bb%d" % k, ((1.1 + 0.5 * (k % 3)) * MM, 0.22 * MM, 0.42 * MM),
             P(2.6 + k * 4.6, 42.93, 1.46), mat=M["tin"])
    for k in range(8):
        cube("edge_rr%d" % k, (0.22 * MM, (1.0 + 0.6 * (k % 3)) * MM, 0.42 * MM),
             P(42.93, 2.8 + k * 5.3, 1.46), mat=M["tin"])
    for k, (x, v, ln, ang) in enumerate(((-0.22, 19.9, 2.6, 0.30), (0.45, 12.2, 1.9, -0.55),
                                         (-0.15, 27.4, 1.4, 0.10), (0.30, 36.6, 2.2, -0.25),
                                         (0.05, 8.9, 1.6, 0.70), (-0.35, 41.2, 1.2, 0.15),
                                         (0.55, 33.0, 1.8, 0.45), (-0.10, 23.4, 1.1, -0.35))):
        cube("scuff%d" % k, (ln * MM, 0.07 * MM, 0.012 * MM), P(x, v, TOP + 0.012), rotz=ang, mat=M["scuff"])
    for k, (x, v) in enumerate(((0.9, 35.9), (4.2, 36.4), (20.4, 36.0), (7.4, 22.9),
                                (34.9, 23.3), (35.2, 33.8), (4.6, 34.0), (21.0, 42.6),
                                (11.8, 36.1), (17.6, 36.2), (35.0, 41.9), (2.0, 25.6))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=(0.10 + 0.05 * (k % 3)) * MM, location=P(x, v, TOP + 0.02))
        d = bpy.context.object
        d.name = "dust%d" % k
        d.scale = (1.0, 1.4, 0.35)
        d.data.materials.append(M["dust"])
    for k, (x, v, ln, ang) in enumerate(((6.6, 1.2, 1.6, 0.2), (12.2, 4.4, 1.1, -0.4), (28.4, 2.0, 1.4, 0.5))):
        cube("nick%d" % k, (ln * MM, 0.06 * MM, 0.06 * MM), P(x, v, 9.4), rotz=ang, mat=M["steel"])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 2
    sc.render.resolution_x = W
    sc.render.resolution_y = int(round(W * RES_Y / 803.0))
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0

    build()
    if os.environ.get("CALIB"):
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o.name != "PCB":
                bpy.data.objects.remove(o, do_unlink=True)
        em = bpy.data.materials.new("em")
        em.use_nodes = True
        nt = em.node_tree
        nt.nodes.clear()
        o1 = nt.nodes.new("ShaderNodeOutputMaterial")
        e1 = nt.nodes.new("ShaderNodeEmission")
        e1.inputs[0].default_value = (1, 1, 1, 1)
        e1.inputs[1].default_value = 6.0
        nt.links.new(e1.outputs[0], o1.inputs[0])
        for (mx, mv) in ((2.6, 2.6), (40.4, 2.6), (2.6, 40.4), (40.4, 40.4)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5 * MM, location=P(mx, mv, TOP + 0.4))
            bpy.context.object.data.materials.append(em)
    if os.environ.get("PARTS"):
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o.name == "PCB":
                bpy.data.objects.remove(o, do_unlink=True)
    if os.environ.get("FLAT"):
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o.name != "PCB":
                bpy.data.objects.remove(o, do_unlink=True)

    # black studio, as the photo's background
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs[0].default_value = (0.006, 0.006, 0.008, 1)
    bg.inputs[1].default_value = 1.0
    if os.environ.get("PARTS"):
        # silhouette pass: white background so the parts read as dark shapes
        bg.inputs[0].default_value = (1, 1, 1, 1)

    ctr = Vector(P(21.5, 21.5, 3.0))

    def area(name, loc, size, power, aim=None):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.shape = 'SQUARE'
        ld.size = size * MM
        ld.energy = power
        o = bpy.data.objects.new(name, ld)
        o.location = P(*loc)
        sc.collection.objects.link(o)
        o.rotation_euler = (Vector(P(*(aim or (21.5, 21.5, 3.0)))) - o.location).to_track_quat('-Z', 'Y').to_euler()
        return o

    LM = float(os.environ.get("LIGHTMUL", "0.07"))
    # hard key from the photo's upper left, low fill: the photo is one small
    # hard source, not a soft frontal bank
    area("key", (2.0, -16.0, 78.0), 9.0, 1.12 * LM)
    area("fill", (58.0, 30.0, 42.0), 60.0, 0.07 * LM)
    area("rim", (34.0, 58.0, 74.0), 45.0, 0.045 * LM)
    area("low", (44.0, 2.0, 24.0), 45.0, 0.03 * LM)

    cd = bpy.data.cameras.new("cam")
    cd.lens = CAM_LENS
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width = 36.0
    cd.clip_start = 0.001
    cd.clip_end = 10.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    cam.location = CAM_C
    Rb = Matrix((
        (CAM_R[0][0], -CAM_R[1][0], -CAM_R[2][0]),
        (CAM_R[0][1], -CAM_R[1][1], -CAM_R[2][1]),
        (CAM_R[0][2], -CAM_R[1][2], -CAM_R[2][2]),
    ))
    cam.rotation_euler = Rb.to_euler()
    yaw = float(os.environ.get("YAW", "0") or 0.0)
    if yaw:
        ctrz = Vector(P(21.5, 21.5, 3.0))
        Rz = Matrix.Rotation(math.radians(yaw), 4, 'Z')
        cam.location = Rz @ (cam.location - ctrz) + ctrz
        cam.rotation_euler = (ctrz - cam.location).to_track_quat('-Z', 'Y').to_euler()

    # ---------------- photo projection register test (PROJ=<photo path>)
    ph = os.environ.get("TEX") or os.environ.get("PROJ")
    if ph:
        img = bpy.data.images.load(ph)
        pm = bpy.data.materials.new("photomask")
        pm.use_nodes = True
        nt = pm.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = 'CLIP'
        tex.interpolation = 'Cubic'
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.42
        bsdf.inputs["Specular IOR Level"].default_value = 0.30
        pcb = bpy.data.objects["PCB"]
        me = pcb.data
        if not me.uv_layers:
            me.uv_layers.new(name="projuv")
        uv = me.uv_layers.active.data
        me.materials.append(pm)
        idx = len(me.materials) - 1
        bpy.context.view_layer.update()
        Mw = cam.matrix_world
        Rc = Mw.to_3x3()
        Cc = Mw.translation
        half_w = 0.5 * cd.sensor_width / cd.lens
        half_h = half_w * (float(sc.render.resolution_y) / float(sc.render.resolution_x))
        planar = bool(os.environ.get("TEX"))
        if planar:
            # baked texture carries the surface detail, so the flat print and
            # the copper strips come off to avoid doubling it
            keep = {M["print"], M["cop"]}
            for o in list(bpy.data.objects):
                if o.type == 'MESH' and o is not pcb and set(o.data.materials) and set(o.data.materials) <= keep:
                    o.hide_render = True
        bb = BOARD * MM
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                pw = pcb.matrix_world @ me.vertices[vi].co
                if planar:
                    uv[li].uv = (pw.x / bb, 1.0 - (bb - pw.y) / bb)
                    continue
                d = Rc.transposed() @ (pw - Cc)
                if d.z >= -1e-6:
                    uv[li].uv = (0.0, 0.0)
                    continue
                u = 0.5 + 0.5 * (d.x / (-d.z)) / half_w
                v = 0.5 + 0.5 * (d.y / (-d.z)) / half_h
                uv[li].uv = (u, v)
            if poly.normal.z > 0.9:
                poly.material_index = idx
    sc.camera = cam

    if os.environ.get("GLB"):
        # anything hidden for the bake render (the flat print and the copper
        # strips) must not ship: in WebGL it lands on the same surface as the
        # photo face and the two fight for the same pixels
        gone = 0
        for o in list(bpy.data.objects):
            if o.type != 'MESH' or o.name == 'PCB':
                continue
            zmax = max((o.matrix_world @ Vector(c)).z for c in o.bound_box)
            if zmax > 0.0025:
                continue          # anything standing 2.5 mm up is a solid
            bpy.data.objects.remove(o, do_unlink=True)
            gone += 1
        print("flat surface detail removed:", gone)
        dq = float(os.environ.get("DECIM", "1") or 1.0)
        if dq < 1.0:
            for o in bpy.data.objects:
                if o.type == 'MESH':
                    m = o.modifiers.new("dec", 'DECIMATE')
                    m.ratio = dq
                    m.use_collapse_triangulate = True
        bpy.ops.export_scene.gltf(filepath=os.environ["GLB"], export_format='GLB',
                                  use_selection=False, export_apply=True, export_yup=True,
                                  export_draco_mesh_compression_enable=bool(os.environ.get("DRACO")),
                                  export_draco_mesh_compression_level=6)
        print("GLB written", os.environ["GLB"])
        sys.exit(0)
    sc.render.filepath = OUT
    bpy.ops.wm.save_as_mainfile(filepath="/downloads/blender/lib/l298n-hw095.blend")
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()

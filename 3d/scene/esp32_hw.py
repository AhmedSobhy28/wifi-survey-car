"""ESP32 DevKit V1 (30-pin), built from scratch at real dimensions.

  PCB 51.5 x 25.5 x 1.6 mm, ESP32-WROOM-32 module 25.5 x 18 x 3.0 on the top face,
  micro-USB 9 x 7.5 x 3.2 at the short edge, two 4 x 3 mm tact switches, CH340 and
  regulator, 2 x 15 header rows at 2.54 mm pitch, 4 x D3.2 mounting holes.
  Board lies in XY, top face up, USB at -X.

Reference: /downloads/parts/src/esp32.jpg (CC0).
  blender -b -P esp32_hw.py -- <out.png> <width> <samples>
"""
import bpy, sys, math, importlib.util
from mathutils import Vector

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

BW, BL, BT = 25.5 * MM, 51.5 * MM, 1.6 * MM      # width (Y), length (X), thickness (Z)
TOP = BT


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.08, scale=700, aniso=0.0, var=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if metallic > 0.5:
        b.inputs["Anisotropic"].default_value = aniso or 0.35
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 9.0
    n.inputs["Roughness"].default_value = 0.6
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00015
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if var:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = scale * 0.12
        n2.inputs["Detail"].default_value = 4.0
        rng = nt.nodes.new("ShaderNodeMapRange")
        rng.inputs["To Min"].default_value = max(0.02, rough - var)
        rng.inputs["To Max"].default_value = rough + var
        nt.links.new(n2.outputs["Fac"], rng.inputs["Value"])
        nt.links.new(rng.outputs["Result"], b.inputs["Roughness"])
    return m


def init():
    M["mask"] = mk("esp_mask_black", "#22242a", 0.0, 0.30, 0.04, 620, var=0.08)
    M["shield"] = mk("esp_shield", "#b9bab6", 1.0, 0.24, 0.05, 1500, var=0.10)
    M["shield_edge"] = mk("esp_shield_edge", "#8f908c", 1.0, 0.38, 0.05, 1200)
    M["ant"] = mk("esp_antenna", "#14161a", 0.0, 0.55, 0.03, 900)
    M["epoxy"] = mk("esp_epoxy", "#0a0a0c", 0.0, 0.55, 0.02, 900)
    M["plastic"] = mk("esp_plastic", "#1b1b1e", 0.0, 0.46, 0.04, 800)
    M["tin"] = mk("esp_tin", "#c8c8c4", 1.0, 0.30, 0.03, 1400)
    M["gold"] = mk("esp_gold", "#b08a3e", 1.0, 0.28, 0.03, 1400)
    M["ink"] = mk("esp_ink", "#e9e7e0", 0.0, 0.55, 0.02, 900)
    M["ceramic"] = mk("esp_ceramic", "#c9bda6", 0.0, 0.55, 0.06, 1100)
    M["usb"] = mk("esp_usb", "#b9b9b6", 1.0, 0.30, 0.03, 1300)
    M["hole"] = mk("esp_hole", "#08080a", 0.0, 0.80, 0.0, 900)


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
    md.object = cutter
    md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def text(body, size, loc, mat, rot=(0, 0, 0)):
    cu = bpy.data.curves.new(type="FONT", name="t_" + body[:6])
    cu.body = body
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new("t_" + body[:6], cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.data.materials.append(mat)
    return ob


def build():
    init()
    # ---------------- PCB
    pcb = cube("pcb", (BL, BW, BT), (0, 0, BT / 2), bevel=0.4 * MM, mat=M["mask"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = cyl("mh%d%d" % (sx > 0, sy > 0), 1.6 * MM, 6 * MM,
                    (sx * (BL / 2 - 2.6 * MM), sy * (BW / 2 - 2.6 * MM), BT), verts=32, mat=M["hole"])
            cut(pcb, h)

    # ---------------- ESP32-WROOM-32 module: 25.5 x 18 x 3.0, antenna end toward +X
    MX = BL / 2 - 2.0 * MM - 25.5 * MM / 2
    cube("mod_pcb", (25.5 * MM, 18.0 * MM, 1.0 * MM), (MX, 0, TOP + 0.5 * MM), bevel=0.3 * MM, mat=M["epoxy"])
    shield = cube("shield", (19.5 * MM, 17.6 * MM, 2.0 * MM),
                  (MX - 3.0 * MM, 0, TOP + 1.0 * MM + 1.0 * MM), bevel=0.5 * MM, mat=M["shield"])
    # antenna half: bare PCB with the meander
    cube("antenna", (6.0 * MM, 17.6 * MM, 0.9 * MM),
         (MX + 9.75 * MM - 0.6 * MM, 0, TOP + 1.45 * MM), mat=M["ant"])
    for i in range(6):
        cube("meander%d" % i, (0.5 * MM, 12.0 * MM, 0.5 * MM),
             (MX + 6.6 * MM + i * 0.9 * MM, 0, TOP + 2.1 * MM), mat=M["gold"])
    text("ESP32-WROOM-32", 1.5 * MM, (MX - 4.0 * MM, 0, TOP + 2.02 * MM), M["ink"])

    # ---------------- micro-USB at the -X short edge
    usb = cube("usb", (3.4 * MM, 7.5 * MM, 3.0 * MM), (-BL / 2 + 1.4 * MM, 0, TOP + 1.5 * MM),
               bevel=0.4 * MM, mat=M["usb"])
    cube("usb_shell", (1.2 * MM, 6.2 * MM, 2.2 * MM), (-BL / 2 - 0.2 * MM, 0, TOP + 1.5 * MM),
         bevel=0.2 * MM, mat=M["epoxy"])

    # ---------------- buttons EN and BOOT
    for i, bx in enumerate((-BL / 2 + 8.0 * MM, -BL / 2 + 13.0 * MM)):
        cube("btn%d" % i, (3.0 * MM, 4.0 * MM, 1.6 * MM), (bx, -BW / 2 + 4.6 * MM, TOP + 0.8 * MM),
             bevel=0.2 * MM, mat=M["plastic"])
        cyl("btn_top%d" % i, 1.0 * MM, 0.6 * MM, (bx, -BW / 2 + 4.6 * MM, TOP + 1.7 * MM),
            verts=24, mat=M["plastic"])

    # ---------------- CH340 and the regulator
    cube("ch340", (4.0 * MM, 4.0 * MM, 0.9 * MM), (-BL / 2 + 12.0 * MM, 2.0 * MM, TOP + 0.45 * MM),
         bevel=0.15 * MM, mat=M["epoxy"])
    for i in range(4):
        cube("ch_leg%d" % i, (0.5 * MM, 0.9 * MM, 0.25 * MM),
             (-BL / 2 + 10.4 * MM + i * 1.05 * MM, 2.0 * MM - 2.4 * MM, TOP + 0.15 * MM), mat=M["tin"])
    cube("reg", (3.0 * MM, 3.5 * MM, 1.0 * MM), (-BL / 2 + 7.0 * MM, 2.6 * MM, TOP + 0.5 * MM),
         bevel=0.15 * MM, mat=M["epoxy"])

    # ---------------- passives
    import random
    random.seed(11)
    for i in range(14):
        px = -BL / 2 + 18.0 * MM + random.uniform(0, 14.0) * MM
        py = random.uniform(-8.0, 8.0) * MM
        if abs(py) < 3.0 * MM and px < MX - 12.0 * MM:
            continue
        cube("pas%d" % i, (1.0 * MM, 0.5 * MM, 0.4 * MM), (px, py, TOP + 0.2 * MM), mat=M["ceramic"])

    # ---------------- 2 x 15 headers, 2.54 pitch, along both long edges
    pitch = 2.54 * MM
    for side in (-1, 1):
        y = side * (BW / 2 - 1.27 * MM)
        for i in range(15):
            x = -BL / 2 + 3.0 * MM + i * pitch
            cube("hpin%d_%d" % (side > 0, i), (0.64 * MM, 0.64 * MM, 6.0 * MM),
                 (x, y, TOP + 2.6 * MM + 3.0 * MM), mat=M["tin"])
            cube("hpinlo%d_%d" % (side > 0, i), (0.64 * MM, 0.64 * MM, 3.0 * MM),
                 (x, y, TOP - 0.4 * MM), mat=M["tin"])
            cube("hbody%d_%d" % (side > 0, i), (2.54 * MM, 2.54 * MM, 2.5 * MM),
                 (x, y, TOP + 2.6 * MM), bevel=0.15 * MM, mat=M["plastic"])
        cube("hstrip%d" % (side > 0), (15 * pitch, 2.54 * MM, 2.5 * MM),
             (-BL / 2 + 3.0 * MM + 7 * pitch, y, TOP + 2.6 * MM), bevel=0.15 * MM, mat=M["plastic"])

    # ---------------- silkscreen: pin labels down one edge
    labels = ["3V3", "EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND"]
    for i, lab in enumerate(labels):
        x = -BL / 2 + 3.0 * MM + i * pitch
        text(lab, 1.1 * MM, (x, -BW / 2 + 4.4 * MM, TOP + 0.01 * MM), M["ink"],
             rot=(0, 0, math.radians(90)))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = W
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -0.55

    build()
    bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = ml.bounds(objs)
    print('BOUNDS', tuple(round(v,4) for v in mn), tuple(round(v,4) for v in mx))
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
    _bg.inputs[0].default_value = (0.93, 0.93, 0.91, 1.0)
    _bg.inputs[1].default_value = 0.75
    nt.links.new(_bg.outputs[0], _out.inputs[0])

    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 3.0)), (size * 2.2, size * 2.2), 1.10, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.6, size * 1.4)), (size * 1.8, size * 1.2), 0.45, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.4, size * 0.6, size * 1.2)), (size * 1.4, size * 1.0), 0.30, ctr)
    ml.frame(sc, ctr, size, elev=0.50, side=0.72, front=-0.78, dist=2.15, lens=85, fstop=16)

    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()

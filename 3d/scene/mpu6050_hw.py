"""GY-521 MPU6050 6-axis module, built at real dimensions.

  PCB 21 x 16 x 1.6 mm, blue. MPU-6050 QFN 4 x 4 x 0.9 in the middle, 662K SOT-23
  regulator next to the header, two 472 resistors, a 106A tantalum cap, a power LED,
  two 3 mm mounting holes, and a 1x8 header at 2.54 mm pitch along one long edge.

Reference: 3d/ref/mpu6050/gy521_1.jpg and gy521_2.jpg, from
  https://electrohub-eg.com/product/gy-521-mpu6050-6-axis-gyroscope-accelerometer-module/
  (the exact part in parts.csv row 10).
  blender -b -P mpu6050_hw.py -- <out.png> <width> <samples>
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

BL, BW, BT = 21.0 * MM, 16.0 * MM, 1.6 * MM      # length (X), width (Y), thickness (Z)
TOP = BT


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.08, scale=700, aniso=0.0):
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
    return m


def init():
    M["pcb"] = mk("gy_pcb", "#1c4b8f", 0.0, 0.42, 0.05, 1400)
    M["epoxy"] = mk("gy_epoxy", "#0b0b0d", 0.0, 0.50, 0.02, 900)
    M["sot"] = mk("gy_sot", "#141416", 0.0, 0.45, 0.03, 900)
    M["tan"] = mk("gy_tantalum", "#d8a340", 0.0, 0.38, 0.05, 1100)
    M["tin"] = mk("gy_tin", "#c6c6c2", 1.0, 0.32, 0.03, 1400)
    M["gold"] = mk("gy_gold", "#b08a3e", 1.0, 0.28, 0.03, 1400)
    M["hdr"] = mk("gy_header", "#121214", 0.0, 0.52, 0.03, 900)
    M["ink"] = mk("gy_ink", "#e9e7e0", 0.0, 0.55, 0.02, 900)
    M["hole"] = mk("gy_hole", "#07070a", 0.0, 0.80, 0.0, 900)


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


def build():
    objs = []
    pcb = cube("gy_pcb", (BL, BW, BT), (0, 0, BT / 2), bevel=0.25 * MM, mat=M["pcb"])
    objs.append(pcb)
    # two 3 mm mounting holes, opposite corners as on the real board
    for sx, sy in ((1, 1), (-1, -1)):
        cut(pcb, cyl("gh%d%d" % (sx, sy), 1.5 * MM, BT * 4, (sx * (BL / 2 - 2.6 * MM),
                                                             sy * (BW / 2 - 2.6 * MM), BT / 2), verts=32))
    # 1x8 header along the -Y long edge: black plastic block + gold pins
    hx0 = -BL / 2 + 1.9 * MM
    pitch = 2.54 * MM
    hy = -BW / 2 + 2.0 * MM
    objs.append(cube("gy_hdr", (8 * pitch, 2.5 * MM, 2.5 * MM),
                     (hx0 + 3.5 * pitch, hy, TOP + 1.25 * MM), bevel=0.25 * MM, mat=M["hdr"]))
    for i in range(8):
        objs.append(cube("gy_pin%d" % i, (0.64 * MM, 0.64 * MM, 11.0 * MM),
                         (hx0 + i * pitch, hy, TOP - 4.2 * MM), mat=M["gold"]))
    # MPU-6050 QFN, 4 x 4 x 0.9, off centre toward +Y
    objs.append(cube("gy_mpu", (4.0 * MM, 4.0 * MM, 0.9 * MM), (1.5 * MM, 1.5 * MM, TOP + 0.45 * MM),
                     bevel=0.15 * MM, mat=M["epoxy"]))
    # 662K regulator (SOT-23) and its two caps by the header
    objs.append(cube("gy_reg", (2.9 * MM, 1.3 * MM, 1.1 * MM), (5.6 * MM, -4.6 * MM, TOP + 0.55 * MM),
                     bevel=0.12 * MM, mat=M["sot"]))
    for i, (px, py) in enumerate(((3.9 * MM, -5.6 * MM), (7.2 * MM, -5.6 * MM))):
        objs.append(cube("gy_cap%d" % i, (1.0 * MM, 0.5 * MM, 0.5 * MM), (px, py, TOP + 0.25 * MM),
                         mat=M["tan"]))
    # two 472 resistors
    for i, (px, py) in enumerate(((-2.6 * MM, -3.4 * MM), (-5.4 * MM, -1.2 * MM))):
        objs.append(cube("gy_res%d" % i, (1.6 * MM, 0.8 * MM, 0.5 * MM), (px, py, TOP + 0.25 * MM),
                         mat=M["sot"]))
    # 106A tantalum and the power LED
    objs.append(cube("gy_tant", (3.4 * MM, 2.8 * MM, 2.0 * MM), (6.6 * MM, 3.4 * MM, TOP + 1.0 * MM),
                     bevel=0.2 * MM, mat=M["tan"]))
    objs.append(cube("gy_led", (1.6 * MM, 0.8 * MM, 0.6 * MM), (-3.0 * MM, 5.6 * MM, TOP + 0.3 * MM),
                     mat=M["ink"]))
    return objs


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W; sc.render.resolution_y = int(W * 0.8)
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -1.35
    init()
    objs = build()
    bpy.context.view_layer.update()
    mn, mx = ml.bounds(objs); ctr = (mn + mx) / 2; size = max(mx - mn)
    ml.setup_world(sc, 0.60)
    w = sc.world; nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD': nt.nodes.remove(n)
    _out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    _bg = nt.nodes.new("ShaderNodeBackground")
    _bg.inputs[0].default_value = (0.93, 0.93, 0.91, 1.0)
    _bg.inputs[1].default_value = 0.85
    nt.links.new(_bg.outputs[0], _out.inputs[0])
    ml.card(sc, "top",   ctr + Vector((0.0, 0.0, size * 3.0)), (size * 2.2, size * 2.2), 0.75, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.6, size * 1.4)), (size * 1.8, size * 1.2), 0.45, ctr)
    ml.card(sc, "side",  ctr + Vector((size * 2.4, size * 0.6, size * 1.2)), (size * 1.4, size * 1.0), 0.30, ctr)
    ml.frame(sc, ctr, size, elev=0.50, side=0.72, front=-0.78, dist=4.6, lens=85, fstop=16)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


if __name__ == "__main__" and OUT != "none":
    main()
elif __name__ == "__main__":
    main()

"""KCD1-11 on/off rocker switch, built at the vendor's stated dimensions.

  Body 14 x 9 mm, panel cut-out 13.5 x 8.5 mm, snap-in, two pins, black. The bezel sits
  flush on the panel, the rocker tilts inside it, the body drops through the cut-out.

Reference: 3d/ref/switch/README.md, from
  https://makerselectronics.com/product/kcd1-11-on-off-black-switch-2-pins/
  (the exact part in parts.csv row 17).
  blender -b -P switch_hw.py -- <out.png> <width> <samples>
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

BW, BL = 9.0 * MM, 14.0 * MM          # bezel: width (Y), length (X)
BEZ_T = 1.4 * MM                      # bezel thickness above the panel
BODY_H = 11.0 * MM                    # body below the panel
TOP = BEZ_T


def mk(name, hexcolor, metallic=0.0, rough=0.4, bump=0.08, scale=700):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*ml.srgb(hexcolor), 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.6
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.00015
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def init():
    M["bezel"] = mk("sw_bezel", "#0a0a0c", 0.0, 0.62, 0.05, 900)
    M["rocker"] = mk("sw_rocker", "#111113", 0.0, 0.52, 0.04, 800)
    M["body"] = mk("sw_body", "#101012", 0.0, 0.50, 0.04, 900)
    M["tin"] = mk("sw_tin", "#c6c6c2", 1.0, 0.32, 0.03, 1400)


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
    # bezel: 14 x 9 x 1.4, rounded corners, with the rocker opening cut through it
    bez = cube("sw_bezel", (BL, BW, BEZ_T), (0, 0, BEZ_T / 2), bevel=0.9 * MM, mat=M["bezel"])
    objs.append(bez)
    hole = cube("sw_hole", (10.4 * MM, 6.4 * MM, BEZ_T * 3), (0, 0, BEZ_T / 2), bevel=0.5 * MM)
    cut(bez, hole)
    # rocker: sits inside the opening, tilted forward (the ON position), crowned
    rock = cube("sw_rocker", (10.0 * MM, 6.0 * MM, 1.8 * MM), (0, 0, BEZ_T - 0.35 * MM),
                rot=(0, math.radians(-7.0), 0), bevel=0.55 * MM, mat=M["rocker"])
    objs.append(rock)
    # body that drops through the panel cut-out
    objs.append(cube("sw_body", (13.2 * MM, 8.2 * MM, BODY_H), (0, 0, -BODY_H / 2 + 0.2 * MM),
                     bevel=0.35 * MM, mat=M["body"]))
    # two pins out of the bottom
    for sy in (-1, 1):
        objs.append(cube("sw_pin%d" % (sy + 2), (1.6 * MM, 0.8 * MM, 5.0 * MM),
                         (0, sy * 3.0 * MM, -BODY_H - 2.4 * MM), mat=M["tin"]))
    return objs


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W; sc.render.resolution_y = int(W * 0.8)
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -0.55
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
    ml.card(sc, "top", ctr + Vector((0.0, 0.0, size * 3.0)), (size * 2.2, size * 2.2), 1.10, ctr)
    ml.card(sc, "front", ctr + Vector((0.0, -size * 2.6, size * 1.4)), (size * 1.8, size * 1.2), 0.45, ctr)
    ml.card(sc, "side", ctr + Vector((size * 2.4, size * 0.6, size * 1.2)), (size * 1.4, size * 1.0), 0.30, ctr)
    ml.frame(sc, ctr, size, elev=0.50, side=0.72, front=-0.78, dist=4.0, lens=85, fstop=16)
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()

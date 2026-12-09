"""L298N module: CC0 geometry from the library, plus the parts that asset is missing,
painted to the real HW-095 module measured off the reference photograph.

  blender -b -P l298n_build.py -- <out.png> <width> <samples>
"""
import bpy, bmesh, sys, math, os, importlib.util
from mathutils import Vector

sys.path.insert(0, "/downloads/blender")
# the shared look lives beside these scripts so a fresh clone can build without
# anything outside the repo; the old absolute path is only a fallback
import os as _os
_ml = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "matlib.py")
if not _os.path.exists(_ml):
    _ml = "/downloads/blender/matlib.py"
spec = importlib.util.spec_from_file_location("matlib", _ml)
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

OUT = sys.argv[sys.argv.index("--")+1]
W = int(sys.argv[sys.argv.index("--")+2])
S = int(sys.argv[sys.argv.index("--")+3])

GLB = "/downloads/parts/3d/l298n-motor-driver-module-a39f6f50.glb"

BLUE   = ml.srgb("#072a4f")
BRASS  = ml.srgb("#b8873f")
BLACK  = ml.srgb("#0d0d10")
NICKEL = ml.srgb("#9a9a98")
INK    = ml.srgb("#e9e9e5")


def mk(name, color, metallic=0.0, rough=0.4, bump=0.08, scale=700):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if metallic > 0.5:
        b.inputs["Anisotropic"].default_value = 0.3
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8.0
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.0003
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


M_BLUE = M_BRASS = M_BLACK = M_NICKEL = M_INK = None


def init_materials():
    """Materials must be built after the scene is emptied, or the datablocks die."""
    global M_BLUE, M_BRASS, M_BLACK, M_NICKEL, M_INK
    M_BLUE = mk("hw095_blue", BLUE, 0.0, 0.42, 0.10, 620)
    M_BRASS = mk("hw095_brass", BRASS, 1.0, 0.26, 0.03, 1000)
    M_BLACK = mk("hw095_black", BLACK, 0.0, 0.34, 0.06, 800)
    M_NICKEL = mk("hw095_nickel", NICKEL, 1.0, 0.28, 0.04, 1100)
    M_INK = mk("hw095_ink", INK, 0.0, 0.5, 0.02, 900)


def cube(name, size, loc, rot=(0, 0, 0), bevel=0.0, m=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bevel
        md.segments = 2
        md.limit_method = 'ANGLE'
    if m:
        ob.data.materials.append(m)
    return ob


def cyl(name, r, d, loc, rot=(0, 0, 0), verts=48, m=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.object
    ob.name = name
    if m:
        ob.data.materials.append(m)
    return ob


def terminal(prefix, pins, x, y, z, along="y"):
    """KF301-style block: body, one wire window per pin, brass screw sunk in a well."""
    pitch = 0.00508
    w = pins * pitch
    depth = 0.0085
    h = 0.0086
    sx, sy = (depth, w) if along == "y" else (w, depth)
    body = cube(prefix + "_body", (sx, sy, h), (x, y, z + h / 2), bevel=0.0006, m=M_BLUE)
    # wire entry windows on the board-facing side
    for i in range(pins):
        off = (i - (pins - 1) / 2) * pitch
        if along == "y":
            cx, cy = x - sx / 2 - 0.0002, y + off
        else:
            cx, cy = x + off, y - sy / 2 - 0.0002
        cube(prefix + "_win%d" % i, (0.0006, 0.0032, 0.0032) if along == "y" else (0.0032, 0.0006, 0.0032),
             (cx, cy, z + 0.0034), m=M_BLACK)
    # screws on top, sunk
    for i in range(pins):
        off = (i - (pins - 1) / 2) * pitch
        cx, cy = (x, y + off) if along == "y" else (x + off, y)
        cyl(prefix + "_screw%d" % i, 0.0017, 0.0016, (cx, cy, z + h - 0.0007), verts=24, m=M_BRASS)
        cyl(prefix + "_slot%d" % i, 0.0011, 0.0005, (cx, cy, z + h + 0.0002), verts=24, m=M_BLACK)
    return body


def diode(prefix, x, y, z, rotz=0.0):
    """M7 / SMA rectifier: body 4.3 x 2.6 x 2.2 mm with a silver band at one end."""
    b = cube(prefix, (0.0043, 0.0026, 0.0022), (x, y, z + 0.0011), rot=(0, 0, rotz), bevel=0.0002, m=M_BLACK)
    band = cube(prefix + "_band", (0.0012, 0.0027, 0.0023),
                (x + 0.0016 * math.cos(rotz), y + 0.0016 * math.sin(rotz), z + 0.0011),
                rot=(0, 0, rotz), m=M_NICKEL)
    return b, band


def sleeve_texture(path, text="220\n35V\nVT"):
    """White sleeve print on transparent, for the capacitor can."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    W_, H_ = 512, 256
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
    except Exception:
        f = ImageFont.load_default()
    d.multiline_text((60, 40), text, font=f, fill=(235, 235, 230, 255), spacing=10)
    im.save(path)
    return path


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    init_materials()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = int(W * 0.56)
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -0.6

    bpy.ops.import_scene.gltf(filepath=GLB)
    objs = [o for o in sc.objects if o.type == 'MESH']

    # the asset's own terminal blocks are the wrong count and the wrong size; drop them
    for o in list(objs):
        if any(k in o.name for k in ("Motor_A_", "Motor_B_", "Power_")):
            bpy.data.objects.remove(o, do_unlink=True)
    objs = [o for o in sc.objects if o.type == 'MESH']

    mn, mx = ml.bounds(objs)
    ctr = (mn + mx) / 2
    size = max(mx - mn)
    # board surface, not the top of the heatsink
    pcb = bpy.data.objects.get("PCB")
    pmn, pmx = ml.bounds([pcb]) if pcb else (mn, mx)
    top = pmx.z

    # --- the four terminal blocks the real board has, in millimetres off the board centre
    terminal("TB_left2", 2, -0.0160, 0.0105, top, along="y")
    terminal("TB_left3", 3, -0.0160, -0.0085, top, along="y")
    terminal("TB_right2", 2, 0.0160, 0.0105, top, along="y")
    terminal("TB_right3", 3, 0.0160, -0.0085, top, along="y")

    # --- eight M7 diodes, four down each side of the heatsink
    for i in range(4):
        y = 0.0165 - i * 0.0054
        diode("D_L%d" % i, -0.0113, y, top, rotz=0.0)
        diode("D_R%d" % i, 0.0113, y, top, rotz=math.pi)

    # --- 6-pin programming header along the bottom edge
    for i in range(6):
        x = -0.0064 + i * 0.00254
        cube("HDR_pin%d" % i, (0.00064, 0.00064, 0.0034), (x, -0.0190, top + 0.0017), m=M_BRASS)
    cube("HDR_body", (0.0158, 0.0028, 0.0026), (-0.00005, -0.0190, top + 0.0013), m=M_BLACK)

    # --- capacitor sleeve print
    tex = sleeve_texture("/downloads/blender/lib/sleeve.png")
    if tex:
        for name in ("Capacitor_15", "Capacitor_-15"):
            ob = bpy.data.objects.get(name)
            if not ob:
                continue
            m = bpy.data.materials.new("sleeve_" + name)
            m.use_nodes = True
            nt = m.node_tree
            b = nt.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*BLACK, 1)
            b.inputs["Roughness"].default_value = 0.28
            img = bpy.data.images.load(tex)
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.inputs[6].default_value = (*BLACK, 1)
            mix.inputs[7].default_value = (*INK, 1)
            nt.links.new(t.outputs["Color"], mix.inputs[0])
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
            ob.data.materials.clear()
            ob.data.materials.append(m)

    objs = [o for o in sc.objects if o.type == 'MESH']
    ml.tune_materials(objs)
    ml.author_palette(objs, "l298n")
    ml.repaint_silkscreen(objs, mask_color="#6d0d15", ink="#e9e9e5")

    # --- light: one strong key with a real shadow, weak fill, so the mask is not washed out
    ml.setup_world(sc, 0.28)
    ml.ground(sc, ctr, size, mn.z - size * 0.004)
    ml.card(sc, "key", ctr + Vector((-size*1.5, -size*1.9, size*2.1)), (size*1.6, size*1.1), 3.0, ctr)
    ml.card(sc, "fill", ctr + Vector((size*2.4, -size*1.2, size*0.9)), (size*2.2, size*1.6), 1.2, ctr)
    ml.card(sc, "rim", ctr + Vector((size*0.9, size*2.2, size*1.5)), (size*1.6, size*1.2), 1.6, ctr)
    ml.frame(sc, ctr, size, elev=1.55, side=0.55, front=-0.72, dist=3.4, fstop=22)

    sc.render.filepath = OUT
    bpy.ops.wm.save_as_mainfile(filepath="/downloads/blender/lib/l298n-hw095.blend")
    bpy.ops.render.render(write_still=True)
    print("DONE", OUT)


main()

"""Shared look for every component render: environment, lights, camera, materials.

Usage (headless):
  blender -b -P matlib.py -- <file.glb> <out.png> <width> <samples>
"""
import bpy, sys, math, os
from mathutils import Vector

# name -> (roughness, metallic, bump_strength, bump_scale, tint or None)
TUNE = {
    # metals
    "aluminum": (0.32, 1.0, 0.06, 900, None),
    "steel":    (0.30, 1.0, 0.05, 1100, None),
    "tin":      (0.26, 1.0, 0.05, 1200, None),
    "gold":     (0.22, 1.0, 0.02, 1400, None),
    "brass":    (0.28, 1.0, 0.03, 1000, None),
    # dielectrics
    "green":    (0.42, 0.0, 0.10, 700, None),   # solder mask over FR4
    "blue":     (0.46, 0.0, 0.10, 700, None),
    "black":    (0.52, 0.0, 0.12, 800, None),
    "white":    (0.48, 0.0, 0.10, 700, None),
}
DEFAULT = (0.45, 0.0, 0.08, 800, None)


def setup_world(scene, strength=1.0):
    env = os.environ.get("ENV_HDR")
    if env and os.path.exists(env):
        w = bpy.data.worlds.new("env_hdri")
        scene.world = w
        w.use_nodes = True
        nt = w.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        tex = nt.nodes.new("ShaderNodeTexEnvironment")
        tex.image = bpy.data.images.load(env)
        nt.links.new(tex.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        bg.inputs[1].default_value = strength
        return w
    w = bpy.data.worlds.new("env")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = strength
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(210)
    sky.sun_intensity = 0.35
    sky.altitude = 200.0
    sky.air_density = 1.6
    sky.dust_density = 1.2
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


def card(scene, name, loc, size, power, aim):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size[0]
    ld.size_y = size[1]
    ld.energy = power
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    scene.collection.objects.link(o)
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def tune_materials(objs):
    """Keep each material's existing base colour or texture, rebuild the shading around it."""
    seen = set()
    for o in objs:
        for m in o.data.materials:
            if not m or m.name in seen or not m.use_nodes:
                continue
            seen.add(m.name)
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf is None:
                continue
            key = next((k for k in TUNE if k in m.name.lower()), None)
            rough, metal, bump, scale, tint = TUNE[key] if key else DEFAULT
            # glTF drives roughness and metallic from a packed texture; an explicit
            # value only lands if the socket is not linked.
            for k in ("Roughness", "Metallic"):
                sock = bsdf.inputs[k]
                for l in list(sock.links):
                    nt.links.remove(l)
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
            for k in ("Alpha", "Transmission Weight", "Transmission"):
                if k in bsdf.inputs:
                    bsdf.inputs[k].default_value = 0.0 if "Transmission" in k else 1.0
            a = bsdf.inputs.get("Alpha")
            if a is not None and a.is_linked:
                for l in list(a.links):
                    nt.links.remove(l)
                a.default_value = 1.0
            m.blend_method = 'OPAQUE'
            m.use_backface_culling = False
            # glTF assets often arrive with transmission or alpha from KHR extensions.
            # These parts are opaque metal and opaque plastic.
            for k in ("Alpha", "Transmission Weight", "Transmission"):
                if k in bsdf.inputs:
                    bsdf.inputs[k].default_value = 0.0 if "Transmission" in k else 1.0
            m.blend_method = 'OPAQUE'
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.5
            if metal:
                bsdf.inputs["Anisotropic"].default_value = 0.35
            # micro-relief on top of whatever normal the asset already has
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = scale
            noise.inputs["Detail"].default_value = 8.0
            noise.inputs["Roughness"].default_value = 0.62
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump
            bmp.inputs["Distance"].default_value = 0.0003
            nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])



def srgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple((int(h[i:i+2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))


# Authored per-part palettes. Values are measured off the reference photograph with PIL
# (see PROGRESS.md); colour is sRGB hex, everything else is a real PBR value.
PALETTES = {
    "hcsr04": {
        "pcb_green":     dict(color="#a8101a", metallic=0.0, rough=0.38, bump=0.08, scale=650),
        "k8_xtal":       dict(color="#c8c8c4", metallic=1.0, rough=0.22, bump=0.03, scale=1200),
        "k8_mesh":       dict(color="#26262a", metallic=0.5, rough=0.66, bump=0.9, scale=5200),
        "header_black":  dict(color="#0c0c0f", metallic=0.0, rough=0.40, bump=0.05, scale=800),
        "ic_black":      dict(color="#101014", metallic=0.0, rough=0.36, bump=0.04, scale=900),
        "gold":          dict(color="#c9a227", metallic=1.0, rough=0.24, bump=0.02, scale=1300),
        "tin":           dict(color="#b9b9b6", metallic=1.0, rough=0.26, bump=0.03, scale=1100),
        "smd_tan":       dict(color="#8a6a4a", metallic=0.0, rough=0.5, bump=0.05, scale=900),
    },
    "l298n": {
        # the module in the reference photo is the red HW-095 board, not the green one
        "green":    dict(color="#5f0b12", metallic=0.0, rough=0.40, bump=0.09, scale=650),   # red solder mask
        "aluminum": dict(color="#1a1a1c", metallic=1.0, rough=0.48, bump=0.05, scale=900),   # black anodised heatsink
        "blue":     dict(color="#0a2b52", metallic=0.0, rough=0.42, bump=0.10, scale=600),   # blue nylon terminal blocks
        "black":    dict(color="#0d0d10", metallic=0.0, rough=0.34, bump=0.06, scale=800),   # cap sleeves, IC body, headers
        "steel":    dict(color="#9a9a98", metallic=1.0, rough=0.30, bump=0.04, scale=1100),  # diode leads, screws
        "brass":    dict(color="#b8873f", metallic=1.0, rough=0.28, bump=0.03, scale=1000),  # terminal screws
    },
}


def author_palette(objs, name):
    pal = PALETTES.get(name, {})
    seen = set()
    for o in objs:
        for m in o.data.materials:
            if not m or m.name in seen or not m.use_nodes:
                continue
            seen.add(m.name)
            key = next((k for k in pal if k in m.name.lower()), None)
            if key is None:
                continue
            spec = pal[key]
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf is None:
                continue
            # drop the asset's flat colour swatch and any packed roughness/metallic texture
            for sock in ("Base Color", "Roughness", "Metallic", "Alpha"):
                s = bsdf.inputs.get(sock)
                if s is not None:
                    for l in list(s.links):
                        nt.links.remove(l)
            bsdf.inputs["Base Color"].default_value = (*srgb(spec["color"]), 1.0)
            bsdf.inputs["Metallic"].default_value = spec["metallic"]
            bsdf.inputs["Roughness"].default_value = spec["rough"]
            bsdf.inputs["Alpha"].default_value = 1.0
            if spec["metallic"] > 0.5:
                bsdf.inputs["Anisotropic"].default_value = 0.35
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = spec["scale"]
            noise.inputs["Detail"].default_value = 8.0
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = spec["bump"]
            bmp.inputs["Distance"].default_value = 0.0003
            nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
            m.blend_method = 'OPAQUE'


def repaint_silkscreen(objs, mask_color="#8d111c", ink="#f4f4f0", rough=0.42, match="silkscreen"):
    """The silkscreen material carries a baked picture of the whole board face.
    Keep its artwork, throw away its colours: bright pixels are ink, the rest is mask."""
    seen = set()
    for o in objs:
        for m in o.data.materials:
            if not m or m.name in seen or not m.use_nodes:
                continue
            if match.lower() not in m.name.lower():
                continue
            seen.add(m.name)
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image), None)
            if bsdf is None or tex is None:
                continue
            for l in list(bsdf.inputs["Base Color"].links):
                nt.links.remove(l)
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
            rng = nt.nodes.new("ShaderNodeMapRange")
            rng.inputs["From Min"].default_value = 0.28
            rng.inputs["From Max"].default_value = 0.62
            nt.links.new(bw.outputs["Val"], rng.inputs["Value"])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.inputs[6].default_value = (*srgb(mask_color), 1.0)
            mix.inputs[7].default_value = (*srgb(ink), 1.0)
            nt.links.new(rng.outputs["Result"], mix.inputs[0])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = rough
            m.blend_method = 'OPAQUE'


def frame(scene, ctr, size, elev=0.85, side=0.62, front=-0.80, dist=3.4, lens=85, fstop=16):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cam = bpy.data.objects.new("cam", cd)
    scene.collection.objects.link(cam)
    d = size * dist
    cam.location = Vector(ctr) + Vector((d*side, d*front, d*elev))
    cam.rotation_euler = (Vector(ctr) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cd.dof.use_dof = True
    cd.dof.focus_distance = (Vector(ctr) - cam.location).length
    cd.dof.aperture_fstop = fstop
    scene.camera = cam
    return cam


def ground(scene, ctr, size, z=None):
    bpy.ops.mesh.primitive_plane_add(size=size*14, location=(ctr[0], ctr[1], (ctr[2] - size*0.5) if z is None else z))
    g = bpy.context.object
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.045, 0.046, 0.05, 1)
    b.inputs["Roughness"].default_value = 0.55
    g.data.materials.append(m)
    return g


def bounds(objs):
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return mn, mx


def build(path, out, W, S, palette=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = S
    sc.cycles.use_denoising = True
    sc.render.resolution_x = W
    sc.render.resolution_y = int(W * 0.56)
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = -1.1

    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn, mx = bounds(objs)
    ctr = (mn + mx) / 2
    size = max(mx - mn)

    tune_materials(objs)
    if palette:
        author_palette(objs, palette)
        repaint_silkscreen(objs, mask_color="#5f0b12", ink="#e9e9e5")
    setup_world(sc, 0.6)
    ground(sc, ctr, size, mn.z - size*0.004)

    card(sc, "key",  ctr + Vector((-size*1.6, -size*2.2, size*2.6)), (size*3.0, size*2.0), 22*size*size*60, ctr)
    card(sc, "fill", ctr + Vector(( size*2.6, -size*0.9, size*1.1)), (size*3.4, size*2.4), 8*size*size*60, ctr)
    card(sc, "rim",  ctr + Vector(( size*0.6,  size*2.6, size*1.8)), (size*2.2, size*1.6), 14*size*size*60, ctr)
    card(sc, "top",  ctr + Vector(( 0.0, -size*0.2, size*3.4)), (size*3.2, size*3.2), 9*size*size*60, ctr)

    frame(sc, ctr, size)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("DONE", out)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--")+1:]
    build(a[0], a[1], int(a[2]), int(a[3]), a[4] if len(a) > 4 else None)

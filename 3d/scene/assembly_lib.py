"""Load each part script's build() into one scene without running its main()."""
import bpy, sys, os, re, importlib.util
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if "--" not in sys.argv:
    sys.argv += ["--", "x.png", "100", "1"]


def load_part(fname, funcs=("build",), init_first=True):
    src = open(os.path.join(HERE, fname)).read()
    src = re.sub(r"\nmain\(\)\s*$", "\n", src.rstrip() + "\n")
    ns = {"__name__": "part_" + fname, "__file__": os.path.join(HERE, fname)}
    before = set(bpy.data.objects)
    exec(compile(src, fname, "exec"), ns)
    if init_first and "init" in ns and fname != "l298n_hw095.py":
        ns["init"]()
    for f in funcs:
        ns[f]()
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    return new


def bounds(objs):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx

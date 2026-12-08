import bpy, sys, math
from mathutils import Vector

path = sys.argv[-4]
out = sys.argv[-3]
W = int(sys.argv[-2])
S = int(sys.argv[-1])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = S
sc.cycles.use_denoising = True
sc.render.resolution_x = W
sc.render.resolution_y = int(W * 0.56)
sc.view_settings.view_transform = 'Filmic'

bpy.ops.import_scene.gltf(filepath=path)
objs = [o for o in sc.objects if o.type == 'MESH']
tris = 0
mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
mats = set()
for o in objs:
    me = o.data
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    for m in me.materials:
        if m: mats.add(m.name)
print("MESHES", len(objs), "TRIS", tris)
print("DIMS_MM", [round((mx[i]-mn[i])*1000, 2) for i in range(3)])
print("MATERIALS", sorted(mats))
for o in objs:
    print("OBJ", o.name, len(o.data.polygons))

ctr = (mn + mx) / 2
ctr.z = mn.z + (mx.z-mn.z)*0.5
size = max((mx - mn))
# ground just under the model
bpy.ops.mesh.primitive_plane_add(size=size*12, location=(ctr.x, ctr.y, mn.z - 0.0002))
gp = bpy.context.object
gm = bpy.data.materials.new("ground"); gm.use_nodes = True
b = gm.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.06, 0.06, 0.065, 1)
b.inputs["Roughness"].default_value = 0.6
gp.data.materials.append(gm)

cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 85
cam = bpy.data.objects.new("cam", cam_data); sc.collection.objects.link(cam)
d = size * 3.4
cam.location = ctr + Vector((d*0.62, -d*0.80, d*0.85))
cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = (ctr - cam.location).length
cam_data.dof.aperture_fstop = 16
sc.camera = cam

def area(name, loc, sz, power):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = sz; ld.energy = power
    o = bpy.data.objects.new(name, ld); o.location = loc
    sc.collection.objects.link(o)
    o.rotation_euler = (ctr - o.location).to_track_quat('-Z', 'Y').to_euler()
area("key", ctr + Vector((-0.30, -0.34, 0.42)), size*3.2, 60)
area("fill", ctr + Vector((0.40, -0.10, 0.16)), size*3.6, 18)
area("rim", ctr + Vector((0.10, 0.36, 0.28)), size*3.0, 26)
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.052, 0.06, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.5

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("DONE", out)

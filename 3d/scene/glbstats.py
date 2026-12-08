import bpy, sys
from mathutils import Vector
path = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
tris=0; mn=Vector((1e9,)*3); mx=Vector((-1e9,)*3); mats=set()
for o in objs:
    o.data.calc_loop_triangles(); tris+=len(o.data.loop_triangles)
    for c in o.bound_box:
        w=o.matrix_world@Vector(c)
        for i in range(3): mn[i]=min(mn[i],w[i]); mx[i]=max(mx[i],w[i])
    for m in o.data.materials:
        if m: mats.add(m.name)
print("STAT", path.split('/')[-1], "objs",len(objs),"tris",tris,"dims_mm",[round((mx[i]-mn[i])*1000,1) for i in range(3)],"mats",sorted(mats))

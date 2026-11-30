import bpy, math

bpy.ops.wm.read_factory_settings(use_empty=True)

SKIN = (0.30, 0.185, 0.12, 1.0)
TANK = (0.88, 0.88, 0.87, 1.0)
JEANS = (0.16, 0.26, 0.48, 1.0)
SHOES = (0.92, 0.92, 0.90, 1.0)
HAIR = (0.03, 0.03, 0.03, 1.0)
CHAIN = (0.85, 0.65, 0.20, 1.0)

mats = {}
for name, col, rough in [("Skin", SKIN, 0.55), ("Tank", TANK, 0.75), ("Jeans", JEANS, 0.8),
                         ("Shoes", SHOES, 0.6), ("Hair", HAIR, 0.5), ("Chain", CHAIN, 0.25)]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = rough
    if name == "Chain":
        bsdf.inputs["Metallic"].default_value = 1.0
    mats[name] = m


def shade(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


def prim(kind, name, loc, scale, rot=(0, 0, 0), mat=None, verts=16):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=verts, ring_count=max(8, verts // 2), location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, location=loc)
    else:
        bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True)
    if mat:
        ob.data.materials.append(mats[mat])
    shade(ob)
    return ob


prim("sphere", "Head", (0, 0, 1.63), (0.115, 0.125, 0.13), mat="Skin", verts=28)
prim("cube", "Hair", (0, 0.005, 1.70), (0.115, 0.125, 0.045), mat="Hair")
prim("cyl", "Neck", (0, 0, 1.47), (0.05, 0.05, 0.04), mat="Skin", verts=14)

prim("cube", "Chest", (0, 0, 1.27), (0.19, 0.115, 0.12), mat="Tank")
prim("cube", "Belly", (0, 0, 1.13), (0.165, 0.10, 0.055), mat="Tank")
prim("cube", "Belt", (0, 0, 1.065), (0.145, 0.095, 0.02), mat="Hair")
prim("cube", "Hips", (0, 0, 1.0), (0.15, 0.095, 0.045), mat="Jeans")

prim("cyl", "Chain", (0, -0.075, 1.44), (0.075, 0.02, 0.02), rot=(0, 0, 0), mat="Chain", verts=20)

for side in (-1, 1):
    sx = "L" if side > 0 else "R"
    prim("sphere", f"Shoulder_{sx}", (side * 0.215, 0, 1.36), (0.058, 0.058, 0.058), mat="Skin", verts=20)
    prim("cyl", f"UpperArm_{sx}", (side * 0.245, 0, 1.24), (0.052, 0.052, 0.115), rot=(0, 0.10 * side, 0), mat="Skin", verts=14)
    prim("cyl", f"Forearm_{sx}", (side * 0.295, 0, 1.0), (0.045, 0.045, 0.115), rot=(0, 0.04 * side, 0), mat="Skin", verts=14)
    prim("sphere", f"Hand_{sx}", (side * 0.315, 0, 0.845), (0.045, 0.038, 0.06), mat="Skin", verts=18)

    prim("cyl", f"Thigh_{sx}", (side * 0.085, 0, 0.845), (0.07, 0.07, 0.155), mat="Jeans", verts=16)
    prim("cyl", f"Shin_{sx}", (side * 0.085, 0, 0.505), (0.055, 0.055, 0.175), mat="Jeans", verts=16)
    prim("cube", f"Sock_{sx}", (side * 0.085, 0, 0.315), (0.055, 0.055, 0.025), mat="Shoes")
    prim("cube", f"Sneaker_{sx}", (side * 0.085, -0.05, 0.27), (0.062, 0.115, 0.035), mat="Shoes")

bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.data.objects:
    ob.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["Chest"]
bpy.ops.object.join()
cj = bpy.context.active_object
cj.name = "CJ"
bpy.ops.object.shade_smooth()

bpy.ops.mesh.primitive_plane_add(size=5, location=(0, 0, 0))
bpy.context.active_object.name = "Ground"
bpy.ops.object.light_add(type='SUN', location=(2.5, -2.5, 3.5))
sun = bpy.context.active_object
sun.data.energy = 3.5
sun.rotation_euler = (0.65, 0.15, 0.55)
bpy.ops.object.light_add(type='AREA', location=(-2, -1.5, 2))
fill = bpy.context.active_object
fill.data.energy = 150
fill.data.size = 3

bpy.ops.object.camera_add(location=(1.8, -2.9, 1.5), rotation=(1.32, 0, 0.55))
cam = bpy.context.active_object
cam.data.lens = 50
bpy.context.scene.camera = cam

w = bpy.data.worlds.new("World") if bpy.context.scene.world is None else bpy.context.scene.world
bpy.context.scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.86, 0.92, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.55

print("CJ_OBJECTS", len(bpy.data.objects))

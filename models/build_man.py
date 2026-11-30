import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)

SKIN = (0.87, 0.68, 0.55, 1.0)
SHIRT = (0.20, 0.45, 0.75, 1.0)
PANTS = (0.25, 0.27, 0.32, 1.0)
SHOES = (0.12, 0.12, 0.13, 1.0)
HAIR = (0.15, 0.10, 0.07, 1.0)

mats = {}
for name, col in [("Skin", SKIN), ("Shirt", SHIRT), ("Pants", PANTS), ("Shoes", SHOES), ("Hair", HAIR)]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = 0.6
    mats[name] = m


def prim(kind, name, loc, scale, rot=(0, 0, 0), mat=None, verts=16):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=verts, ring_count=max(8, verts // 2), location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, location=loc)
    elif kind == "cube":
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


def shade(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


prim("sphere", "Head", (0, 0, 1.62), (0.105, 0.12, 0.125), verts=24)
prim("sphere", "Hair", (0, -0.015, 1.665), (0.108, 0.122, 0.115), mat="Hair", verts=24)
prim("cyl", "Neck", (0, 0, 1.475), (0.045, 0.045, 0.035), mat="Skin", verts=12)
prim("cube", "Torso", (0, 0, 1.24), (0.155, 0.09, 0.19), mat="Shirt")
prim("cube", "Hips", (0, 0, 1.02), (0.13, 0.09, 0.045), mat="Pants")

for side in (-1, 1):
    sx = f"{'L' if side > 0 else 'R'}"
    prim("cyl", f"Shoulder_{sx}", (side * 0.19, 0, 1.385), (0.05, 0.05, 0.045), rot=(0, 0, 0), mat="Shirt", verts=12)
    prim("cyl", f"UpperArm_{sx}", (side * 0.225, 0, 1.25), (0.043, 0.043, 0.125), rot=(0, 0.12 * side, 0), mat="Shirt", verts=12)
    prim("cyl", f"Forearm_{sx}", (side * 0.265, 0, 1.015), (0.036, 0.036, 0.12), rot=(0, 0.05 * side, 0), mat="Skin", verts=12)
    prim("sphere", f"Hand_{sx}", (side * 0.28, 0, 0.865), (0.042, 0.035, 0.055), mat="Skin", verts=16)

    prim("cyl", f"Thigh_{sx}", (side * 0.07, 0, 0.86), (0.062, 0.062, 0.16), mat="Pants", verts=14)
    prim("cyl", f"Shin_{sx}", (side * 0.07, 0, 0.52), (0.05, 0.05, 0.17), mat="Pants", verts=14)
    prim("cube", f"Foot_{sx}", (side * 0.07, -0.045, 0.28), (0.052, 0.10, 0.028), mat="Shoes")

bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.data.objects:
    ob.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["Torso"]
bpy.ops.object.join()
man = bpy.context.active_object
man.name = "Man"

bpy.ops.object.shade_smooth()

# ground and light for preview
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0))
bpy.context.active_object.name = "Ground"

bpy.ops.object.light_add(type='SUN', location=(2, -2, 3))
sun = bpy.context.active_object
sun.data.energy = 3
sun.rotation_euler = (0.7, 0.2, 0.6)

bpy.ops.object.camera_add(location=(1.6, -2.6, 1.4), rotation=(1.35, 0, 0.55))
cam = bpy.context.active_object
cam.data.lens = 50
bpy.context.scene.camera = cam

w = bpy.context.scene.world
if w is None:
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 0.9, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'

print("MAN_OBJECTS", [o.name for o in bpy.data.objects])

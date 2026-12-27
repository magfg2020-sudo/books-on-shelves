"""One picture while working. blender -b --factory-startup -P look.py -- out.png"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mathutils import Vector
import books_on_shelves as A; A.register()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene
def box(x0, x1, y0, y1, z0, z1, c=(.5, .3, .16)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = C.object; o.scale = (x1-x0, y1-y0, z1-z0); m = bpy.data.materials.new('w'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (*c, 1); o.data.materials.append(m); return o
P = [box(-1, 1, .28, .3, 0, 2), box(-1, -.97, 0, .28, 0, 2), box(.97, 1, 0, .28, 0, 2), box(-.015, .015, 0, .28, 0, 2)] + [box(-.97, .97, 0, .28, z, z + .025) for z in (.05, .42, .79, 1.16, 1.53, 1.975)]
C.view_layer.update()
for o in P: o.select_set(True)
C.view_layer.objects.active = P[0]; bpy.ops.object.join(); vase = box(.3, .42, .08, .2, .815, 1.0, (.1, .3, .4))
for o in C.selected_objects: o.select_set(False)
P[0].select_set(True); C.view_layer.update()
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = (.5, -3, 1.2); c.rotation_euler = (Vector((0, 0, 1)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 42; C.view_layer.update()
import time; t = time.time(); print(bpy.ops.books.fill(), round(time.time() - t, 2), 's'); b = C.object; print(b.data['books'], len(b.books.shelves), len(b.data.vertices), [(round(s.length, 3), round(s.depth, 3), round(s.top, 3)) for s in b.books.shelves])
box(-5, 5, .3, .4, -1, 4, (.7, .68, .62)); box(-5, 5, -5, .3, -.1, 0, (.4, .3, .2))
l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = 90; l.data.size = 2; l.location = (-1.5, -2.5, 3); l.rotation_euler = (Vector((0, 0, 1)) - l.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.7, .75, .8, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5
sc.render.resolution_x, sc.render.resolution_y = 1500, 1300; sc.render.filepath = os.path.abspath(sys.argv[-1]); bpy.ops.render.render(write_still=True)

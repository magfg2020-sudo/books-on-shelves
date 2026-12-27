"""Listing pictures. blender -b --factory-startup -P promo.py -- shot outdir"""
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); up = os.path.dirname(here); sys.path[:0] = [here, os.path.join(up, 'scale-people')]
from mathutils import Vector
import books_on_shelves as A; A.register()
from scale_people import figure as F
shot, out = sys.argv[sys.argv.index('--') + 1:][:2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene; S = sc.books; OR = (.90, .20, .03, 1)
def mat(n, c, r=.6):
    k = bpy.data.materials.new(n); k.use_nodes = True; b = k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return k
def wood(n, a, b, r=.45, turn=(1.2, 9, 9)):
    k = mat(n, a, r); N, L = k.node_tree.nodes, k.node_tree.links; t, m, x, q = (N.new('ShaderNode' + i) for i in ('TexCoord', 'Mapping', 'TexNoise', 'ValToRGB')); m.inputs['Scale'].default_value = turn; x.inputs['Detail'].default_value = 6; x.inputs['Scale'].default_value = 2.5; x.inputs['Distortion'].default_value = 1.2
    q.color_ramp.elements[0].color, q.color_ramp.elements[1].color = (*a, 1), (*b, 1); q.color_ramp.elements[0].position, q.color_ramp.elements[1].position = .35, .68
    L.new(t.outputs['Object'], m.inputs[0]); L.new(m.outputs[0], x.inputs[0]); L.new(x.outputs[0], q.inputs[0]); L.new(q.outputs[0], N['Principled BSDF'].inputs[0]); return k
DARK, OAK, WALL, FLOOR, WHITE = wood('dark', (.035, .016, .009), (.085, .038, .018)), wood('oak', (.42, .25, .12), (.58, .38, .2)), mat('wall', (.045, .10, .095), .8), wood('floor', (.16, .075, .032), (.27, .14, .065), .35), mat('white', (.8, .79, .76), .5)
def box(x0, x1, y0, y1, z0, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = C.object; o.scale = (x1-x0, y1-y0, z1-z0); bpy.ops.object.transform_apply(location=False, scale=True); o.data.materials.append(m); return o
def pick(*O):
    for o in C.selected_objects: o.select_set(False)
    for o in O: o.select_set(True)
    C.view_layer.objects.active = O[0]; C.view_layer.update()
def case(x, w, h, n, m, y=0, d=.3, base=.12, t=.03, mids=0):
    """Bookcase with n shelves."""
    P = [box(x, x + w, y + d, y + d + .015, 0, h, m), box(x, x + t, y, y + d, 0, h, m), box(x + w - t, x + w, y, y + d, 0, h, m), box(x + t, x + w - t, y + .02, y + .04, 0, base, m)] + [box(x + t, x + w - t, y, y + d, z, z + t, m) for z in [base + (h - base - t) * i / n for i in range(n + 1)]] + [box(x + w * (i + 1) / (mids + 1) - t / 2, x + w * (i + 1) / (mids + 1) + t / 2, y, y + d, base, h - .001, m) for i in range(mids)]
    pick(*P); bpy.ops.object.join(); b = C.object.modifiers.new('b', 'BEVEL'); b.width = .002; return C.object
def fill(o, **k):
    for a, b in k.items(): setattr(S, a, b)
    pick(o); assert bpy.ops.books.fill() == {'FINISHED'}; C.view_layer.update(); return C.object
def cam(loc, at, lens=35, ortho=None):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = loc; c.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    if ortho: c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
    C.view_layer.update()
def lamp(p, at, e, size=1.5, c=(1, .8, .6)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = size; l.data.color = c; l.location = p; l.rotation_euler = (Vector(at) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
def world(c, s):
    sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = s
def vase(x, y, z, m, k=1):
    p = [(0, 0), (.05, 0), (.075, .05), (.08, .1), (.05, .17), (.03, .2), (.04, .23)]; n = 32; V = [(r * k * math.cos(a * math.tau / n), r * k * math.sin(a * math.tau / n), h * k) for r, h in p for a in range(n)]
    me = bpy.data.meshes.new('v'); me.from_pydata(V, [], [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(1, len(p) - 1) for j in range(n)] + [tuple(range(n, 2 * n))[::-1]]); o = bpy.data.objects.new('v', me); sc.collection.objects.link(o); o.location = (x, y, z); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); C.view_layer.update()
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True; sc.eevee.use_shadows = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
CER = mat('cer', (.75, .72, .66), .25); BLU = mat('blu', (.03, .10, .16), .2)
if shot in ('hero', 'cover'):
    box(-8, 8, .33, .5, 0, 4.5, WALL); box(-8, 8, -8, .33, -.1, 0, FLOOR); cam((1.1, -4.6, 1.5), (0, 0, 1.38), 33)
    K = [case(-3.9 + i * 1.3, 1.28, 2.85, 7, DARK) for i in range(6)]
    vase(-.05, .14, 1.71 - .0, CER) if False else None
    for i, o in enumerate(K): fill(o, style='OLD' if i % 3 else 'MIXED', fullness=.94, leaning=.3, piles=.2, mess=.3, inset=.02)
    w = F.add(C, location=(.95, -.75, 0), turn=math.radians(200), kind='WOMAN', pose='STAND', color=OR) if 'STAND' in {k for k in getattr(F, 'POSES', {'STAND': 0})} else F.add(C, location=(.95, -.75, 0), turn=math.radians(200), kind='WOMAN', color=OR)
    t = box(-1.75, -.75, -1.75, -1.15, .7, .74, OAK); [box(x, x + .05, y, y + .05, 0, .7, OAK) for x in (-1.7, -.85) for y in (-1.7, -1.25)]
    S.style, S.piles, S.fullness = 'MIXED', 1, 1
    from books_on_shelves import shelf as H
    for x, y, l, st in ((-1.6, -1.5, .27, 11),):
        p = H.Place(); p.at, p.x, p.back, p.ob, p.length, p.depth, p.top = Vector((x, y, .74)), Vector((1, 0, 0)), Vector((0, 1, 0)), t, .34, .25, .3; S.seed = st; pick(t); o = A.make(C, [p])
        for q in range(60):
            if o.data['books'] >= 4 and max(v.co.z for v in o.data.vertices) < .22: break
            o.books.seed += 1
    lamp((-2.5, -3.5, 3.6), (-1, 0, 1.2), 300, 1.2); lamp((3, -3, 3.4), (1, 0, 1.4), 210, 1.0, (1, .85, .7)); world((.45, .5, .6), .45)
    if shot == 'cover': sc.render.resolution_x = 1080; sc.camera.data.lens = 40
elif shot == 'styles':
    box(-8, 8, .33, .5, -1, 5, mat('w2', (.62, .58, .52), .9)); box(-8, 8, -8, .33, -1.1, -1, FLOOR); cam((0, -6, 1.02), (0, 0, .96), 50)
    for i, (st, k) in enumerate((('MIXED', {}), ('OLD', {}), ('PAPERBACK', {}), ('MODERN', dict(piles=.6, fullness=.75)), ('SETS', {}))):
        o = box(-1.35, 1.35, .05, .33, .02 + (4 - i) * .4, .05 + (4 - i) * .4, OAK); q = dict(fullness=.97, leaning=.25, piles=.12, mess=.3); q.update(k)
        for a, b in q.items(): setattr(S, a, b)
        S.style = st; pick(o); bpy.ops.books.fill(on_top=True)
    lamp((-2.5, -4, 3.4), (0, 0, 1), 170, 2, (1, .93, .85)); world((.6, .68, .8), .45)
elif shot == 'before':
    box(-8, 8, .33, .5, 0, 4.5, mat('w3', (.55, .20, .09), .9)); box(-8, 8, -8, .33, -.1, 0, FLOOR); cam((0, -5.2, 1.2), (0, 0, 1.0), 41)
    a = case(-1.75, 1.6, 2.0, 5, WHITE); b = case(.15, 1.6, 2.0, 5, WHITE)
    for d in (0, 1.9):
        vase(-1.0 + d, .15, .525 + .0, BLU, .95); vase(-1.42 + d, .15, 1.273, CER, .9)
    fill(b, style='MIXED', fullness=.93, leaning=.4, piles=.25, mess=.3, inset=.02)
    lamp((-2.2, -4, 3.4), (0, 0, 1), 150, 1.5, (1, .92, .82)); world((.6, .68, .8), .45)
elif shot == 'icon':
    box(-9, 9, .4, .5, -3, 5, mat('i', (.93, .86, .72), .9)); o = box(-.5, .5, 0, .3, -.04, 0, DARK); cam((.05, -3, .32), (0, 0, .125), ortho=.52); S.style, S.fullness, S.leaning, S.piles, S.thickness, S.size, S.mess = 'MIXED', 1, .8, 0, 1.5, 1, .1; S.seed = 8; pick(o); bpy.ops.books.fill(on_top=True)
    lamp((-1, -2, 2), (0, 0, .1), 40, .6, (1, .95, .9)); world((.8, .85, .95), .6); sc.render.resolution_x = sc.render.resolution_y = 256
sc.render.filepath = os.path.join(os.path.abspath(out), shot + '.png'); bpy.ops.render.render(write_still=True)

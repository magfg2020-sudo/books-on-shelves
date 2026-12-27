"""Installs the zip and uses every button. blender -b -P ops.py -- zip"""
import bpy, bmesh, sys, math, os, traceback
from mathutils import Vector, Matrix
def main():
    z = sys.argv[-1]; bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True); assert 'bl_ext.user_default.books_on_shelves' in bpy.context.preferences.addons
    C = bpy.context; sc = C.scene
    def wipe():
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    def box(x0, x1, y0, y1, z0, z1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = C.object; o.scale = (x1-x0, y1-y0, z1-z0); C.view_layer.update(); return o
    def pick(*O):
        for o in C.selected_objects: o.select_set(False)
        for o in O: o.select_set(True)
        C.view_layer.objects.active = O[0]; C.view_layer.update()
    def case(back=True, join=True, mid=True):
        P = [box(-1, -.97, 0, .28, 0, 1.6), box(.97, 1, 0, .28, 0, 1.6)] + [box(-.97, .97, 0, .28, z, z + .025) for z in (.05, .45, .85, 1.575)] + ([box(-1, 1, .28, .3, 0, 1.6)] if back else []) + ([box(-.01, .01, 0, .28, 0, 1.57)] if mid else [])
        if join: pick(*P); bpy.ops.object.join(); return [C.object]
        return P
    ours = lambda: [o for o in bpy.data.objects if o.type == 'MESH' and o.books.on]
    def cam(p):
        c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = p; C.view_layer.update()
    def closed(o):
        b = bmesh.new(); b.from_mesh(o.data); e = sum(not x.is_manifold for x in b.edges); v = b.calc_volume(signed=True); b.free(); assert e == 0, ('open edges', e); assert v > 0, 'inside out'
    def inside(o, lo, hi, m=Matrix()):
        P = [m @ (o.matrix_world @ v.co) for v in o.data.vertices]; a = [min(p[i] for p in P) for i in range(3)]; b = [max(p[i] for p in P) for i in range(3)]; assert all(a[i] >= lo[i] - 1e-3 and b[i] <= hi[i] + 1e-3 for i in range(3)), (a, b)
    fill = lambda **k: (bpy.ops.books.fill(**k), C.view_layer.update())[0]
    # A bookcase, joined and in parts, turned, scaled, mirrored
    for join in (True, False):
        wipe(); cam((0, -3, 1)); P = case(join=join); pick(*P); fill(); O = ours(); n = sum(max(1, len(o.books.shelves)) for o in O); print('joined' if join else 'parts', 'objects', len(O), 'shelves', n, 'books', sum(o.data['books'] for o in O)); assert n == 6
        for o in O: closed(o); inside(o, (-.97, 0, .07), (.97, .28, 1.58))
        for o in O:
            f = [p for p in o.data.polygons if p.material_index == 1]; q = sum(((o.matrix_world.to_3x3() @ p.normal).normalized().y < -.3) for p in f if abs(p.normal.z) < .5) / len(f); assert q > .8, ('spines to the front', q)
    k = ours(); pick(*P); r = fill(); assert r == {'CANCELLED'} and len(ours()) == len(k); print('twice: nothing doubled')
    for name, M in (('turned', Matrix.Translation((3, 2, .5)) @ Matrix.Rotation(.7, 4, 'Z')), ('scaled', Matrix.Diagonal((1.5, 1.2, 1.1, 1))), ('mirrored', Matrix.Diagonal((-1, 1, 1, 1)))):
        wipe(); cam((9, 9, 9)); P = case(); P[0].matrix_world = M @ P[0].matrix_world; pick(*P); fill(); O = ours(); assert len(O) == 1 and len(O[0].books.shelves) == 6, (name, len(O)); closed(O[0]); inside(O[0], (-.97, 0, .07), (.97, .28, 1.58), M.inverted()); print(name, O[0].data['books'])
        P[0].location += Vector((1, 0, 0)); C.view_layer.update(); inside(O[0], (-.97, 0, .07), (.97, .28, 1.58), (Matrix.Translation((1, 0, 0)) @ M).inverted())
    # Without a back the books look at the viewer
    for y in (-4, 4):
        wipe(); cam((0, y, 1)); P = case(back=False); pick(*P); fill(); o = ours()[0]; assert (o.matrix_world.to_3x3() @ Vector((0, 1, 0))).y * y < 0
    print('no back panel: looks at the viewer')
    # Things on the shelf, and the top
    wipe(); cam((0, -3, 1)); P = case(mid=False); v = box(.2, .3, .1, .2, .475, .7); pick(*P); fill(); o = ours()[0]; L = sorted((round((o.matrix_world @ Vector(s.at)).z, 2), round(s.length, 2)) for s in o.books.shelves); print('vase', L); assert len(L) == 4; bpy.ops.object.delete()
    pick(*P); assert not ours(); fill(on_top=True); assert len(ours()[0].books.shelves) == 5; print('on top')
    # One board on a wall, a thin plane, a table, a sphere
    wipe(); cam((0, -3, 1)); b = box(-.6, .6, 0, .2, 1, 1.03); w = box(-3, 3, .2, .3, 0, 3); pick(b); fill(); inside(ours()[0], (-.6, 0, 1.029), (.6, .2, 1.55)); print('single board', ours()[0].data['books'])
    wipe(); b = box(-1, 1, -1, 1, .7, .75); pick(b); assert fill() == {'CANCELLED'}; bpy.ops.mesh.primitive_uv_sphere_add(); assert fill() == {'CANCELLED'}; print('table and ball refused')
    # Settings, same, shuffle, plain, undo, save
    wipe(); bpy.ops.books.single(); a = C.object; bpy.ops.books.single(); b = C.object; b.location.x = 2; C.view_layer.update()
    import hashlib; look = lambda o: hashlib.md5(b''.join(bytes(str(tuple(round(c, 5) for c in v.co)), 'ascii') for v in o.data.vertices)).hexdigest()
    n = look(b); assert n != look(a); b.books.style = 'SETS'; b.books.fullness = .5; b.books.length = 1.5; assert look(b) != n; closed(b); inside(b, (2, 0, 0), (3.5, .25, .5))
    for st in ('MIXED', 'OLD', 'PAPERBACK', 'MODERN'): b.books.style = st; closed(b); print(st, b.data['books'], len(b.data.polygons))
    pick(b, a); bpy.ops.books.same(); assert a.books.style == 'MODERN' and abs(a.books.fullness - .5) < 1e-6 and abs(a.books.length - .8) < 1e-6; n = look(a); bpy.ops.books.shuffle(); assert look(a) != n
    m = bpy.data.materials.new('mine'); a.data.materials[0] = m; a.books.size = .8; assert a.data.materials[0] == m; print('own material stays')
    f = os.path.join(bpy.app.tempdir, 'x.blend'); n = look(a); name = a.name; bpy.ops.wm.save_as_mainfile(filepath=f); bpy.ops.wm.open_mainfile(filepath=f); a = bpy.data.objects[name]; assert a.books.on and look(a) == n; a.books.size = 1.2; assert look(a) != n; print('saved and opened')
    for o in bpy.context.selected_objects: o.select_set(False)
    a.select_set(True); bpy.context.view_layer.objects.active = a; bpy.ops.books.plain(); assert not a.books.on; n = look(a); a.books.size = 2; assert look(a) == n; print('plain')
    import time; t = time.time(); b = bpy.data.objects[[o.name for o in bpy.data.objects if o.type == 'MESH' and o.books.on][0]]; b.books.length = 60; b.books.fullness = 1; print('60 m:', b.data['books'], 'books', round(time.time() - t, 2), 's')
    bpy.ops.preferences.addon_disable(module='bl_ext.user_default.books_on_shelves'); print('ALL OK')
try: main()
except Exception: traceback.print_exc(); sys.stdout.flush(); os._exit(1)

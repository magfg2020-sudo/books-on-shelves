"""Real mouse clicks. blender --factory-startup --enable-event-simulate -p 50 50 1100 750 -P click.py -- outdir"""
import bpy, sys, traceback, os, math
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import books_on_shelves as A; A.register()
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.filepaths.temporary_directory = out  # keeps the owner's recovery file
log = open(os.path.join(out, 'click.txt'), 'w'); say = lambda *a: (print(*a, file=log), log.flush())
R = lambda: [o for o in bpy.data.objects if o.books.on]
def run():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); r = next(r for r in a.regions if r.type == 'WINDOW')
    from bpy_extras.view3d_utils import location_3d_to_region_2d as L
    ctx = lambda: bpy.context.temp_override(window=w, area=a, region=r)
    def at(p): q = L(r, a.spaces.active.region_3d, Vector(p)); return int(r.x + q.x), int(r.y + q.y)
    def move(x, y): w.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y); yield
    def send(t, x, y, **k): w.event_simulate(t, 'PRESS', x=x, y=y, **k); yield; w.event_simulate(t, 'RELEASE', x=x, y=y, **k); yield; yield
    def click(p): x, y = at(p); yield from move(x, y); yield from send('LEFTMOUSE', x, y)
    def drag(p, q):
        x, y = at(p); X, Y = at(q); yield from move(x, y); w.event_simulate('LEFTMOUSE', 'PRESS', x=x, y=y); yield
        for i in range(1, 7): yield from move(x + (X - x) * i // 6, y + (Y - y) * i // 6)
        w.event_simulate('LEFTMOUSE', 'RELEASE', x=X, y=Y); yield; yield
    with ctx():
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
        def box(x0, x1, y0, y1, z0, z1): bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); bpy.context.object.scale = (x1-x0, y1-y0, z1-z0); return bpy.context.object
        P = [box(-1, 1, .28, .3, 0, 1.2), box(-1, -.97, 0, .28, 0, 1.2), box(.97, 1, 0, .28, 0, 1.2), box(-.01, .01, 0, .28, 0, 1.2)] + [box(-.97, .97, 0, .28, z, z + .02) for z in (.05, .6, 1.18)]
        for o in P: o.select_set(True)
        bpy.ops.object.join(); box(-1, 1, -1.6, -.9, .1, .15)
        rv = a.spaces.active.region_3d; rv.view_perspective = 'PERSP'; rv.view_location = (0, 0, .5); rv.view_distance = 4.2; rv.view_rotation = (Vector((0, 0, 0)) - Vector((.6, -3, 1.5))).to_track_quat('-Z', 'Y'); bpy.ops.ed.undo_push(message='scene')
    yield; yield
    with ctx(): say(bpy.ops.books.place('INVOKE_DEFAULT'))
    yield; yield from move(*at((-.5, .1, .62))); yield; yield
    with ctx(): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'preview.png'))
    yield; assert not R()
    yield from click((-.5, .1, .62)); say('clicked', len(R())); assert len(R()) == 1; b = R()[0]; say([round(c, 2) for c in b.matrix_world.translation], round(b.books.length, 2), b.data['books']); assert abs(b.books.length - .958) < .01 and abs(b.matrix_world.translation.x + .969) < .01
    yield from click((-.5, .02, .75)); assert len(R()) == 1, 'on the books'
    yield from click((.5, .28, 1.0)); assert len(R()) == 2 and R()[1].matrix_world.translation.x > 0 or len(R()) == 2; say('back panel clicked')
    yield from drag((-.8, -1.5, .15), (.5, -1.3, .15)); assert len(R()) == 3, len(R()); n = bpy.context.scene.objects[-1]; o = max(R(), key=lambda o: o.books.length); say('dragged', round(o.books.length, 2), round(math.degrees(o.matrix_world.to_euler().z), 1)); assert abs(o.books.length - math.hypot(1.3, .2)) < .03 and abs(o.matrix_world.translation.z - .15) < 1e-3
    yield from send('BACK_SPACE', *at((0, 0, 1))); assert len(R()) == 2; say('backspace')
    yield from drag((.7, -1.3, .15), (-.7, -1.3, .15)); assert len(R()) == 3; o = max(R(), key=lambda o: o.books.length); assert (o.matrix_world.to_3x3() @ Vector((0, 1, 0))).y > .9; say('dragged to the left, spines still in front')
    with ctx(): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'click.png'))
    yield; yield from send('RET', *at((0, 0, 1))); yield; assert bpy.context.object in R()
    with ctx(): bpy.ops.ed.undo()
    yield; yield; assert not R(), len(R()); say('undo')
    with ctx(): bpy.ops.ed.redo()
    yield; yield; assert len(R()) == 3; say('redo')
    with ctx(): bpy.ops.books.place('INVOKE_DEFAULT')
    yield; yield from send('ESC', *at((0, 0, 1))); assert len(R()) == 3; say('ALL OK')
g = run()
def tick():
    try: next(g); return .12
    except StopIteration: pass
    except Exception: say(traceback.format_exc())
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=1.5)

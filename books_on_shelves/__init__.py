# SPDX-License-Identifier: GPL-3.0-or-later
"""Books on Shelves: click a shelf and it fills with books."""
import bpy
import gpu
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from . import build as B
from . import shelf as S

STYLE = [("MIXED", "Mixed", "Hard covers and paperbacks of all sizes"), ("OLD", "Old library", "Bound in leather and cloth, brown, green and red"), ("PAPERBACK", "Paperbacks", "Small, all nearly the same height"),
         ("MODERN", "Calm colours", "White, sand and grey, some large picture books"), ("SETS", "Sets", "Volumes that belong together")]
MATS = ("Cover", "Spine", "Pages")
SKIP = {"rna_type", "name", "on", "shelves", "seed", "length", "depth", "top"}
Z = Vector((0, 0, 1))
_quiet = False


def _changed(self, _context):
    if not _quiet and isinstance(self.id_data, bpy.types.Object) and self.on:
        B.rebuild(self.id_data)


class BOOKS_shelf(bpy.types.PropertyGroup):
    at: FloatVectorProperty(size=3)
    length: FloatProperty()
    depth: FloatProperty()
    top: FloatProperty()


class BOOKS_settings(bpy.types.PropertyGroup):
    on: BoolProperty()
    shelves: CollectionProperty(type=BOOKS_shelf)
    style: EnumProperty(name="Style", items=STYLE, update=_changed)
    length: FloatProperty(name="Length", default=.8, min=.02, soft_max=5, max=100, unit="LENGTH", update=_changed)
    depth: FloatProperty(name="Room to the back", default=.25, min=.03, soft_max=.6, max=5, unit="LENGTH", update=_changed)
    top: FloatProperty(name="Room above", default=.5, min=.03, soft_max=.6, max=5, unit="LENGTH", update=_changed, description="No book is taller than this")
    fullness: FloatProperty(name="Fullness", default=.92, min=.1, max=1, subtype="FACTOR", update=_changed, description="Lower leaves gaps between the books")
    size: FloatProperty(name="Book size", default=1, min=.3, soft_max=2, max=20, update=_changed, description="1 is the size of real books")
    thickness: FloatProperty(name="Thickness", default=1, min=.3, soft_max=2.5, max=10, update=_changed)
    leaning: FloatProperty(name="Leaning", default=.35, min=0, max=1, subtype="FACTOR", update=_changed, description="How many books lean on their neighbour")
    piles: FloatProperty(name="Piles", default=.2, min=0, max=1, subtype="FACTOR", update=_changed, description="How often books lie on top of each other")
    mess: FloatProperty(name="Untidy", default=.4, min=0, max=1, subtype="FACTOR", update=_changed, description="0 puts all spines in one line")
    inset: FloatProperty(name="Set back", default=.01, min=0, soft_max=.2, max=2, unit="LENGTH", update=_changed, description="From the front edge of the shelf to the spines")
    seed: IntProperty(name="Seed", default=1, min=0, update=_changed)
    detail: IntProperty(name="Round spines", default=3, min=1, max=8, update=_changed, description="Faces across a round spine. 1 makes the lightest mesh")


def current(context):
    ob = context.object
    return ob if ob and ob.type == "MESH" and ob.books.on else None


def rows(context):
    return [o for o in context.selected_objects if o.type == "MESH" and o.books.on]


def _object_mode(context):
    if context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def _select(context, obs):
    for o in context.selected_objects:
        o.select_set(False)
    for o in obs:
        if o.visible_get():
            o.select_set(True)
            context.view_layer.objects.active = o


def copy_settings(src, s):
    global _quiet
    _quiet = True
    try:
        for k in s.bl_rna.properties.keys():
            if k not in SKIP:
                setattr(s, k, getattr(src, k))
    finally:
        _quiet = False


def make(context, places):
    """One object with books for places that look the same way."""
    global _quiet
    src = (current(context) or context.scene).books
    first = places[0]
    home = first.ob.users_collection[0] if first.ob and first.ob.users_collection else context.collection
    if home.library or home not in {context.scene.collection, *context.scene.collection.children_recursive}:
        home = context.scene.collection
    ob = bpy.data.objects.new("Books", bpy.data.meshes.new("Books"))
    home.objects.link(ob)
    s = ob.books
    copy_settings(src, s)
    m = S.matrix(first)
    inv = m.inverted()
    _quiet = True
    try:
        s.seed = context.scene.books.seed
        context.scene.books.seed += 1
        s.length, s.depth, s.top = first.length, first.depth, first.top
        if len(places) > 1:
            for p in places:
                t = s.shelves.add()
                t.at, t.length, t.depth, t.top = inv @ p.at, p.length, p.depth, p.top
    finally:
        _quiet = False
    s.on = True
    for name in MATS:
        ob.data.materials.append(B.material(name))
    if first.ob:
        ob.parent = first.ob
        ob.matrix_parent_inverse = first.ob.matrix_world.inverted_safe()
    ob.matrix_world = m
    B.rebuild(ob)
    return ob


def viewer(context):
    if context.region_data:
        return context.region_data.view_matrix.inverted().translation
    return context.scene.camera.matrix_world.translation if context.scene.camera else Vector((0, -100, 0))


class BOOKS_OT_fill(bpy.types.Operator):
    bl_idname = "books.fill"
    bl_label = "Fill Selected Shelves"
    bl_description = "Finds the boards of the selected shelves and fills them. Things that stand there are left alone"
    bl_options = {"REGISTER", "UNDO"}
    on_top: BoolProperty(name="Also on top", default=False, description="Also where no board is above")

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and any(o.type == "MESH" and not o.books.on for o in context.selected_objects)

    def execute(self, context):
        cast = S.Caster(context)
        eye = viewer(context)
        found = []
        for ob in [o for o in context.selected_objects if o.type == "MESH" and not o.books.on]:
            for part in S.regions(context, ob):
                found += S.places(cast, part, eye, ob)
        under = [p for p in found if not p.open]
        if under and not self.on_top:
            left, found = len(found) - len(under), under
        else:
            left = 0
        # A place under our own books is taken already
        found = [p for p in found if not _taken(context, p)]
        if not found:
            self.report({"WARNING"}, "No free shelf found. It must be a mesh with flat boards, up to 80 cm deep")
            return {"CANCELLED"}
        groups = {}
        for p in found:
            groups.setdefault((p.ob.name, round(p.x.x, 2), round(p.x.y, 2)), []).append(p)
        made = [make(context, g) for g in groups.values()]
        _select(context, made)
        n = sum(o.data["books"] for o in made)
        self.report({"INFO"}, f"{n} books on {len(found)} shelves" + (f". Without a board above: {left}, tick Also on top to fill them" if left else ""))
        return {"FINISHED"}


def _taken(context, p):
    """Our own books stand there already."""
    deps = context.evaluated_depsgraph_get()
    for f in (.1, .3, .5, .7, .9):
        start = p.at + p.x * p.length * f + p.back * p.depth * .3 + Z * (p.top - .003)
        ok, _, _, _, ob, _ = context.scene.ray_cast(deps, start, -Z, distance=p.top - .006)
        if ok and S.ours(ob):
            return True
    return False


class BOOKS_OT_place(bpy.types.Operator):
    bl_idname = "books.place"
    bl_label = "Click Shelves or Drag a Row"
    bl_description = "Click a shelf and it fills up. Or press and drag along a table or a board for a row of any length"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == "VIEW_3D"

    def invoke(self, context, _event):
        _object_mode(context)
        self.area = context.area
        self.made, self.spots, self.why, self.start, self.key = [], [], "", None, None
        self.lines = bpy.types.SpaceView3D.draw_handler_add(self._draw, (context,), "WINDOW", "POST_PIXEL")
        context.window.cursor_modal_set("CROSSHAIR")
        self._text()
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _text(self):
        t = f"Click a shelf, or drag a row ({len(self.made)})   |   Backspace: remove the last one   |   Enter, right click or Esc: done"
        self.area.header_text_set(t + (f"   |   {self.why}" if self.why else ""))

    def _draw(self, context):
        if context.area != self.area or not self.spots:
            return
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        gpu.state.line_width_set(2)
        shader.bind()
        for s in self.spots:
            up = Z * min(s.top, .3)
            a, b = s.at, s.at + s.x * s.length
            c = [a, b, b + s.back * s.depth, a + s.back * s.depth]
            pts = [view3d_utils.location_3d_to_region_2d(context.region, context.region_data, p) for p in c + [p + up for p in c]]
            if not all(pts):
                continue
            flat = [(p.x, p.y, 0) for p in pts]
            shader.uniform_float("color", (1, .55, .1, .22))
            batch_for_shader(shader, "TRIS", {"pos": [flat[i] for i in (0, 1, 2, 0, 2, 3)]}).draw(shader)
            shader.uniform_float("color", (1, .55, .1, 1))
            batch_for_shader(shader, "LINES", {"pos": [flat[i] for i in (0, 1, 1, 2, 2, 3, 3, 0, 4, 5, 5, 6, 6, 7, 7, 4, 0, 4, 1, 5, 2, 6, 3, 7)]}).draw(shader)
        gpu.state.line_width_set(1)
        gpu.state.blend_set("NONE")

    def _hit(self, context, region, xy):
        rv = self.area.spaces.active.region_3d
        d = view3d_utils.region_2d_to_vector_3d(region, rv, xy)
        o = view3d_utils.region_2d_to_origin_3d(region, rv, xy)
        ok, p, n, i, ob, _ = context.scene.ray_cast(context.evaluated_depsgraph_get(), o, d)
        return (ob.original, p, n.normalized(), i, d) if ok else None

    def _find(self, context, region, xy):
        """The compartment under the mouse."""
        self.spots, self.why = [], ""
        h = self._hit(context, region, xy)
        if h is None:
            return
        ob, p, n, i, d = h
        if ob.type != "MESH":
            self.why = "This is not a mesh: convert it first (Object > Convert > Mesh)"
            return
        if ob.books.on:
            self.why = "There are books already"
            return
        if n.z < .998:
            # The back panel or a side: what is below it counts
            q = p - d * .02
            deps = context.evaluated_depsgraph_get()
            ok, p, n, i, below, _ = context.scene.ray_cast(deps, q, -Z, distance=1)
            if not ok or n.normalized().z < .998 or below.type != "MESH" or below.original.books.on:
                self.why = "Point at a shelf board"
                return
            ob = below.original
        if (ob.name, i) != self.key:
            # Only the found places are kept, the search itself is slow in large scenes
            self.key = (ob.name, i)
            parts = S.regions(context, ob, i)
            self.cache = [s for part in parts for s in S.places(S.Caster(context), part, viewer_of(self.area), ob)]
        near = [s for s in self.cache if -.001 <= (p - s.at).dot(s.x) <= s.length + .001 and (p - s.at).dot(s.back) <= s.depth + .02]
        self.spots = near[:1]
        if not near:
            self.why = "Press and drag to make a row here" if not self.cache else "No room here"

    def _row(self, context, region, xy):
        """The row from the start to the mouse, on the same height."""
        rv = self.area.spaces.active.region_3d
        d = view3d_utils.region_2d_to_vector_3d(region, rv, xy)
        o = view3d_utils.region_2d_to_origin_3d(region, rv, xy)
        ob, a = self.start[0], self.start[1]
        if abs(d.z) < 1e-6:
            return
        b = o + d * ((a.z - o.z) / d.z)
        e = b - a
        if e.length < .05 or e.length > 50 or (b - o).dot(d) < 0:
            self.spots = []
            return
        s = S.Place()
        x = e.normalized()
        back = Z.cross(x)
        # The spines look at the viewer
        if back.dot(viewer_of(self.area) - a) > 0:
            x, back, a, b = -x, -back, b, a
        s.x, s.back, s.length, s.at, s.ob, s.open = x, back, e.length, a, ob, True
        cast = S.Caster(context)
        deep = [h[0] for f in (.1, .5, .9) if (h := cast(a + x * e.length * f + Z * .03, back, .32))]
        tall = [h[0] for f in (.02, .25, .5, .75, .98) if (h := cast(a + x * e.length * f + back * .1 + Z * .004, Z, S.OPEN))]
        s.depth, s.top = max(.05, min(deep + [.32])), max(.05, min(tall + [S.OPEN]))
        self.spots = [s]

    def cancel(self, context):
        self._end(context)

    def _end(self, context):
        bpy.types.SpaceView3D.draw_handler_remove(self.lines, "WINDOW")
        context.window.cursor_modal_restore()
        self.area.header_text_set(None)
        self.area.tag_redraw()
        if not self.made:
            return {"CANCELLED"}
        _select(context, [self.made[-1]])
        return {"FINISHED"}

    def modal(self, context, event):
        press = event.value in {"PRESS", "DOUBLE_CLICK"}
        if press and event.type in {"ESC", "RIGHTMOUSE", "RET", "NUMPAD_ENTER"}:
            if self.start:
                self.start, self.spots = None, []
                self.area.tag_redraw()
                return {"RUNNING_MODAL"}
            return self._end(context)
        if press and (event.type == "BACK_SPACE" or (event.type == "Z" and (event.ctrl or event.oskey))):
            if self.made:
                ob = self.made.pop()
                me = ob.data
                bpy.data.objects.remove(ob)
                bpy.data.meshes.remove(me)
                self.spots, self.key = [], None
                self._text()
                self.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type not in {"LEFTMOUSE", "MOUSEMOVE"} or self.area.spaces.active.type != "VIEW_3D":
            return {"PASS_THROUGH"}
        x, y = event.mouse_x, event.mouse_y
        region = next(r for r in self.area.regions if r.type == "WINDOW")
        inside = [r.type for r in self.area.regions if r.width > 1 and r.height > 1 and r.x <= x < r.x + r.width and r.y <= y < r.y + r.height] == ["WINDOW"]
        xy = Vector((x - region.x, y - region.y))
        if event.type == "MOUSEMOVE":
            if self.start:
                if (xy - self.start[2]).length > 8:
                    self.dragged = True
                if self.dragged:
                    self._row(context, region, xy)
            elif inside:
                self._find(context, region, xy)
            else:
                self.spots, self.why = [], ""
            self._text()
            self.area.tag_redraw()
            return {"RUNNING_MODAL"} if self.start else {"PASS_THROUGH"}
        if press:
            if not inside:
                return {"PASS_THROUGH"}
            self._find(context, region, xy)
            h = self._hit(context, region, xy)
            if h and h[0].type == "MESH" and h[2].z > .998:
                self.start, self.dragged = (h[0], h[1], xy), False
            elif self.spots:
                self._add(context)
            else:
                self.report({"WARNING"}, self.why or "Click on a shelf")
            return {"RUNNING_MODAL"}
        if event.value == "RELEASE" and self.start:
            if self.dragged:
                self._row(context, region, xy)
            self.start = None
            if self.spots:
                self._add(context)
            else:
                self.report({"WARNING"}, self.why or "Click on a shelf")
            self._text()
            self.area.tag_redraw()
            return {"RUNNING_MODAL"}
        return {"PASS_THROUGH"}

    def _add(self, context):
        self.made.append(make(context, self.spots))
        self.spots, self.key = [], None
        context.view_layer.update()
        self._text()
        self.area.tag_redraw()


def viewer_of(area):
    return area.spaces.active.region_3d.view_matrix.inverted().translation


class BOOKS_OT_single(bpy.types.Operator):
    bl_idname = "books.single"
    bl_label = "Row at the 3D Cursor"
    bl_description = "A row without a shelf, with the settings below"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        _object_mode(context)
        s = (current(context) or context.scene).books
        p = S.Place()
        p.at, p.x, p.back, p.ob = context.scene.cursor.location.copy(), Vector((1, 0, 0)), Vector((0, 1, 0)), None
        p.length, p.depth, p.top = s.length, s.depth, s.top
        _select(context, [make(context, [p])])
        return {"FINISHED"}


class BOOKS_OT_shuffle(bpy.types.Operator):
    bl_idname = "books.shuffle"
    bl_label = "Other Books"
    bl_description = "Puts other books on all selected shelves"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(rows(context))

    def execute(self, context):
        for ob in rows(context):
            ob.books.seed += 101
        return {"FINISHED"}


class BOOKS_OT_same(bpy.types.Operator):
    bl_idname = "books.same"
    bl_label = "Same for All Selected"
    bl_description = "Gives the settings of the active books to the other selected ones"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and current(context) is not None and len(rows(context)) > 1

    def execute(self, context):
        src = current(context)
        for ob in rows(context):
            if ob != src:
                copy_settings(src.books, ob.books)
                B.rebuild(ob)
        return {"FINISHED"}


class BOOKS_OT_plain(bpy.types.Operator):
    bl_idname = "books.plain"
    bl_label = "Make Plain Mesh"
    bl_description = "Ends the settings, so that you can model on by hand"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(rows(context))

    def execute(self, context):
        for ob in rows(context):
            ob.books.on = False
        return {"FINISHED"}


class BOOKS_PT_main(bpy.types.Panel):
    bl_label = "Books on Shelves"
    bl_idname = "BOOKS_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Books"

    def draw(self, context):
        lay = self.layout
        ob = current(context)
        col = lay.column(align=True)
        col.scale_y = 1.3
        col.operator("books.fill", icon="ALIGN_BOTTOM")
        col.operator("books.place", icon="ADD")
        col.operator("books.single", icon="OBJECT_ORIGIN")
        s = (ob or context.scene).books
        lay.label(text=f"Settings of {ob.name}" if ob else "Settings for the next ones", icon="OBJECT_DATA" if ob else "SETTINGS")
        col = lay.column()
        col.use_property_split = True
        col.use_property_decorate = False
        for k in ("style", "fullness", "size", "thickness", "leaning", "piles", "mess", "inset"):
            col.prop(s, k)
        if not ob or not s.shelves:
            for k in ("length", "depth", "top"):
                col.prop(s, k)
        col.prop(s, "detail")
        if ob:
            col.prop(s, "seed")
            lay.label(text=f"{ob.data.get('books', 0)} books" + (f" on {len(s.shelves)} shelves" if s.shelves else ""))
            col = lay.column(align=True)
            col.operator("books.shuffle", icon="FILE_REFRESH")
            col.operator("books.same", icon="DUPLICATE")
            col.operator("books.plain", icon="MESH_DATA")


CLASSES = (BOOKS_shelf, BOOKS_settings, BOOKS_OT_fill, BOOKS_OT_place, BOOKS_OT_single, BOOKS_OT_shuffle, BOOKS_OT_same, BOOKS_OT_plain, BOOKS_PT_main)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Object.books = PointerProperty(type=BOOKS_settings)
    bpy.types.Scene.books = PointerProperty(type=BOOKS_settings)


def unregister():
    del bpy.types.Scene.books
    del bpy.types.Object.books
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)

# SPDX-License-Identifier: GPL-3.0-or-later
"""Books: how a row is made up, and the mesh for it. X runs along the shelf, Y goes to the back, Z is up; the origin is at the front edge."""
import math
import random
import bpy

COLOR, KIND = "Book Color", "Book Kind"

# name: heights (m), depth/height, thickness (m), share of hard covers, colours (sRGB hex), how alike the neighbours are
STYLES = {
    "MIXED": ((.17, .27), (.64, .76), (.012, .045), .45, "8c2f26 1f3a5f 2f5d43 d9a441 e9e2d0 34383f c96f3b 6f8fa3 7a3b52 f2efe8 1d1f24 b7472a 4b7a78 e0c9a6", .15),
    "OLD": ((.19, .29), (.66, .74), (.025, .06), 1.0, "5b2c1f 3f2a1d 6e3b23 2d3a2a 4a1f1f 7a5a35 283040 8a6b43 3a2320", .45),
    "PAPERBACK": ((.175, .2), (.6, .64), (.01, .035), 0.0, "f1ede2 e8792f f3c33c 2b6ea8 d23b3b 1f2126 6db1a5 f6f6f4 9a4f8c 3f8f4f", .1),
    "MODERN": ((.2, .31), (.7, .9), (.01, .04), .6, "f4f2ee e6e1d8 23262b d8cfc0 b9b4aa 8d9a92 c7a48a 3e4a52 faf9f6", .15),
    "SETS": ((.2, .26), (.66, .72), (.025, .045), 1.0, "5a1f22 1e3350 24473a 3b2b1e 6b5427 2b2b30", 1.0),
}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


class Book:
    __slots__ = ("x", "w", "h", "d", "lean", "y", "z", "flat", "turn", "hard", "color", "kind")


def _new(r, style, top, deep, size, thick, last):
    hs, ds, ts, hard, colors, same = STYLES[style]
    colors = colors.split()
    b = Book()
    if last is not None and r.random() < same * (.93 if same == 1 else 1):
        b.h, b.d, b.hard, b.color, b.kind = last.h, last.d, last.hard, last.color, last.kind
        b.w = max(.006, (last.w if same == 1 else r.uniform(*ts) * thick))
    else:
        b.h = r.uniform(*hs) * size
        b.d = b.h * r.uniform(*ds)
        b.w = (ts[0] + (ts[1] - ts[0]) * r.random() ** 1.4) * thick
        b.hard = r.random() < hard
        c = srgb(r.choice(colors))
        k = r.uniform(.82, 1.12)
        b.color, b.kind = [min(1, x * k) for x in c], r.random()
    # A book that is too tall for the shelf is a smaller book, not a cut one
    k = min(1, top / b.h, deep / b.d)
    b.h, b.d = b.h * k, b.d * k
    b.x = b.y = b.z = b.lean = b.turn = 0
    b.flat = False
    return b


def plan(s, length, top, deep):
    """Books for a shelf: no two touch, none leaves the shelf."""
    r = random.Random(s.seed)
    top, deep = max(.02, top - .006), max(.02, deep - .004)
    out, x, last, end = [], 0.0, None, length
    full = s.fullness
    while x < end - .004 and len(out) < 4000:
        if out and r.random() > full ** .35 and full < 1:
            x += r.uniform(.04, .22) * (1.2 - full)
            last = None
        # A pile of lying books
        if r.random() < s.piles * .16 and end - x > .3 * s.size:
            pile, z, wide = [], 0.0, 0.0
            for _ in range(r.randint(2, 6)):
                b = _new(r, s.style, min(.32 * s.size, end - x), deep, s.size, s.thickness, pile[-1] if pile else None)
                if z + b.w > top:
                    break
                b.flat, b.z, b.turn = True, z, r.uniform(-.05, .05) * s.mess
                if b.d + b.h * abs(math.sin(b.turn)) > deep:
                    b.turn = 0
                z += b.w + .0004
                pile.append(b)
            pile.sort(key=lambda b: -b.h)
            z = 0
            for b in pile:
                b.z = z
                z += b.w + .0004
                wide = max(wide, b.h * math.cos(b.turn) + b.d * abs(math.sin(b.turn)))
            if pile and x + wide <= end:
                for b in pile:
                    b.x = x + wide / 2
                    b.y = _back(s, r, b, deep, True)
                    out.append(b)
                x += wide + .004
                last = None
                continue
        b = _new(r, s.style, top, deep, s.size, s.thickness, last)
        if x + b.w > end:
            # The last gap gets a thinner book if one fits
            if end - x < .008:
                break
            b.w = min(b.w, end - x)
        b.y = _back(s, r, b, deep, False)
        # Leans to the left on the book before it, never beyond the end and never on nothing
        if out and not out[-1].flat and last is not None and r.random() < s.leaning * .3:
            a = r.uniform(.05, .3)
            prev = out[-1]
            if prev.lean == 0 and prev.h > b.h * math.cos(a) * .55:
                foot = b.h * math.sin(a)
                # The upper left corner touches the neighbour, or the neighbour's top edge touches the cover
                if b.h * math.cos(a) > prev.h:
                    foot = prev.h * math.tan(a)
                # Its top may stand over the neighbour, but not reach the one after
                over = b.h * math.sin(a) - foot
                wide = foot + b.w * math.cos(a)
                if over <= prev.w and x + wide <= end and b.h * math.cos(a) + b.w * math.sin(a) <= top:
                    b.lean = a
                    b.x = x + foot
                    # The next ones lean just as much, up to three together
                    out.append(b)
                    x += wide
                    for _ in range(r.randint(0, 2)):
                        c = _new(r, s.style, min(top, b.h), deep, s.size, s.thickness, None)
                        step = c.w / math.cos(a)
                        if x + step + .002 > end or c.h * math.cos(a) + c.w * math.sin(a) > top:
                            break
                        c.lean, c.x, c.y = a, out[-1].x + out[-1].w / math.cos(a) + .0004, _back(s, r, c, deep, False)
                        out.append(c)
                        x = c.x + c.w * math.cos(a)
                    x += .002
                    last = None
                    continue
        b.x = x
        out.append(b)
        x += b.w + r.uniform(.0002, .0012)
        last = b
    return out


def _back(s, r, b, deep, flat):
    """Distance from the front edge: spines in line with the edge, or untidy."""
    free = max(0, deep - (b.d + (b.h * abs(math.sin(b.turn)) if flat else 0)))
    return min(free, s.inset + r.random() ** 2 * .035 * s.mess) + (b.h * abs(math.sin(b.turn)) / 2 if flat else 0)


def _shape(b, n):
    """One standing book: vertices, faces, material index, uv per corner. x 0..w, y 0..d (0 is the spine), z 0..h."""
    w, h, d = b.w, b.h, b.d
    c = min(.0025 if b.hard else .0007, w * .16)        # thickness of the cover
    lip = min(.003, h * .02) if b.hard else 0           # the cover is larger than the pages
    bow = min(w * .22, .007) if b.hard else 0           # round spine
    V, F, M, U = [], [], [], []

    # Cover: a U round the pages, the open side at the back. Outside from the back right over the spine to the back left
    side = lambda t: bow * (1 - math.sin(math.pi * t) ** .8)
    m = max(2, n) if bow else 1
    outer = [(w, d)] + [(w * (1 - t / m), side(t / m)) for t in range(m + 1)] + [(0, d)]
    inner = [(w - c, d)] + [(w - c - (w - 2 * c) * t / m, side(t / m) + c + (bow * .2)) for t in range(m + 1)] + [(c, d)]
    k = len(outer)
    i = len(V)
    for z in (0, h):
        V.extend((x, y, z) for x, y in outer)
        V.extend((x, y, z) for x, y in inner)
    o0, i0, o1, i1 = i, i + k, i + 2 * k, i + 3 * k
    for j in range(k - 1):
        spine = 1 <= j < k - 2
        F.append((o0 + j + 1, o0 + j, o1 + j, o1 + j + 1)); M.append(1 if spine else 0)
        F.append((i0 + j, i0 + j + 1, i1 + j + 1, i1 + j)); M.append(0)
        F.append((o1 + j + 1, o1 + j, i1 + j, i1 + j + 1)); M.append(0)
        F.append((o0 + j, o0 + j + 1, i0 + j + 1, i0 + j)); M.append(0)
    F.append((o0, i0, i1, o1)); M.append(0)
    F.append((o0 + k - 1, o1 + k - 1, i1 + k - 1, i0 + k - 1)); M.append(0)
    # Pages
    a, e = c, w - c
    y0, y1 = side(0) + c + bow * .2, d - (lip or .0004)
    p = len(V)
    z0, z1 = lip or .0003, h - (lip or .0003)
    V.extend([(a, y0, z0), (e, y0, z0), (e, y1, z0), (a, y1, z0), (a, y0, z1), (e, y0, z1), (e, y1, z1), (a, y1, z1)])
    for f in ((4, 5, 6, 7), (0, 3, 2, 1), (2, 3, 7, 6), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)):
        F.append(tuple(p + q for q in f)); M.append(2)
    return V, F, M


def rebuild(ob):
    """New mesh with the settings of the object."""
    s = ob.books
    V, F, M, UV, C, K = [], [], [], [], [], []
    for row in range(max(1, len(s.shelves))):
        if len(s.shelves):
            t = s.shelves[row]
            origin, length, deep, top = t.at, t.length, t.depth, t.top
        else:
            origin, length, deep, top = (0, 0, 0), s.length, s.depth, s.top
        books = plan(_Row(s, row), length, top, deep)
        for b in books:
            v, f, m = _shape(b, s.detail)
            base = len(V)
            ca, sa = math.cos(b.lean), math.sin(b.lean)
            ct, st = math.cos(b.turn), math.sin(b.turn)
            for x, y, z in v:
                if b.flat:
                    # Lies on its side: the spine still looks to the front, its length runs along the shelf
                    px, py, pz = z - b.h / 2, y - b.d / 2, b.w - x
                    px, py = px * ct - py * st, px * st + py * ct
                    q = (b.x + px, b.y + b.d / 2 + py, b.z + pz)
                else:
                    # The lower left edge is the hinge, the top goes to the left
                    q = (b.x + x * ca - z * sa, b.y + y, x * sa + z * ca)
                V.append((origin[0] + q[0], origin[1] + q[1], origin[2] + q[2]))
            for g, mat in zip(f, m):
                F.append(tuple(base + j for j in g))
                M.append(mat)
                C.append((*b.color, 1))
                K.append(b.kind if b.hard else b.kind + 1)
                for j in g:
                    x, y, z = v[j]
                    # Spine: across and up it, 0 to 1. Pages: metres across the leaves
                    UV.append((x / b.w, z / b.h) if mat == 1 else (x, y + z) if mat == 2 else (y / b.d, z / b.h))
    old = ob.data
    me = bpy.data.meshes.new(old.name)
    me.from_pydata(V, [], F)
    for m in old.materials:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", M)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for p in UV for c in p])
    a = me.attributes.new(COLOR, "FLOAT_COLOR", "FACE")
    a.data.foreach_set("color", [c for p in C for c in p])
    a = me.attributes.new(KIND, "FLOAT", "FACE")
    a.data.foreach_set("value", K)
    me.polygons.foreach_set("use_smooth", [m == 1 for m in M])
    me["books"] = sum(1 for m in M if m == 2) // 6
    name = old.name
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = name
    me.update()


class _Row:
    """The settings, with another seed for every shelf."""
    def __init__(self, s, row):
        for k in ("style", "fullness", "size", "thickness", "leaning", "piles", "mess", "inset"):
            setattr(self, k, getattr(s, k))
        self.seed = s.seed * 1009 + row


# ---- materials

def material(kind):
    name = "Books " + kind
    ma = bpy.data.materials.get(name)
    if ma and ma.library is None and ma.get("books"):
        return ma
    ma = bpy.data.materials.new(name)
    ma["books"] = 1
    if bpy.app.version < (5, 0, 0):
        ma.use_nodes = True
    ma.diffuse_color = (.75, .7, .58, 1) if kind == "Pages" else (.25, .12, .08, 1)
    N, L = ma.node_tree.nodes, ma.node_tree.links
    P = next(n for n in N if n.type == "BSDF_PRINCIPLED")

    def node(t, x, y, **k):
        n = N.new("ShaderNode" + t)
        n.location = (x, y)
        for a, v in k.items():
            setattr(n, a, v)
        return n

    def math_(op, a, b, x=0, y=0, c=None):
        n = node("Math", x, y, operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    if kind == "Pages":
        uv = node("UVMap", -900, 0, uv_map="UVMap")
        wave = node("TexNoise", -500, 0, noise_dimensions="2D")
        scale = node("Mapping", -700, 0)
        scale.inputs["Scale"].default_value = (1600, 6, 1)
        L.new(uv.outputs[0], scale.inputs[0])
        L.new(scale.outputs[0], wave.inputs["Vector"])
        wave.inputs["Scale"].default_value = 1
        ramp = node("ValToRGB", -300, 0)
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .3, .7
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.5, .43, .31, 1), (.82, .77, .64, 1)
        L.new(wave.outputs[0], ramp.inputs[0])
        L.new(ramp.outputs[0], P.inputs["Base Color"])
        P.inputs["Roughness"].default_value = .9
        return ma
    col = node("Attribute", -1500, 300, attribute_name=COLOR)
    kin = node("Attribute", -2300, -100, attribute_name=KIND)
    soft = math_("GREATER_THAN", kin.outputs["Fac"], 1, -2100, -300)
    look = math_("FRACT", kin.outputs["Fac"], None, -2100, -100)
    rough = math_("MULTIPLY_ADD", soft, -.22, -200, -300, .62)
    L.new(rough, P.inputs["Roughness"])
    # Cloth
    noise = node("TexNoise", -700, -500)
    noise.inputs["Scale"].default_value = 900
    co = node("TexCoord", -900, -500)
    L.new(co.outputs["Object"], noise.inputs["Vector"])
    bump = node("Bump", -200, -500)
    bump.inputs["Distance"].default_value = .0002
    L.new(math_("MULTIPLY_ADD", soft, -.5, -400, -650, .55), bump.inputs["Strength"])
    L.new(noise.outputs[0], bump.inputs["Height"])
    L.new(bump.outputs[0], P.inputs["Normal"])
    if kind == "Cover":
        L.new(col.outputs["Color"], P.inputs["Base Color"])
        return ma
    # Spine: lines and a title made of blocks. Every book has its own places for them
    uv = node("UVMap", -2300, 300, uv_map="UVMap")
    sep = node("SeparateXYZ", -2100, 300)
    L.new(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    pick = lambda k: math_("FRACT", math_("MULTIPLY", look, k, -1900, -200), None, -1800, -200)

    def band(value, middle, half):
        return math_("LESS_THAN", math_("ABSOLUTE", math_("SUBTRACT", value, middle, -1600, 0), None, -1500, 0), half, -1400, 0)
    a, b, c = pick(7.31), pick(23.7), pick(61.3)
    lines = None
    for k in (.055, .075, .925, .945):
        q = band(v, k, .0045)
        lines = q if lines is None else math_("MAXIMUM", lines, q, -1200, 0)
    lines = math_("MULTIPLY", lines, math_("LESS_THAN", a, .62), -1100, 0)
    # Raised bands of old bindings are drawn as pairs of lines too
    for k in (.27, .73):
        lines = math_("MAXIMUM", lines, math_("MULTIPLY", band(v, k, .005), math_("LESS_THAN", b, .4), -1100, -100), -1000, 0)
    # The title runs up the spine: letters are blocks along v with gaps, 1 or 2 lines
    centre = math_("MULTIPLY_ADD", c, .1, -1500, 500, .5)
    long_ = math_("MULTIPLY_ADD", b, .1, -1500, 600, .1)
    field = math_("MULTIPLY", band(v, centre, long_), band(u, .5, math_("MULTIPLY_ADD", a, .08, 0, 0, .14)), -1000, 500)
    # Every letter is 3 by 5 random dots, so it looks like writing from a normal distance
    column = math_("MULTIPLY", v, 190)
    letter = math_("FLOOR", math_("DIVIDE", column, 4), None)
    across = math_("FLOOR", math_("MULTIPLY", u, 18), None)

    def dice(x, y, z):
        n, g = node("TexWhiteNoise", -1200, 700, noise_dimensions="3D"), node("CombineXYZ", -1300, 700)
        for i, q in enumerate((x, y, z)):
            L.new(q, g.inputs[i])
        L.new(g.outputs[0], n.inputs["Vector"])
        return n.outputs["Value"]
    dots = math_("GREATER_THAN", dice(math_("FLOOR", column, None), across, kin.outputs["Fac"]), .36)
    gap = math_("LESS_THAN", math_("MODULO", column, 4), 3)
    zero = node("Value", -1500, 800)
    zero.outputs[0].default_value = .5
    word = math_("GREATER_THAN", dice(letter, zero.outputs[0], kin.outputs["Fac"]), .15)
    title = math_("MULTIPLY", math_("MULTIPLY", field, gap), math_("MULTIPLY", word, dots), -800, 500)
    # The small mark of the publisher at the foot
    mark = math_("MULTIPLY", band(v, .125, .014), band(u, .5, .17), -900, -300)
    mark = math_("MULTIPLY", mark, math_("GREATER_THAN", c, .35), -800, -300)
    ink = math_("MAXIMUM", math_("MAXIMUM", lines, title), mark, -600, 300)
    # A label behind the title on some
    label = math_("MULTIPLY", band(v, centre, math_("ADD", long_, .03)), math_("GREATER_THAN", a, .78), -800, 100)
    light = node("RGBToBW", -1200, 200)
    L.new(col.outputs["Color"], light.inputs[0])
    dark = math_("GREATER_THAN", light.outputs[0], .28, -1000, 200)

    def mix(fac, x, y, px):
        n = node("Mix", px, 300, data_type="RGBA")
        for i, val in ((0, fac), (6, x), (7, y)):
            if isinstance(val, tuple):
                n.inputs[i].default_value = val
            else:
                L.new(val, n.inputs[i])
        return n.outputs[2]
    gold = mix(math_("GREATER_THAN", b, .55), (.72, .48, .16, 1), (.86, .83, .75, 1), -900)
    inkcol = mix(dark, gold, (.03, .03, .035, 1), -700)
    tag = mix(math_("GREATER_THAN", c, .5), (.03, .03, .035, 1), (.42, .06, .04, 1), -900)
    base = mix(math_("MULTIPLY", label, math_("SUBTRACT", 1, dark)), col.outputs["Color"], tag, -500)
    L.new(mix(ink, base, inkcol, -300), P.inputs["Base Color"])
    return ma

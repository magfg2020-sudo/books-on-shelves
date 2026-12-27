# SPDX-License-Identifier: GPL-3.0-or-later
"""Finds the free places on shelves: boards, dividers, back panels and things that already stand there."""
from mathutils import Matrix, Vector

Z = Vector((0, 0, 1))
OPEN = 0.5          # books may be this tall where nothing is above
DEEPEST = 0.8       # a surface deeper than this is a table or a floor


class Place:
    """One free place: at (front left corner), x, back, length, depth, top, open (nothing above), ob."""


def ours(ob):
    return ob is not None and ob.type == "MESH" and ob.original.books.on


class Caster:
    """Rays that see everything visible but our own books."""
    def __init__(self, context):
        self.scene, self.deps = context.scene, context.evaluated_depsgraph_get()

    def __call__(self, start, direction, far):
        """(distance, normal, object) or None."""
        gone = 0.0
        while gone < far:
            ok, p, n, _, ob, _ = self.scene.ray_cast(self.deps, start + direction * gone, direction, distance=far - gone)
            if not ok:
                return None
            d = (p - start).length
            if not ours(ob):
                return d, n.normalized(), ob
            gone = d + 1e-4
        return None

    def all(self, start, direction, far):
        """Every surface along the way."""
        out, gone = [], 0.0
        for _ in range(400):
            h = self(start + direction * gone, direction, far - gone)
            if h is None:
                break
            out.append((gone + h[0], h[1]))
            gone += h[0] + 2e-4
        return out


def regions(context, ob, only=None):
    """Flat upward faces of an object that hang together: lists of world space outlines. only: index of one face in it."""
    ev = ob.evaluated_get(context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        mw = ob.matrix_world
        nm = mw.to_3x3().inverted_safe().transposed()
        up = {}
        for p in me.polygons:
            n = nm @ p.normal
            if n.length > 1e-9 and n.normalized().z > .998:
                up[p.index] = [mw @ me.vertices[i].co for i in p.vertices]
        if only is not None and only not in up:
            return []
        by_edge = {}
        for i in up:
            for e in me.polygons[i].edge_keys:
                by_edge.setdefault(e, []).append(i)
        out, seen = [], set()
        for first in ([only] if only is not None else up):
            if first in seen:
                continue
            todo, part = [first], []
            seen.add(first)
            while todo:
                i = todo.pop()
                part.append(up[i])
                for e in me.polygons[i].edge_keys:
                    for j in by_edge[e]:
                        if j not in seen:
                            seen.add(j)
                            todo.append(j)
            out.append(part)
        return out
    finally:
        ev.to_mesh_clear()


def _axis(part):
    """Direction that most of the edges follow."""
    best, d = 0, Vector((1, 0, 0))
    for poly in part:
        for a, b in zip(poly, poly[1:] + poly[:1]):
            e = b - a
            e.z = 0
            if e.length > best:
                best, d = e.length, e.normalized()
    return d


def places(cast, part, viewer, ob):
    """Free places on one surface."""
    z = sum(p.z for poly in part for p in poly) / sum(len(poly) for poly in part)
    a = _axis(part)
    b = Z.cross(a)

    def span(d):
        v = [p.dot(d) for poly in part for p in poly]
        return min(v), max(v)
    (a0, a1), (b0, b1) = span(a), span(b)
    if min(a1 - a0, b1 - b0) < .06:
        return []
    at = lambda u, v, h: a * u + b * v + Z * (z + h)

    # Which side is open? The books look out there
    size = {0: a1 - a0, 1: b1 - b0}
    votes = {}
    for fu, fv in ((.5, .5), (.27, .5), (.73, .5), (.5, .27), (.5, .73)):
        c = at(a0 + (a1 - a0) * fu, b0 + (b1 - b0) * fv, .06)
        for k, (d, far) in {(0, 1): (a, a1 - c.dot(a)), (0, -1): (-a, c.dot(a) - a0), (1, 1): (b, b1 - c.dot(b)), (1, -1): (-b, c.dot(b) - b0)}.items():
            votes[k] = votes.get(k, 0) + (cast(c, d, far + .03) is not None)
    shut = {k: v >= 3 for k, v in votes.items()}
    middle = at((a0 + a1) / 2, (b0 + b1) / 2, 0)
    look = viewer - middle
    best = None
    for k in shut:
        axis, sign = k
        if size[axis] > DEEPEST:
            continue
        d = (a, b)[axis] * sign
        back = shut[(axis, -sign)]
        score = (not shut[k], back, size[axis] <= size[1 - axis] * 1.02, d.dot(look) > 0)
        if best is None or score > best[0]:
            best = score, k, d
    if best is None:
        return []
    front = best[2]
    y = -front
    x = y.cross(Z)
    (x0, x1), (y0, y1) = span(x), span(y)
    pt = lambda u, v, h: x * u + y * v + Z * (z + h)

    # Dividers and things on the shelf, along lines at several depths and heights
    deep = y1 - y0
    lines = [(y0 + deep * f, h) for f in (.12, .3, .5, .7, .88) for h in (.012, .05, .12)]
    cuts = {x0, x1}
    hits = {}
    for v, h in lines:
        hits[v, h] = cast.all(pt(x0 - .004, v, h), x, x1 - x0 + .008)
        cuts.update(min(x1, max(x0, x0 - .004 + d)) for d, _ in hits[v, h])
    cuts = sorted(cuts)

    def solid(u, v, h):
        """Between a surface that is entered and one that is left."""
        before = [n for d, n in hits[v, h] if x0 - .004 + d < u]
        after = [n for d, n in hits[v, h] if x0 - .004 + d >= u]
        return (before and before[-1].dot(x) < -.01 and (not after or after[0].dot(x) > .01)) or (not before and after and after[0].dot(x) > .01)
    free = []
    for u0, u1 in zip(cuts, cuts[1:]):
        if u1 - u0 < .001:
            continue
        u = (u0 + u1) / 2
        ok = not any(solid(u, v, h) for v, h in lines)
        ground = cast(pt(u, (y0 + y1) / 2, .004), -Z, .02) if ok else None
        if ok and ground:
            if free and u0 - free[-1][1] < .0011:
                free[-1][1] = u1
            else:
                free.append([u0, u1])
    out = []
    for u0, u1 in free:
        if u1 - u0 < .04:
            continue
        us = [u0 + (u1 - u0) * f for f in (.03, .2, .4, .6, .8, .97)]
        tops, backs = [], []
        for u in us:
            for f in (.15, .5, .85):
                h = cast(pt(u, y0 + deep * f, .004), Z, 3)
                if h:
                    # Inside of something solid
                    tops.append(0 if h[1].z > .01 else h[0] + .004)
        top = min(tops, default=9)
        if top < .08:
            continue
        for u in us:
            for h in (.02, min(top, .3) * .5):
                g = cast(pt(u, y0 + deep * .4, h), y, deep)
                if g:
                    backs.append(deep * .4 + g[0])
        r = Place()
        r.open = top > 1.2
        r.top = min(top, OPEN)
        r.length, r.depth = u1 - u0 - .002, min(backs + [deep])
        if r.depth < .06:
            continue
        r.at, r.x, r.back, r.ob = pt(u0 + .001, y0, 0), x, y, ob
        out.append(r)
    return out


def matrix(place):
    m = Matrix((place.x, place.back, Z)).transposed().to_4x4()
    m.translation = place.at
    return m

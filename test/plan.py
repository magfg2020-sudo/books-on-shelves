"""Rows without Blender's window: nothing overlaps, nothing leaves the shelf. blender -b -P plan.py"""
import sys, os, math, random, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from books_on_shelves import build as B
def rect(b):
    if b.flat:
        w = (b.h * math.cos(b.turn) + b.d * abs(math.sin(b.turn))) / 2
        return [(b.x - w, b.z), (b.x + w, b.z), (b.x + w, b.z + b.w), (b.x - w, b.z + b.w)]
    c, s = math.cos(b.lean), math.sin(b.lean); return [(b.x + x * c - z * s, x * s + z * c) for x, z in ((0, 0), (b.w, 0), (b.w, b.h), (0, b.h))]
def deepness(P, Q):
    best = 9
    for R in (P, Q):
        for i in range(4):
            a, b = R[i], R[(i + 1) % 4]; n = (b[1] - a[1], a[0] - b[0]); l = math.hypot(*n); p = [(n[0] * x + n[1] * y) / l for x, y in P]; q = [(n[0] * x + n[1] * y) / l for x, y in Q]; best = min(best, min(max(p), max(q)) - max(min(p), min(q)))
    return best
r = random.Random(5); bad = 0; books = 0; leans = piles = 0; fills = []
for t in range(3000):
    S = types.SimpleNamespace(style=r.choice(list(B.STYLES)), fullness=r.choice([1, 1, .9, .5, .2]), size=r.choice([1, 1, .5, 2]), thickness=r.choice([1, 1, .5, 2]), leaning=r.random(), piles=r.random(), mess=r.random(), inset=r.choice([0, .01, .05]), seed=t)
    L, T, D = r.uniform(.05, 2.5), r.uniform(.08, .5), r.uniform(.07, .4); X = B.plan(S, L, T, D); books += len(X); leans += sum(b.lean > 0 for b in X); piles += sum(b.flat for b in X); R = [rect(b) for b in X]
    why = set()
    for i, P in enumerate(R):
        x = [p[0] for p in P]; z = [p[1] for p in P]; b = X[i]
        if min(x) < -1e-6 or max(x) > L + 1e-6: why.add('leaves the end')
        if min(z) < -1e-6 or max(z) > T: why.add('too tall')
        y0, y1 = (b.y + b.d / 2 - (b.d * math.cos(b.turn) + b.h * abs(math.sin(b.turn))) / 2, b.y + b.d / 2 + (b.d * math.cos(b.turn) + b.h * abs(math.sin(b.turn))) / 2) if b.flat else (b.y, b.y + b.d)
        if y0 < -1e-6 or y1 > D + 1e-6: why.add('too deep')
        for Q in R[i + 1:i + 9]:
            if deepness(P, Q) > 1e-4: why.add('overlap')
    if S.fullness == 1 and S.piles < .1: fills.append(sum(b.w if not b.flat else 0 for b in X) / L)
    if why: bad += 1; bad < 6 and print(t, why, vars(S), round(L, 2), round(T, 2), round(D, 2))
print('rows 3000, books', books, 'leaning', leans, 'in piles', piles, 'faults', bad); sys.exit(bad > 0)

"""Works out everything else from house.py: walls, openings, roof, pipes, wires, and the checks. Feet; floor level is z = 0."""
import math, runpy
from types import SimpleNamespace as NS
from shapely.geometry import box, Point, Polygon, LineString
from shapely.ops import unary_union, nearest_points

EXT, INT, GROUND = .67, .42, -.8                    # outside wall, inside wall, ground below the floor
FALL = 1 / 48                                       # drains drop 1/4 in per foot
LIVED = {"living", "dining", "kitchen", "bedroom", "study"}
KINDS = LIVED | {"bath", "hall", "closet", "laundry", "store", "garage", "porch"}
DOOR_H = dict(front=7.5, door=7, open=7.5, slide=7.5, garage=7.5)
SIDES = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}
# kind: supply (c cold, h hot), outlet height, drain size in inches
WET = dict(sink=("ch", 2, 2), dishwasher=("h", 1.5, 2), washer=("ch", 3.5, 2), wc=("c", .8, 4), basin=("ch", 2, 2), shower=("ch", 4, 2), bath=("ch", 2, 2))
OUTDOOR = {"car", "lounger", "table", "chair", "sofa"}
THINGS = set(WET) | OUTDOOR | set("bed desk wardrobe shelves tv counter island hob fridge dryer".split())
STAND = {"fridge", "wardrobe", "hob", "sink", "dishwasher", "washer", "dryer", "wc", "basin", "shower"}
STACKS = {"sink", "dishwasher", "hob"}              # these sit inside a counter
LOOKS = {"white", "stone", "brick", "timber", "concrete"}
PERSON = .8                                         # half the width of someone walking through
NEED = "NAME PLACE ABOUT UNITS NORTH LOT CEILING BRIEF RULES ROOMS OPEN DOORS WINDOWS THINGS LOOK SITE SERVICES TO_CONFIRM".split()


class PlanError(Exception): "house.py says something the kit cannot draw. The message says what."


def load(path):
    d = runpy.run_path(str(path)); miss = [n for n in NEED if n not in d]
    if miss: raise PlanError(f"house.py is missing: {', '.join(miss)}")
    return NS(**{n: d[n] for n in NEED}, LATITUDE=d.get("LATITUDE", 30), COSTS=d.get("COSTS") or {})

def need(ok, msg):
    if not ok: raise PlanError(msg)

def parts(g): return [] if g.is_empty else list(g.geoms) if hasattr(g, "geoms") else [g]
def square(g, r): return g.buffer(r, join_style="mitre")

def runs(geom):
    """Straight pieces of some linework as (axis, fixed, from, to), touching pieces joined."""
    by = {}
    for g in parts(geom):
        for p, q in zip(g.coords, list(g.coords)[1:]):
            d = "x" if abs(p[1] - q[1]) < 1e-4 else "y"; i = 0 if d == "x" else 1
            by.setdefault((d, round(p[1 - i], 2)), []).append(sorted((round(p[i], 2), round(q[i], 2))))
    out = []
    for (d, c), l in sorted(by.items()):
        l.sort(); cur = list(l[0])
        for a, b in l[1:]:
            if a <= cur[1] + .01: cur[1] = max(cur[1], b)
            else: out.append((d, c, *cur)); cur = [a, b]
        out.append((d, c, *cur))
    return [r for r in out if r[3] - r[2] > .05]

def strip(d, c, a, b, t): return box(a, c - t / 2, b, c + t / 2) if d == "x" else box(c - t / 2, a, c + t / 2, b)
def at(d, c, u, n=0): return (u, c + n) if d == "x" else (c + n, u)


def solve(s):
    h = NS(s=s); W, D = s.LOT; h.lot = box(0, 0, W, D); C = h.ceil = s.CEILING
    need(s.UNITS in ("ft", "m"), 'UNITS must be "ft" or "m"')
    need(s.LOOK["roof"] in ("hip", "gable", "flat"), "LOOK roof must be hip, gable or flat")
    for k in ("walls", "accent"): need(s.LOOK[k] in LOOKS or s.LOOK[k].startswith("#"), f"LOOK {k}: use one of {sorted(LOOKS)} or a #rrggbb colour")
    # ---- rooms
    h.kind, h.poly = {}, {}
    for n, k, *rects in s.ROOMS:
        need(k in KINDS, f"{n}: '{k}' is not a room kind. Use one of {sorted(KINDS)}"); need(n not in h.kind and n != "outside", f"Two rooms are called {n}")
        for r in rects: need(len(r) == 4 and r[0] < r[2] and r[1] < r[3], f"{n}: a rectangle is (x0, y0, x1, y1) with x0 < x1 and y0 < y1")
        p = unary_union([box(*r) for r in rects]); need(p.geom_type == "Polygon", f"{n}: its rectangles do not touch"); h.kind[n], h.poly[n] = k, p
    inside = {n: p for n, p in h.poly.items() if h.kind[n] != "porch"}; need(inside, "There are no indoor rooms")
    names = list(inside)
    for i, a in enumerate(names):
        for b in names[i + 1:]: need(inside[a].intersection(inside[b]).area < .01, f"{a} and {b} overlap")
    h.shell = unary_union(list(inside.values())); need(h.shell.geom_type == "Polygon", "The indoor rooms do not all touch: the house is in two pieces")
    h.foot = square(h.shell, EXT / 2); h.porch = unary_union([p for n, p in h.poly.items() if h.kind[n] == "porch"] or [Polygon()])
    need(h.porch.intersection(h.shell).area < .01, "A porch overlaps an indoor room")
    # ---- walls come from the room edges
    outer = h.shell.boundary; inner = unary_union([p.boundary for p in inside.values()]).difference(outer.buffer(1e-3))
    for a, b in s.OPEN:
        need(a in inside and b in inside, f"OPEN: {a} / {b} is not a pair of indoor rooms"); e = inside[a].boundary.intersection(inside[b].boundary)
        need(e.length > 1, f"OPEN: {a} and {b} do not share a wall"); inner = inner.difference(e.buffer(2e-3))
    h.walls = [(*r, True) for r in runs(outer)] + [(*r, False) for r in runs(inner)]
    rect = lambda w: strip(w[0], w[1], w[2] - (EXT if w[4] else INT) / 2, w[3] + (EXT if w[4] else INT) / 2, EXT if w[4] else INT)
    h.solid = unary_union([rect(w) for w in h.walls]); h.net = {n: max(parts(p.difference(h.solid)), key=lambda g: g.area) for n, p in inside.items()}
    room_at = lambda x, y: next((n for n, p in h.poly.items() if p.contains(Point(x, y))), "outside"); h.room_at = room_at
    # ---- openings snap to the nearest wall
    def snap(what, p, w):
        best = None
        for i, (d, c, a, b, ext) in enumerate(h.walls):
            u, v = (p[0], p[1]) if d == "x" else (p[1], p[0])
            if abs(v - c) <= .6 and a <= u <= b and (best is None or abs(v - c) < best[0]): best = (abs(v - c), i, u)
        need(best, f"{what}: there is no wall at {p}. Put its middle on a room edge that has a wall"); return best[1], best[2]
    h.ops = []
    for i, (a, b, p, w, t) in enumerate(s.DOORS):
        need(t in DOOR_H, f"Door {a} / {b}: type '{t}' is not one of {sorted(DOOR_H)}"); m = f"D{i + 1}"; need(a in h.poly, f"{m}: no room called {a}"); need(b == "outside" or b in h.poly, f"{m}: no room called {b}")
        j, u = snap(f"{m} {a} / {b}", p, w); h.ops.append(NS(m=m, wall=j, u=u, a=u - w / 2, b=u + w / 2, w=w, sill=GROUND + .3 if t == "garage" else 0, top=min(DOOR_H[t], C - .5), type=t, rooms=(a, b), hinge=None))
    for i, (a, p, w, sill, ht) in enumerate(s.WINDOWS):
        m = f"W{i + 1}"; need(a in inside, f"{m}: no indoor room called {a}"); j, u = snap(f"{m} {a}", p, w)
        h.ops.append(NS(m=m, wall=j, u=u, a=u - w / 2, b=u + w / 2, w=w, sill=sill, top=sill + ht, type="window", rooms=(a, "outside"), hinge=None))
    def hole(o, extra=0, grow=0): d, c, _, _, ext = h.walls[o.wall]; return strip(d, c, o.a - grow, o.b + grow, (EXT if ext else INT) + 2 * extra)
    h.hole = hole; h.cut = h.solid.difference(unary_union([hole(o, .01) for o in h.ops] or [Polygon()]))
    def sides(o):                                   # a door named "outside" may open onto a porch
        real = [room_at(*at(*h.walls[o.wall][:2], o.u, n)) for n in (-.6, .6)]
        return {"outside" if h.kind.get(n) == "porch" and "outside" in o.rooms else n for n in real}
    h.sides = sides
    # ---- things
    h.things = []
    for k, r, back in s.THINGS:
        need(k in THINGS, f"'{k}' is not a thing the kit can draw. Use one of {sorted(THINGS)}"); need(back in SIDES, f"{k} at {r}: the last word is front, back, left or right")
        need(r[0] < r[2] and r[1] < r[3], f"{k} at {r}: use (x0, y0, x1, y1)"); g = box(*r); h.things.append(NS(k=k, r=r, back=back, g=g, room=room_at(g.centroid.x, g.centroid.y)))
    # a door picks the first way to swing that hits nothing
    def swing(o, end, side):
        d, c, *_ = h.walls[o.wall]; H, F = (o.a, o.b) if end == 0 else (o.b, o.a)
        return Polygon([at(d, c, H)] + [at(d, c, H + (F - H) * math.cos(i * math.pi / 16), side * o.w * math.sin(i * math.pi / 16)) for i in range(9)])
    for o in h.ops:
        if o.type not in ("front", "door"): continue
        d, c, *_ = h.walls[o.wall]; into = 1 if room_at(*at(d, c, o.u, .6)) == o.rooms[0] else -1
        opts = [(e, sd) for sd in ((into,) if o.type == "front" or o.rooms[1] == "outside" else (into, -into)) for e in (0, 1)]
        hits = lambda q: sum(swing(o, *q).intersection(t.g).area for t in h.things) + sum(swing(o, *q).intersection(swing(p, *p.hinge)).area for p in h.ops if p.hinge) + 3 * swing(o, *q).difference(square(hole(o, .1), .1)).intersection(h.cut).area
        o.hinge = min(opts, key=lambda q: (hits(q) > .15, opts.index(q))); o.swing = swing(o, *o.hinge)
    # ---- roof: the tallest of the hip roofs over every biggest rectangle that fits is the true mitred roof
    L = s.LOOK; e = L["eave"]; h.outline = square(unary_union([h.foot, square(h.porch, EXT / 2)]), e); h.outline = max(parts(h.outline), key=lambda g: g.area).simplify(.01)
    xs, ys = (sorted({round(p[i], 2) for g in [h.outline.exterior, *h.outline.interiors] for p in g.coords}) for i in (0, 1)); big = h.outline.buffer(.02); R = []
    for i, x0 in enumerate(xs):
        for x1 in xs[i + 1:]:
            for j, y0 in enumerate(ys):
                ok = None
                for y1 in ys[j + 1:]:
                    if big.contains(box(x0, y0, x1, y1)): ok = (x0, y0, x1, y1)
                    else: break
                if ok: R.append(ok)
    h.rects = [r for r in R if not any(q != r and q[0] <= r[0] and q[1] <= r[1] and q[2] >= r[2] and q[3] >= r[3] for q in R)]
    h.eave_z = C + .6; k = L["slope"]
    def roof_z(x, y):
        if L["roof"] == "flat": return h.eave_z + .8
        best = 0
        for x0, y0, x1, y1 in h.rects:
            if x0 <= x <= x1 and y0 <= y <= y1:
                gx, gy = min(x - x0, x1 - x), min(y - y0, y1 - y); best = max(best, min(gx, gy) if L["roof"] == "hip" else gy if x1 - x0 >= y1 - y0 else gx)
        return h.eave_z + k * best
    h.roof_z = roof_z; h.top = h.eave_z + (.8 + 1 if L["roof"] == "flat" else k * max(min(r[2] - r[0], r[3] - r[1]) / 2 for r in h.rects))
    ring = list(h.outline.exterior.coords)[:-1]; ring = ring if h.outline.exterior.is_ccw else ring[::-1]; h.pipes_down = []
    for i, p in enumerate(ring):
        a, b = ring[i - 1], ring[(i + 1) % len(ring)]
        if (p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0]) > 0 and all(math.dist(p, q) > 12 for q in h.pipes_down): h.pipes_down.append(p)
    # ---- porch posts: outer corners, then no more than 12 ft apart
    h.posts = []
    for d, c, a, b in runs(h.porch.boundary.difference(h.shell.buffer(.3))) if not h.porch.is_empty else []:
        n = max(1, math.ceil((b - a) / 12))
        for i in range(n + 1):
            q = Point(at(d, c, a + (b - a) * i / n)); q = nearest_points(square(h.porch, -.4), q)[0]
            if q.distance(h.foot) > 1.5 and all(math.dist((q.x, q.y), p) > 1.5 for p in h.posts): h.posts.append((round(q.x, 2), round(q.y, 2)))
    g = unary_union([h.poly[n] for n in h.net if h.kind[n] == "garage"] or [Polygon()]); h.garage = g.area; h.living = h.foot.area - g.area
    h.cover = unary_union([h.foot, h.porch]).area / (W * D); services(h); h.faces = faces(h); gutters(h); walking(h); return h


def faces(h):
    """The roof as flat pieces: (outline, dx, dy), where dx, dy points uphill. Each piece is where one slope is the highest of them all."""
    if h.s.LOOK["roof"] == "flat": return [(Polygon(h.outline.exterior, h.outline.interiors), 0, 0)]
    def dists(r):                                   # height above the eave over one rectangle is the smallest of these: a * x + b * y + c
        x0, y0, x1, y1 = r; long = x1 - x0 >= y1 - y0; e = [(1, 0, -x0), (-1, 0, x1), (0, 1, -y0), (0, -1, y1)]
        return e if h.s.LOOK["roof"] == "hip" else e[2:] if long else e[:2]
    def above(g, a, b, c):                          # the part of g where a * x + b * y + c > 0
        n = math.hypot(a, b)
        if n < 1e-9: return g if c > 1e-6 else Polygon()
        px, py = -a * c / n ** 2, -b * c / n ** 2; ux, uy, tx, ty = a / n, b / n, -b / n, a / n; far = 2000
        return g.intersection(Polygon([(px + tx * far, py + ty * far), (px - tx * far, py - ty * far), (px - tx * far + ux * far, py - ty * far + uy * far), (px + tx * far + ux * far, py + ty * far + uy * far)]))
    out = {}
    for r in h.rects:
        for p in dists(r):
            g = box(*r)
            for q in dists(r):
                if q != p: g = above(g, *(q[i] - p[i] for i in range(3)))
            for o in h.rects:
                if o == r or g.is_empty: continue
                hide = box(*o)
                for q in dists(o): hide = above(hide, *(q[i] - p[i] for i in range(3)))
                g = g.difference(hide)
            if g.area > .01: out[p] = out.get(p, Polygon()).union(g)
    return [(g, p[0], p[1]) for p, u in out.items() for g in parts(u.buffer(.001, join_style="mitre")) if g.geom_type == "Polygon" and g.area > .05]


def gutters(h):
    """Gutters run along every edge that water runs to. Also the real area of the roof, measured along the slope."""
    h.gutter = []; k = 0 if h.s.LOOK["roof"] == "flat" else h.s.LOOK["slope"]; h.roof_true = h.outline.area * math.hypot(1, k)
    for d, c, a, b in runs(h.outline.boundary):
        low = unary_union([g.intersection(strip(d, c, a, b, .2)) for g, dx, dy in h.faces if not k or (dy if d == "x" else dx) and (dy if d == "x" else dx) * (g.representative_point().y - c if d == "x" else g.representative_point().x - c) > 0])
        for g in parts(low): i = 0 if d == "x" else 1; u0, u1 = g.bounds[i], g.bounds[i + 2]; u1 - u0 > .5 and h.gutter.append((d, c, u0, u1))


def walking(h):
    """What stops a person walking, as (x0, y0, x1, y1), and the ground they can reach from the front door."""
    s = h.s; h.blocks = []; stop = lambda *r: h.blocks.append([round(float(v), 2) for v in r]); lot = h.lot.buffer(-.5 if s.SITE.get("fence") else 0)
    for i, (d, c, a, b, ext) in enumerate(h.walls):
        t = (EXT if ext else INT) / 2; put = lambda u0, u1: u1 - u0 > .01 and (stop(u0, c - t, u1, c + t) if d == "x" else stop(c - t, u0, c + t, u1)); cur = a - t
        for o in sorted((o for o in h.ops if o.wall == i), key=lambda o: o.a):
            put(cur, o.a); cur = o.b if o.type != "window" else o.a
            if o.type == "slide": put(o.a, o.u)     # half of the glass slides behind the other half
        put(cur, b + t)
    for o in h.ops:
        if o.type == "door": d, c, *_ = h.walls[o.wall]; e, sd = o.hinge; u = (o.a, o.b)[e]; x0, y0 = at(d, c, u); x1, y1 = at(d, c, u, sd * o.w); stop(min(x0, x1) - .07, min(y0, y1) - .07, max(x0, x1) + .07, max(y0, y1) + .07)
    for t in h.things: stop(*t.r); [stop(*q) for q in seats(t)]
    for x, y in h.posts: stop(x - .5, y - .5, x + .5, y + .5)
    for r in [s.SITE.get("pool"), *s.SITE.get("beds", [])]:
        if r: stop(*r)
    for _, x, y in s.SITE.get("trees", []): stop(x - .5, y - .5, x + .5, y + .5)
    front = next((o for o in h.ops if o.type == "front"), None); free = lot.difference(unary_union([box(x0 - PERSON, y0 - PERSON, x1 + PERSON, y1 + PERSON) for x0, y0, x1, y1 in h.blocks])); h.reach = Polygon(); h.start = None
    if front:
        d, c, *_ = h.walls[front.wall]; sd = -1 if h.room_at(*at(d, c, front.u, .6)) in h.net else 1; h.door = at(d, c, front.u)
        h.reach = min(parts(free), key=lambda g: g.distance(Point(at(d, c, front.u, sd * 2))), default=Polygon()); q = nearest_points(h.reach.difference(h.foot), Point(at(d, c, front.u, sd * 11)))[0] if not h.reach.is_empty else None; h.start = q and (round(q.x, 2), round(q.y, 2))


def seats(t):
    """Chairs that come with a table or desk, outside its rectangle. kit/view.js draws them in the same places."""
    x0, y0, x1, y1 = t.r; side = t.back in ("left", "right"); w, d = (y1 - y0, x1 - x0) if side else (x1 - x0, y1 - y0)
    if t.k == "table" and w * d >= 13: return [(x0 - 1, y0 + .5, x0, y1 - .5), (x1, y0 + .5, x1 + 1, y1 - .5)] if side else [(x0 + .5, y0 - 1, x1 - .5, y0), (x0 + .5, y1, x1 - .5, y1 + 1)]
    if t.k == "desk": dx, dy = SIDES[t.back]; cx, cy = t.g.centroid.x, t.g.centroid.y; m = d / 2 + 1.2; cx, cy = cx - dx * m, cy - dy * m; return [(cx - .8, cy - .8, cx + .8, cy + .8)]
    return []


def tidy(pts):
    out = [tuple(round(float(v), 2) for v in pts[0])]
    for p in pts[1:]:
        p = tuple(round(float(v), 2) for v in p)
        if math.dist(p, out[-1]) > .03: out.append(p)
    return out

def around(bounds, p, q):
    """Shortest way along a rectangle from the point nearest p to the point nearest q."""
    x0, y0, x1, y1 = bounds; r = LineString([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]); L = r.length
    a, b = r.project(Point(p)), r.project(Point(q)); fwd = (b - a) % L; way = 1 if fwd <= L - fwd else -1; dist = min(fwd, L - fwd)
    stops = [0, x1 - x0, x1 - x0 + y1 - y0, 2 * (x1 - x0) + y1 - y0]; mids = sorted(((c - a) * way) % L for c in stops)
    f = lambda t: (lambda g: (g.x, g.y))(r.interpolate((a + way * t) % L))
    return [f(0)] + [f(t) for t in mids if .01 < t < dist - .01] + [f(dist)]


def services(h):
    s, C, V = h.s, h.ceil, h.s.SERVICES; W, D = s.LOT; b = h.foot.bounds; gap = min(b[0], b[1], W - b[2], D - b[3])
    belt = lambda want: (lambda g: (b[0] - g, b[1] - g, b[2] + g, b[3] + g))(max(.4, min(want, gap - .5)))
    h.pipes = []; add = lambda k, size, pts, label: h.pipes.append(dict(k=k, size=size, pts=tidy(pts), label=label))
    # ---- water: one pipe from the heater position to every tap
    hx, hy = V["heater"]; mx, my = V["water"]; h.taps = []; n = 0
    add("cold", 1, [(mx, my, -2.4), (mx, hy, -2.4), (hx, hy, -2.4), (hx, hy, C + .3)], "Water main to the house")
    for t in [t for t in h.things if t.k in WET]:
        how, z, dr = WET[t.k]; x0, y0, x1, y1 = t.r; dx, dy = SIDES[t.back]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        t.tap = (cx + dx * ((x1 - x0) / 2 - .15), cy + dy * ((y1 - y0) / 2 - .15)); t.drain = (cx, cy) if t.k in ("shower", "bath") else t.tap; t.dsize = dr; h.taps.append(t); n += 1
        for q in how:
            o = .2 if q == "h" else 0; zz = C + .3 + (n % 12) * .05 + (.3 if q == "h" else 0); x, y = t.tap
            add("cold" if q == "c" else "hot", .5, [(hx + o, hy, zz), (x + o, hy, zz), (x + o, y, zz), (x + o, y, z)], f"{t.room}: {t.k}")
    # ---- drains: straight out under the floor, then round the house to the sewer or tank
    end = V["waste"]; ring = belt(3.5); r = LineString([(ring[0], ring[1]), (ring[2], ring[1]), (ring[2], ring[3]), (ring[0], ring[3]), (ring[0], ring[1])]); last = r.interpolate(r.project(Point(end))); tail = [(last.x, last.y), (end[0], last.y), end]
    ways = []
    for t in h.taps:
        q = r.interpolate(r.project(Point(t.drain))); w = [t.drain] + around(ring, (q.x, q.y), end) + tail; ways.append((t, tidy(w)))
    far = max([LineString(w).length for _, w in ways] or [0]); h.waste_z = -1.6 - far * FALL
    for t, w in ways:
        left = [LineString(w[i:]).length if i < len(w) - 1 else 0 for i in range(len(w))]; pts = [(*p, h.waste_z + l * FALL) for p, l in zip(w, left)]; t.start_z = pts[0][2]
        add("waste", t.dsize, [(*t.drain, .1)] + pts[:2], f"{t.room}: {t.k} drain"); add("waste", 4, pts[1:], f"Main drain, {pipe(4, s.UNITS)}")
        if t.k == "wc": add("vent", 3, [(*t.tap, t.start_z), (*t.tap, h.roof_z(*t.tap) + 1.2)], "Vent through the roof")
    # ---- lights, sockets and the rest
    ES = V["system"]; need(ES in ("120/240", "230"), 'SERVICES system must be "120/240" or "230"'); lo, hi = (120, 240) if ES == "120/240" else (230, 230)
    A = dict(light=15, socket=20, hob=40, heater=30, ac=20, car=40, dryer=30) if lo == 120 else dict(light=10, socket=20, hob=32, heater=16, ac=16, car=32, dryer=16)
    dev = {n: [] for n in h.net}; put = lambda n, k, x, y, z: dev[n].append((k, round(x, 2), round(y, 2), z)); h.runs = {}
    wall_t = lambda d, c, u: next(((EXT if w[4] else INT) for w in h.walls if w[0] == d and abs(w[1] - c) < .02 and w[2] - .01 <= u <= w[3] + .01), None)
    for n, net in h.net.items():
        k = h.kind[n]; p = h.poly[n]
        for q in next(r[2:] for r in s.ROOMS if r[0] == n):
            nx, ny = max(1, math.ceil((q[2] - q[0]) / 15)), max(1, math.ceil((q[3] - q[1]) / 15))
            for i in range(nx):
                for j in range(ny): put(n, "light", q[0] + (i + .5) * (q[2] - q[0]) / nx, q[1] + (j + .5) * (q[3] - q[1]) / ny, C)
        # free stretches of wall inside the room
        free = []; sz = 3.7 if k in ("kitchen", "laundry") else 1.3
        for d, c, a, e in runs(p.boundary):
            side = 1 if p.contains(Point(at(d, c, (a + e) / 2, .1))) else -1; holes = sorted((o.a - .4, o.b + .4, o.type == "window" and not o.sill - .5 < sz < o.top + .3) for o in h.ops if h.walls[o.wall][0] == d and abs(h.walls[o.wall][1] - c) < .02 and o.b > a and o.a < e)
            cur = a + .5
            for x, y, high in [*[q for q in holes if not q[2]], (e - .5, e, 0)]:
                if x - cur > 1 and (t := wall_t(d, c, (cur + x) / 2)): free.append((d, c, cur, x, side, t))
                cur = max(cur, y)
        h.runs[n] = free; face = lambda q, u: at(q[0], q[1], u, q[4] * (q[5] / 2 + .06))
        if k in LIVED or k in ("hall", "laundry", "store", "garage"):
            use = sorted(free, key=lambda q: q[2] - q[3])[:1 if k in ("hall", "store") else 2 if k == "garage" else 99]
            for q in use:
                m = max(1, math.ceil((q[3] - q[2]) / 10)) if k in LIVED else 1
                if q[3] - q[2] < 2.5 and k in LIVED and len(free) > 4: continue
                for i in range(m): put(n, "gfci" if k in ("laundry", "garage", "kitchen") else "socket", *face(q, q[2] + (i + .5) * (q[3] - q[2]) / m), sz)
        if k == "bath":
            for t in h.things:
                if t.room == n and t.k == "basin": x, y = t.tap; lx = 0 if SIDES[t.back][0] else (t.r[2] - t.r[0]) / 2 - .3; ly = 0 if lx else (t.r[3] - t.r[1]) / 2 - .3; put(n, "gfci", x + lx, y + ly, 3.7)
        for o in [o for o in h.ops if o.type != "window" and n in o.rooms and o.type != "garage"][:1]:      # switch beside the first door, on the latch side
            d, c, a, e, ext = h.walls[o.wall]; sd = 1 if p.contains(Point(at(d, c, o.u, .6))) else -1; t = (EXT if ext else INT) / 2 + .06; ends = [o.b + .5, o.a - .5]
            if o.hinge and o.hinge[0] == 1: ends.reverse()
            for u in ends:
                q = at(d, c, u, sd * t)
                if a <= u <= e and h.net[n].buffer(.02).contains(Point(q)) and not any(g.type != "window" and h.hole(g, .5).contains(Point(q)) for g in h.ops): put(n, "switch", *q, 4); break
        if k in ("bedroom", "hall", "living"): c_ = net.representative_point(); put(n, "smoke", c_.x + 1, c_.y + 1, C)
    if V.get("aircon"):
        got = set(); stand = square(h.foot, 1.7).exterior.difference(unary_union([h.porch.buffer(1)] + [h.hole(o, 3) for o in h.ops if o.type != "window"]))
        for n in h.net:
            if h.kind[n] not in LIVED: continue
            q = [w for w in h.runs[n] if w[5] == EXT and h.room_at(*at(w[0], w[1], (w[2] + w[3]) / 2, -w[4])) not in h.net]
            if not q: continue
            q = max(q, key=lambda w: w[3] - w[2]); u = (q[2] + q[3]) / 2; put(n, "ac", *at(q[0], q[1], u, q[4] * .8), 7.6); g = nearest_points(stand, Point(at(q[0], q[1], u)))[0]; put(n, "ac_out", g.x, g.y, GROUND + 1.3); got.add(n)
        h.no_ac = [n for n in h.net if h.kind[n] in LIVED and n not in got and not any(n in a and set(a) & got for a in s.OPEN)]
    # lights under the roof edge: few and wide apart, because a row of bulbs looks like a runway
    e = s.LOOK["eave"]; r = square(h.foot, max(.35, e * .5)).exterior; m = max(4, round(r.length / 14)); out = [(p.x, p.y) for p in (r.interpolate(i * r.length / m) for i in range(m))]
    out = [("eave", round(x, 2), round(y, 2), C) for x, y in out if not h.porch.buffer(.6).contains(Point(x, y))] + [("light", round(g.centroid.x, 2), round(g.centroid.y, 2), C) for g in parts(h.porch)]
    # ---- share them between breakers
    h.circuits = []; new = lambda name, a, v, k, d: d and h.circuits.append(NS(n=len(h.circuits) + 1, name=name, amps=a, volts=v, k=k, dev=d))
    def groups(kinds, rooms, most):
        cur, who = [], []
        for n in rooms:
            d = [q for q in dev[n] if q[0] in kinds]
            if cur and sum(x[0] != "switch" for x in cur + d) > most: yield who, cur; cur, who = [], []
            if d: cur = cur + d; who = who + [n]
        if cur: yield who, cur
    for who, d in groups(("light", "switch"), h.net, 10): new("Lights: " + ", ".join(who), A["light"], lo, "light", d)
    new("Lights: outside", A["light"], lo, "light", out); dry = [n for n in h.net if h.kind[n] not in ("kitchen", "bath", "laundry", "garage")]
    for who, d in groups(("socket",), dry, 9): new("Sockets: " + ", ".join(who), A["socket"], lo, "power", d)
    for kd in ("kitchen", "laundry", "garage"):
        for n in [n for n in h.net if h.kind[n] == kd]: new(f"Sockets: {n}, shock protected", A["socket"], lo, "power", [q for q in dev[n] if q[0] == "gfci"])
    new("Sockets: bathrooms, shock protected", A["socket"], lo, "power", [q for n in h.net if h.kind[n] == "bath" for q in dev[n] if q[0] == "gfci"])
    for t in h.things:
        if t.k in ("hob", "dryer", "washer", "dishwasher", "fridge"): dx, dy = SIDES[t.back]; cx, cy = t.g.centroid.x, t.g.centroid.y; big = t.k in ("hob", "dryer"); new(f"{t.room}: {'hob and oven' if t.k == 'hob' else t.k}", A[t.k] if big else A["socket"], hi if big else lo, "power", [("plug", round(cx + dx * .8, 2), round(cy + dy * .8, 2), 2)])
    new("Water heater", A["heater"], hi, "power", [("heater", hx, hy, 5)])
    for n in h.net: new(f"Air con: {n}", A["ac"], hi, "ac", [q for q in dev[n] if q[0] in ("ac", "ac_out")])
    g = next((o for o in h.ops if o.type == "garage"), None)
    if g: d, c, *_ = h.walls[g.wall]; sd = 1 if h.room_at(*at(d, c, g.u, .6)) == g.rooms[0] else -1; new("Garage door motor", A["socket"], lo, "power", [("motor", *at(d, c, g.u, sd * 8), C - .6)])
    if g and V.get("car_charger"): new("Car charger, ready for one", A["car"], hi, "power", [("car", *at(d, c, max(g.a - .9, h.walls[g.wall][2] + .5), sd * .5), 4)])
    new("Smoke alarms, linked", A["light"], lo, "safety", [q for n in h.net for q in dev[n] if q[0] == "smoke"]); h.dev = dev
    # ---- cable routes: up to the ceiling, square across, down
    bx, by = V["board"]; B = (bx, by, 5); h.wires = []
    for c in h.circuits:
        cur, left, z = B, list(c.dev), C + .15 + .015 * c.n
        while left:
            q = min(left, key=lambda q: abs(q[1] - cur[0]) + abs(q[2] - cur[1])); left.remove(q); q = q[1:]
            h.wires.append(dict(n=c.n, k=c.k, pts=tidy([cur, (cur[0], cur[1], z), (q[0], cur[1], z), (q[0], q[1], z), q]))); cur = q
    px, py = V["power"]; h.wires.append(dict(n=0, k="supply", pts=tidy([(px, py, 3), (px, py, -2), (px, by, -2), (bx, by, -2), B])))


def checks(h):
    """(group, passed, what, detail). 'Plan' must all pass; 'Asked for' and 'Local rules' are what the owner and the planners want."""
    s, out = h.s, []; ok = lambda g, c, t, d="": out.append((g, bool(c), t, str(d))); W, D = s.LOT; R, B = s.RULES, s.BRIEF; ft = lambda v: size(v, s.UNITS); T = s.SITE; V = s.SERVICES
    P = "Plan"; kinds = list(h.kind.values())
    # rooms and doors
    link = {n: set() for n in [*h.poly, "outside"]}
    for a, b in s.OPEN: link[a].add(b); link[b].add(a)
    for n in h.poly:
        if h.kind[n] == "porch": link[n].add("outside"); link["outside"].add(n)
    for o in h.ops:
        d, c, a, b, ext = h.walls[o.wall]; real = h.sides(o)
        if o.type == "window": ok(P, ext and o.rooms[0] in real, f"{o.m} is on an outside wall of {o.rooms[0]}", f"it is between {' and '.join(sorted(real))}")
        else:
            ok(P, real == set(o.rooms), f"{o.m} joins {o.rooms[0]} and {o.rooms[1]}", f"it is between {' and '.join(sorted(real))}")
            if real == set(o.rooms): link[o.rooms[0]].add(o.rooms[1]); link[o.rooms[1]].add(o.rooms[0])
        ok(P, o.a >= a + .3 and o.b <= b - .3 and o.top <= h.ceil, f"{o.m} fits in its wall", f"wall runs {a:g} to {b:g}, opening {o.a:g} to {o.b:g}, top {o.top:g}, ceiling {h.ceil:g}")
        cross = [w for w in h.walls if w[0] != d and a < w[1] < b and w[2] - .3 <= c <= w[3] + .3 and o.a - .15 < w[1] < o.b + .15]; ok(P, not cross, f"{o.m}: no wall runs into it", [w[1] for w in cross])
        if o.hinge: hit = [t.k for t in h.things if o.swing.intersection(t.g).area > .15]; ok(P, not hit, f"{o.m} ({o.rooms[0]}) opens without hitting anything", hit)
        if o.type in ("front", "door"): ok(P, o.w >= (3 if o.type == "front" else 2.4), f"{o.m} is wide enough to use", ft(o.w))
    for i, a in enumerate(h.ops):
        for b in h.ops[i + 1:]:
            if a.wall == b.wall: ok(P, a.b + .3 <= b.a or b.b + .3 <= a.a, f"{a.m} and {b.m} do not overlap")
    seen, todo = {"outside"}, ["outside"]
    while todo:
        for n in link[todo.pop()] - seen: seen.add(n); todo.append(n)
    for n in h.poly: ok(P, n in seen, f"You can walk to {n}")
    ok(P, any(o.type == "front" for o in h.ops), "There is a front door")
    for n, net in h.net.items():
        k = h.kind[n]; x0, y0, x1, y1 = net.bounds; w = min(x1 - x0, y1 - y0); mine = [n] + [q for a in s.OPEN if n in a for q in a if q != n]
        if k in LIVED:
            g = sum(o.w * (o.top - o.sill) for o in h.ops if o.type in ("window", "slide") and set(o.rooms) & set(mine)); ar = sum(h.net[q].area for q in mine); ok(P, g >= .1 * ar, f"{n} has daylight: glass at least 10% of the floor", f"{g / ar:.0%}")
        if k == "bedroom":
            ok(P, net.area >= 90 and w >= 8.5, f"{n} is big enough for a bed", f"{area(net.area, s.UNITS)}, {ft(w)} at its narrowest"); ok(P, any(o.rooms[0] == n and (o.type == "slide" or o.type == "window" and o.w >= 2 and o.top - o.sill >= 4 and o.sill <= 3.6) for o in h.ops), f"{n} has a window or glass door to escape through")
            ok(P, any(t.k == "bed" and t.room == n for t in h.things), f"{n} has a bed")
        if k == "bath": ok(P, {"wc", "basin"} <= {t.k for t in h.things if t.room == n}, f"{n} has a toilet and basin")
        if k == "kitchen": ok(P, {"sink", "hob", "fridge"} <= {t.k for t in h.things if t.room == n}, f"{n} has a sink, hob and fridge")
        if k == "hall": ok(P, w >= 3, f"{n} is at least {ft(3)} wide", ft(w))
        if k == "garage": ok(P, any(o.type == "garage" and n in o.rooms for o in h.ops), f"{n} has a garage door")
        d = h.dev[n]; ok(P, any(q[0] == "light" for q in d), f"{n} has a light"); ok(P, any(q[0] == "switch" for m in mine for q in h.dev[m]), f"{n} has a switch")
        if k in LIVED: ok(P, sum(q[0] in ("socket", "gfci") for q in d) >= 2, f"{n} has sockets", sum(q[0] in ("socket", "gfci") for q in d))
    # things
    paved = unary_union([box(*r) for r in [*T.get("drive", []), *T.get("paths", []), *T.get("paving", [])]] + [h.porch]); pool = box(*T["pool"]) if T.get("pool") else Polygon()
    for t in h.things:
        w = f"{t.k} at ({t.r[0]:g}, {t.r[1]:g})"
        if t.room in h.net: ok(P, t.g.intersection(h.cut).area < .05, f"{w} is clear of the walls", f"in {t.room}")
        else: ok(P, t.k in OUTDOOR and h.lot.contains(t.g) and t.g.intersection(h.foot).area < .05 and t.g.intersection(pool).area < .05, f"{w} stands outside, on the land and clear of the house and pool")
        for o in h.ops:
            if o.type != "window" and t.k != "car": ok(P, h.hole(o, 2.2, -.3).intersection(t.g).area < .1, f"{w} does not block {o.m}") if h.hole(o, 2.2, -.3).intersects(t.g) else None
    for i, a in enumerate(h.things):
        for b in h.things[i + 1:]:
            if {a.k, b.k} & STACKS and "counter" in (a.k, b.k) or {a.k, b.k} & STACKS and "island" in (a.k, b.k): continue
            if a.g.intersects(b.g): ok(P, a.g.intersection(b.g).area < .05, f"{a.k} and {b.k} at ({a.r[0]:g}, {a.r[1]:g}) do not overlap")
    # using the house: a person can walk everywhere, stand at everything, and sit facing the table
    for n in h.net: ok(P, h.reach.intersection(h.net[n]).area > .5, f"Someone can walk from the front door into {n} without squeezing past anything")
    for t in h.things:
        dx, dy = SIDES[t.back]; x0, y0, x1, y1 = t.r
        if t.k in STAND:
            m = .25; q = box(x0 + m, y0 + m, x1 - m, y1 - m); f = {(0, 1): (x0 + m, y0 - 2, x1 - m, y0), (0, -1): (x0 + m, y1, x1 - m, y1 + 2), (1, 0): (x0 - 2, y0 + m, x0, y1 - m), (-1, 0): (x1, y0 + m, x1 + 2, y1 - m)}[dx, dy]
            hit = [o.k for o in h.things if o is not t and o.k not in STACKS and not o.g.contains(q) and box(*f).intersection(o.g).area > .1] + ["a wall"] * (box(*f).intersection(h.cut).area > .1); ok(P, not hit, f"There is room to stand at the {t.k} at ({x0:g}, {y0:g})", hit)
        if t.k == "chair":
            for o in h.things:
                if o.k == "table" and o.room == t.room and t.g.distance(o.g) < 1.5: a, b = o.g.centroid.x - t.g.centroid.x, o.g.centroid.y - t.g.centroid.y; ok(P, a * dx + b * dy <= 0, f"The chair at ({x0:g}, {y0:g}) does not have its back to the table")
    # land
    for n, g in [("The house", unary_union([h.foot, h.porch])), ("The roof edge", h.outline)]: ok(P, h.lot.buffer(.01).contains(g), f"{n} is on the land")
    if not pool.is_empty: ok(P, h.lot.buffer(-3).contains(pool) and pool.distance(h.foot) >= 3 and pool.intersection(paved).area < .1, "The pool is clear of the house, paving and boundary")
    for g in (o for o in h.ops if o.type == "garage"): ok(P, any(box(*r).buffer(.5).intersects(h.hole(g, .5)) for r in T.get("drive", [])), "The drive meets the garage door")
    if T.get("drive") and T.get("fence"): ok(P, any(a <= r[0] + 2 and b >= r[2] - 2 for r in T["drive"] for a, b in T.get("gates", [])), "The drive has a gate in the fence")
    for k, x, y in T.get("trees", []): ok(P, h.lot.contains(Point(x, y)) and Point(x, y).distance(unary_union([h.foot, h.porch, paved, pool])) >= 1.5, f"{k} at ({x:g}, {y:g}) is on the land, off the paving")
    for q in h.posts: ok(P, all(h.hole(o, 5).distance(Point(q)) > .3 for o in h.ops if o.type in ("front", "garage")), f"Post at ({q[0]:g}, {q[1]:g}) leaves the door clear")
    # services
    for n, w in (("heater", "water heater"), ("board", "breaker board")):
        q = Point(V[n]); r = h.room_at(*V[n]); near = .8 if n == "heater" else .3
        ok(P, r in h.net and h.kind[r] in ("garage", "laundry", "store", "closet", "hall", "kitchen") and q.distance(h.solid) < 1.5, f"The {w} is on a wall in a service room", f"it is in {r}, {ft(q.distance(h.solid))} from a wall")
        hit = [t.k for t in h.things if t.g.distance(q) < near] + [o.m for o in h.ops if o.type != "window" and (h.hole(o, 2.2).distance(q) < near or o.hinge and o.swing.distance(q) < near)]; ok(P, not hit, f"Nothing is in the way of the {w}", hit)
    for n in ("water", "power", "waste"): ok(P, h.lot.buffer(.01).contains(Point(V[n])), f"The {n} connection is on the land")
    e = Point(V["waste"]); ok(P, e.distance(h.foot) >= (10 if "eptic" in V["waste_kind"] else 0) and e.distance(pool if not pool.is_empty else Point(-99, -99)) >= 5, f"The {V['waste_kind'].lower()} is clear of the house and pool", ft(e.distance(h.foot)))
    under = [p["label"] for p in h.pipes if p["k"] in ("waste", "cold") and p["pts"][-1][2] < -1 and len(p["pts"]) > 1 and LineString([q[:2] for q in p["pts"]]).length > 0 and not pool.is_empty and LineString([q[:2] for q in p["pts"]]).intersects(pool)]; ok(P, not under, "No buried pipe runs under the pool", sorted(set(under)))
    ok(P, all(a[2] >= b[2] - .001 for p in h.pipes if p["k"] == "waste" for a, b in zip(p["pts"], p["pts"][1:])), "Every drain runs downhill")
    if V.get("aircon"): ok(P, not h.no_ac, "Every main room has an outside wall for air con", h.no_ac)
    # the brief
    G = "Asked for"
    for k, kd in (("bedrooms", "bedroom"), ("bathrooms", "bath")):
        if B.get(k) is not None: ok(G, kinds.count(kd) == B[k], f"{B[k]} {k}", f"the plan has {kinds.count(kd)}")
    if B.get("cars") is not None: n = sum(int((q.b - q.a + 3) // 9.5) for q in h.ops if q.type == "garage") + sum(t.k == "car" and t.room not in h.net for t in h.things); ok(G, n >= B["cars"], f"Parking for {B['cars']}", f"room for {n}")
    # local rules
    G = "Local rules"; body = unary_union([h.foot, h.porch]); x0, y0, x1, y1 = body.bounds
    if R.get("cover"): ok(G, h.cover <= R["cover"], f"Covers no more than {R['cover']:.0%} of the land", f"{h.cover:.1%}")
    for k, v, t in (("front", y0, "street"), ("back", D - y1, "back"), ("side", min(x0, W - x1), "sides")):
        if R.get(k) is not None: ok(G, v >= R[k] - .01, f"At least {ft(R[k])} from the {t}", ft(v))
    if R.get("height"): ok(G, h.top - GROUND <= R["height"], f"No taller than {ft(R['height'])}", ft(h.top - GROUND))
    h.unknown = [k for k in ("cover", "front", "side", "back", "height") if R.get(k) is None]
    return out


def size(v, u):
    if u == "m": return f"{v * .3048:.2f} m"
    t = round(v * 12); return f"{t} in" if 0 < t < 12 else f"{t // 12} ft" + (f" {t % 12} in" if t % 12 else "")
def pipe(v, u): return {.5: "15 mm", .75: "20 mm", 1: "25 mm", 2: "50 mm", 3: "75 mm", 4: "100 mm"}[v] if u == "m" else {.5: "1/2 in", .75: "3/4 in"}.get(v, f"{v} in")
def area(v, u): return f"{v * .092903:.1f} sq m" if u == "m" else f"{v:,.0f} sq ft"

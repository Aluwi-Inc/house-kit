"""Draws the sheets as SVG, from the solved house. Each sheet is A3 landscape, in millimetres."""
import math
from html import escape
from shapely.geometry import box, Point
from shapely.ops import unary_union
from . import cost
from .plan import GROUND, EXT, SIDES, FALL, at, parts, pipe, size, area

COL = dict(cold="#1f6fd0", hot="#d23a2a", waste="#8a5628", vent="#a07a4e", light="#b57a00", power="#c8451a", ac="#0b87a6", safety="#c0104a", supply="#111")
SIGN = dict(switch="S", smoke="SM", ac="AC", ac_out="OUT", heater="WH", motor="M", car="EV", plug="P", eave="", light="x", socket="", gfci="G")


class Sheet:
    def __init__(q, h, no, title, bounds, area_=(14, 14, 300, 262)):
        q.h, q.no, q.title, q.o = h, no, title, []; x0, y0, x1, y1 = bounds; ax, ay, aw, ah = area_
        q.s = min(aw / (x1 - x0), ah / (y1 - y0)); q.ox = ax + (aw - (x1 - x0) * q.s) / 2 - x0 * q.s; q.oy = ay + ah - (ah - (y1 - y0) * q.s) / 2 + y0 * q.s; q.side = 276.0; q.b = box(*bounds); q.view = ((10 - q.ox) / q.s, (q.oy - 278) / q.s, (320 - q.ox) / q.s, (q.oy - 10) / q.s)
    def p(q, x, y): return q.ox + x * q.s, q.oy - y * q.s
    def path(q, pts, stroke="#222", w=.25, fill="none", dash=None, close=False):
        d = "M" + "L".join("%.2f %.2f" % q.p(*p[:2]) for p in pts) + ("Z" if close else ""); q.o.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def shape(q, g, fill="none", stroke="none", w=.25, dash=None):
        for g in parts(g):
            d = "".join("M" + "L".join("%.2f %.2f" % q.p(*p) for p in r.coords) + "Z" for r in [g.exterior, *g.interiors]); q.o.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def text(q, x, y, t, mm=2.6, col="#222", bold=False, dy=0, dx=0, anchor="middle", rot=0, paper=False):
        a, b = (x, y) if paper else q.p(x, y); a += dx; b += dy + mm * .35
        q.o.append(f'<text x="{a:.2f}" y="{b:.2f}" font-size="{mm}" fill="{col}" text-anchor="{anchor}"' + ("" if paper else ' stroke="#fff" stroke-width=".5" paint-order="stroke"') + (' font-weight="700"' if bold else "") + (f' transform="rotate({rot} {a:.2f} {b:.2f})"' if rot else "") + f'>{escape(str(t))}</text>')
    def dot(q, x, y, r, fill="#fff", stroke="#222", w=.3): a, b = q.p(x, y); q.o.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')
    def dim(q, a, b, off, horiz=True):
        """a, b in feet along the wall; off = where the line stands, in feet on the other axis"""
        f = (lambda u, n=0: (u, off + n)) if horiz else (lambda u, n=0: (off + n, u)); t = 1 / q.s; q.path([f(a), f(b)], "#777", .18)
        for u in (a, b): q.path([f(u, -t), f(u, t)], "#777", .3)
        if (b - a) * q.s > 9: q.text(*f((a + b) / 2), size(b - a, q.h.s.UNITS), 2.1, "#555", dy=-1.7 if horiz else 0, dx=0 if horiz else -1.7, rot=0 if horiz else -90)
    def notes(q, head, lines, x=326, col=None):
        q.text(x, q.side - 262 + 6, head, 3.4, col or "#222", True, anchor="start", paper=True); y = q.side - 262 + 12
        for l in lines:
            for i, r in enumerate(wrap(l, 44)): q.text(x, y, r, 2.5, anchor="start", paper=True); y += 3.7
            y += .8
        q.side = y + 262 + 3
    def svg(q):
        s = q.h.s; f = lambda x, t, mm, b=False: q.text(x, 287, t, mm, bold=b, anchor="start", paper=True)
        q.o.append('<path d="M8 8H412V291H8ZM8 280H412M322 8V280M330 280V291" fill="none" stroke="#222" stroke-width=".4"/>')
        f(12, f"{s.NAME}. {q.title}", 4, True); f(150, "CONCEPT ONLY. Not for permits or building. A registered architect and engineer must check it.", 2.7); f(334, f"Sheet {q.no}", 4, True)
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" role="img" aria-label="{escape(q.title)}"><rect width="420" height="297" fill="#fff"/><g font-family="Helvetica, Arial, sans-serif">{"".join(q.o)}</g></svg>'


def wrap(t, n):
    out = [""]
    for w in t.split():
        if len(out[-1]) + len(w) > n: out.append("")
        out[-1] = (out[-1] + " " + w).strip()
    return out

def table(q, x, y, head, rows, widths, rh=5.2):
    for i, r in enumerate([head, *rows]):
        cx = x
        for t, w in zip(r, widths): q.text(cx + 1, y + rh * (i + .5), t, 2.4, bold=not i, anchor="start", paper=True); cx += w
        q.o.append(f'<path d="M{x} {y + rh * (i + 1):.1f}h{sum(widths)}" stroke="#bbb" stroke-width=".2"/>')
    return y + rh * (len(rows) + 1)

def north(q, x=390, y=262):
    a = -q.h.s.NORTH; q.o.append(f'<g transform="translate({x} {y})"><circle r="7" fill="#fff" stroke="#222" stroke-width=".3"/><g transform="rotate({a})"><path d="M0-6L3 4L0 2L-3 4Z" fill="#222"/><text y="-8.5" font-size="4" font-weight="700" text-anchor="middle">N</text></g></g>')

def scale(q, x=328, y=268):
    m = q.h.s.UNITS == "m"; n = [0, 1, 2, 5] if m else [0, 5, 10, 20]; k = q.s / .3048 if m else q.s
    if n[-1] * k > 50: n = n[:3]
    for i in range(len(n) - 1): q.o.append(f'<rect x="{x + n[i] * k:.2f}" y="{y}" width="{(n[i + 1] - n[i]) * k:.2f}" height="1.8" fill="{"#222" if i % 2 == 0 else "#fff"}" stroke="#222" stroke-width=".2"/>')
    for v in n: q.text(x + v * k, y + 4.4, v, 2.2, paper=True)
    q.text(x + n[-1] * k + 3, y + .9, "metres" if m else "feet", 2.2, anchor="start", paper=True)


def plan(q, faint=False, names=True, furniture=True):
    h = q.h; ink = "#9aa3a5" if faint else "#20282b"
    q.shape(h.porch, "#f4f1ea" if not faint else "none", "#999", .2, "1.5 1")
    if furniture:
        for t in h.things:
            if faint and not hasattr(t, "tap") or not q.b.contains(t.g): continue
            x0, y0, x1, y1 = t.r; c = "#b9bfc0" if faint else "#8d9699"; q.path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c, .2, "#fff" if not faint else "none", "1.2 .8" if t.k == "car" else None, True)
            if t.k == "shower": q.path([(x0, y0), (x1, y1)], c, .15); q.path([(x0, y1), (x1, y0)], c, .15)
            if t.k == "bed": dx, dy = SIDES[t.back]; a, b = (x1 - x0) * .25, (y1 - y0) * .25; q.path([(x0, (y1 - b if dy > 0 else y0 + b)), (x1, (y1 - b if dy > 0 else y0 + b))] if dy else [((x1 - a if dx > 0 else x0 + a), y0), ((x1 - a if dx > 0 else x0 + a), y1)], c, .2)
    q.shape(h.cut, ink, ink, .1)
    for x, y in h.posts: q.shape(box(x - .35, y - .35, x + .35, y + .35), ink)
    for o in h.ops:
        d, c, _, _, ext = h.walls[o.wall]; t = EXT / 2 if ext else .2; ln = lambda n, col, w=.25: q.path([at(d, c, o.a, n), at(d, c, o.b, n)], ink if faint else col, w)
        if o.type in ("window", "slide"): [ln(n, "#2a7d92") for n in (-t, 0, t)]
        elif o.type == "garage": [ln(n, "#555") for n in (-t, t)]
        elif o.hinge: q.path([*list(o.swing.exterior.coords)[1:-1], at(d, c, o.a if o.hinge[0] == 0 else o.b)], ink if faint else "#777", .2)
    if names:
        for n, p in h.poly.items():
            g = h.net.get(n, p); x0, y0, x1, y1 = g.bounds; c = g.representative_point() if len(g.exterior.coords) > 5 else g.centroid; wd, dp = (x1 - x0) * q.s, (y1 - y0) * q.s; rot = -90 if wd < 13 and dp > wd else 0
            room = dp if rot else wd; mm = max(1.7, min(3.2, room / (len(n) * .58))); y = c.y
            q.text(c.x, y, n, mm, "#777" if faint else "#111", True, dy=0 if rot else 4.5 if faint else -1.6, dx=-1.4 if rot else 0, rot=rot)
            if not faint: q.text(c.x, y, f"{size(x1 - x0, h.s.UNITS)} x {size(y1 - y0, h.s.UNITS)}" if min(wd, 99) > 24 and not rot else area(g.area, h.s.UNITS), 1.9, "#444", dy=0 if rot else 1.9, dx=1.6 if rot else 0, rot=rot)

def chains(q):
    h = q.h; x0, y0, x1, y1 = unary_union([h.foot, h.porch]).bounds; f = h.foot.bounds; k = 7 / q.s
    xs = sorted({round(p[0], 2) for p in h.foot.exterior.coords}); ys = sorted({round(p[1], 2) for p in h.foot.exterior.coords})
    for v, off, hz in ((xs, y0 - k, True), (ys, x0 - k, False)):
        for a, b in zip(v, v[1:]): q.dim(a, b, off, hz)
        if len(v) > 2: q.dim(v[0], v[-1], off - k, hz)


def draw(h):
    s = h.s; W, D = s.LOT; T, V = s.SITE, s.SERVICES; U = s.UNITS; out = []; x0, y0, x1, y1 = unary_union([h.foot, h.porch]).bounds; house = (x0 - 9, y0 - 9, x1 + 3, y1 + 3); lot = (-5, -10, W + 5, D + 4)
    def new(no, title, about, b): q = Sheet(h, no, title, b); out.append((q, about)); return q
    def land(q, faint=False):
        q.shape(h.lot.intersection(box(*q.view)) if faint else h.lot, "none" if faint else "#eef3e6", "#bbb" if faint else "#222", .5, "6 1.5 1 1.5")
        if faint: return
        for k in ("drive", "paths", "paving"): [q.shape(box(*r), "#ddd8cc", "#aaa", .15) for r in T.get(k, [])]
        for r in T.get("beds", []): q.shape(box(*r), "#cfe0b8", "#9db583", .15)
        if T.get("pool"): q.shape(box(*T["pool"]), "#bfe0ea", "#4b93a8", .3); q.text((T["pool"][0] + T["pool"][2]) / 2, (T["pool"][1] + T["pool"][3]) / 2, "Pool", 3)
        for k, x, y in T.get("trees", []): q.dot(x, y, 4 * q.s if k == "tree" else 2.8 * q.s, "#d3e4bd", "#7f9d5f")
    # ---- site
    q = new("A-1", "The land", "The house on its land, with distances to the edges, the drive and where water, power and waste connect.", lot); land(q); q.shape(h.outline, "none", "#a4583c", .3, "2 1"); q.shape(unary_union([h.foot, h.porch]), "#fff", "#222", .5); q.text(*h.foot.representative_point().coords[0], "House", 4.5, bold=True)
    q.dim(0, W, D + 1.5); q.dim(0, D, -2.5, False); my = (h.foot.bounds[1] + h.foot.bounds[3]) / 2; fx0, _, fx1, _ = h.foot.bounds; ym = next((p[1] for p in h.foot.exterior.coords if p[0] == fx0), my); q.dim(0, fx0, h.foot.bounds[3] - 4); q.dim(fx1, W, y0 + 9 if y0 + 9 < D else my)
    q.dim(0, y0, x0 + 4, False); q.dim(y1, D, x0 + 4, False); q.text(W / 2, -7, "Street", 4)
    for t in h.things:
        if t.room not in h.poly: q.shape(t.g, "#fff", "#8d9699", .25, "1.2 .8")
    for k, n, c in (("water", "Water meter", "cold"), ("power", "Power meter", "supply"), ("waste", V["waste_kind"], "waste")): x, y = V[k]; q.dot(x, y, 1.6, COL[c], "#fff"); q.text(x, y, n, 2.6, COL[c], True, dy=4.5 if y > 4 else -4)
    R = s.RULES; q.notes("Key", ["Dashed red line: edge of the roof", "Long dashes: edge of the land"]); q.notes("Ground cover", [f"House and roofed porches cover {h.cover:.1%} of the land.", f"The limit is {R['cover']:.0%}." if R.get("cover") else "The local limit has not been looked up."]); q.notes("Where the rules come from", [R.get("source") or "Not looked up yet."]); north(q); scale(q)
    # ---- floor plan
    q = new("A-2", "Floor plan", "Every room with its size inside the walls, and the furniture that was used to test it.", house); plan(q); chains(q)
    for o in h.ops: d, c, *_ = h.walls[o.wall]; sd = 1 if h.room_at(*at(d, c, o.u, 1)) in (o.rooms[1], "outside") else -1; a = at(d, c, o.u, sd * 2.6 / q.s + (sd * .4)); q.dot(*a, 1.9, "#fff", "#2a7d92" if o.type == "window" else "#777", .2); q.text(*a, o.m, 1.6, "#333")
    q.notes("Floor area", [f"Living space, outside walls included: {area(h.living, U)}", f"Garage: {area(h.garage, U)}" if h.garage else "No garage", f"Roofed porches: {area(h.porch.area, U)}"]); q.notes("Walls", [f"Outside walls {size(EXT, U)} thick, inside walls {size(.42, U)}. The engineer decides which carry the roof and what they are made of."]); q.notes("Marks", ["D and W numbers are listed on sheet A-4."]); north(q); scale(q)
    # ---- the four sides
    q = Sheet(h, "A-3", "The four sides", (0, 0, 1, 1)); out.append((q, "The outside seen from each side, with the main heights."))
    for i, side in enumerate(("front", "back", "left", "right")): elevation(q, side, 14 + (i % 2) * 154, 20 + (i // 2) * 130, 146, 104)
    q.notes("Heights", [f"Ceiling: {size(h.ceil, U)} above the floor", f"Top of the roof: {size(h.top - GROUND, U)} above the ground", f"Floor: {size(-GROUND, U)} above the ground", f"Roof slope: {math.degrees(math.atan(s.LOOK['slope'])):.0f} degrees" if s.LOOK["roof"] != "flat" else "Flat roof, drained to the edges"]); q.notes("Still to design", ["Foundations, roof structure and wind or earthquake ties. The engineer sets these after a soil test."])
    # ---- lists
    q = Sheet(h, "A-4", "Doors and windows", (0, 0, 1, 1)); out.append((q, "Every door and window with its size, to price or order from."))
    kind = dict(front="Front door", door="Hinged door", open="Open doorway", slide="Sliding glass", garage="Garage door"); f = lambda v: size(v, U); q.text(14, 16, "Doors", 4, bold=True, anchor="start", paper=True); q.text(170, 16, "Windows", 4, bold=True, anchor="start", paper=True)
    table(q, 14, 20, ["Mark", "Between", "Width", "Height", "Type"], [[o.m, " / ".join(o.rooms), f(o.w), f(o.top - max(o.sill, 0)), kind[o.type]] for o in h.ops if o.type != "window"], [12, 58, 22, 22, 32]); table(q, 170, 20, ["Mark", "Room", "Width", "Height", "Sill"], [[o.m, o.rooms[0], f(o.w), f(o.top - o.sill), f(o.sill)] for o in h.ops if o.type == "window"], [12, 48, 24, 24, 24]); q.notes("Glass", ["The engineer sets the strength of the glass for the wind at the site."])
    # ---- roof
    q = new("A-5", "Roof plan", "The roof from above: which way each slope runs, the ridges and valleys, the overhang past the walls and the gutters.", (min(x0, h.outline.bounds[0]) - 9, min(y0, h.outline.bounds[1]) - 9, h.outline.bounds[2] + 4, h.outline.bounds[3] + 4)); roof(q)
    # ---- services
    grow = lambda b, pts: (min([b[0], *[p[0] - 3 for p in pts]]), min([b[1], *[p[1] - 3 for p in pts]]), max([b[2], *[p[0] + 3 for p in pts]]), max([b[3], *[p[1] + 3 for p in pts]]))
    def lines(q, ks): [q.path(p["pts"], COL[p["k"]], .9 if p["size"] >= 4 else .55 if p["size"] >= 1 else .3) for p in h.pipes if p["k"] in ks and len({x[:2] for x in p["pts"]}) > 1]
    q = new("P-1", "Water", "Blue is cold and red is hot. Every tap has its own pipe from the water heater position.", grow(house, [V["water"]])); land(q, True); plan(q, True); lines(q, ("cold", "hot")); [q.dot(*t.tap, 1, "#111") for t in h.taps]; q.dot(*V["heater"], 2.2, "#fff", COL["hot"], .6); q.text(*V["heater"], "WH", 1.8); q.dot(*V["water"], 2, COL["cold"])
    q.notes("Key", ["Blue: cold water", "Red: hot water", "Black dots: taps and appliances", "WH: water heater and the pipe manifold"]); q.notes("First estimate", [f"Main {pipe(1, U)}, pipes to taps {pipe(.5, U)}. A licensed plumber sets the sizes."]); north(q); scale(q)
    q = new("P-2", "Drains", f"Brown lines carry waste downhill to the {V['waste_kind'].lower()}.", grow(house, [V["waste"]] + [p[:2] for w in h.pipes if w["k"] == "waste" for p in w["pts"]])); land(q, True); plan(q, True); lines(q, ("waste",)); [q.dot(*t.drain, 1, "#111") for t in h.taps]; q.dot(*V["waste"], 2.4, COL["waste"]); q.text(*V["waste"], V["waste_kind"], 2.6, COL["waste"], True, dy=5)
    q.notes("Key", [f"Thick brown: {pipe(4, U)} main drain", "Thin brown: branch from each fitting", "Black dots: fittings"]); q.notes("Levels", ["Drains fall 1 in 48, about 21 mm in every metre." if U == "m" else "Drains fall 1/4 in per foot, about 1 in 48.", f"The drain arrives {size(-h.waste_z, U)} below the floor. The {V['waste_kind'].lower()} must be at least that deep, or the house needs a pump."]); q.notes("Still to design", ["Inspection chambers, vents and the final sizes, by a licensed plumber."]); north(q); scale(q)
    for no, title, ks, about in (("E-1", "Lights", ("light", "safety", "supply"), "Every light, switch and smoke alarm, with the cable that feeds it."), ("E-2", "Sockets and power", ("power", "ac", "supply"), "Sockets, air conditioning and the machines that need their own breaker.")):
        q = new(no, title, about, grow(house, [V["power"]])); land(q, True); plan(q, True, furniture=False); [q.path(w["pts"], COL[w["k"]], .22 if w["n"] else .8) for w in h.wires if w["k"] in ks]
        for c in h.circuits:
            if c.k in ks: [sign(q, d, COL[c.k]) for d in c.dev]
        q.dot(*V["board"], 2.4, "#fff", "#111", .6); q.text(*V["board"], "DB", 2, bold=True)
        q.notes("Key", ["x: ceiling light. Small dot: light under the roof edge", "S: switch. SM: smoke alarm", "DB: breaker board"] if no == "E-1" else ["Circle: socket. G: shock-protected socket", "AC: indoor unit. OUT: outdoor unit", "P: machine with its own breaker. WH: water heater", "EV: car charger. M: garage door motor", "DB: breaker board"]); q.notes("Circuits", [f"{c.n}. {c.name}" for c in h.circuits if c.k in ks][:22]); north(q); scale(q)
    q = Sheet(h, "E-3", "Breaker board", (0, 0, 1, 1)); out.append((q, "Every circuit with a first breaker size.")); q.text(14, 16, f"Breaker board, {V['system']} volts", 4, bold=True, anchor="start", paper=True); n = 0
    table(q, 14, 20, ["No.", "Circuit", "Breaker", "Volts", "Points"], [[c.n, c.name if len(c.name) < 92 else c.name[:89] + "...", f"{c.amps} A", c.volts, len(c.dev)] for c in h.circuits], [12, 190, 26, 26, 26], min(5.4, 250 / (len(h.circuits) + 1))); q.notes("To confirm", ["Breakers are first estimates. A licensed electrician works out the load, the cables and the supply size under the local wiring rules."])
    rows = cost.lines(h); q = Sheet(h, "Q-1", "Cost list", (0, 0, 1, 1)); out.append((q, "Everything to buy, counted from this plan. Prices are only the ones somebody has looked up.")); cur = s.COSTS.get("currency", ""); q.text(14, 14, "Quantities and prices" + (f", {cur}" if cur else ""), 4, bold=True, anchor="start", paper=True); sm = cost.total(rows); ex = s.COSTS.get("extra", .1)
    table(q, 14, 18, ["Part", "Item", "Quantity", "Price each", "Total", "Where from"], [[r[0], r[1], f"{r[2]:,g} {r[3]}" if r[3] != "each" else f"{r[2]}", "" if r[4] is None else f"{r[4]:,.2f}", "" if r[4] is None else f"{r[4] * r[2]:,.0f}", r[5][:44]] for r in rows], [44, 76, 32, 28, 30, 90], min(5.2, 256 / (len(rows) + 1)))
    q.notes("Total", [f"{sum(r[4] is not None for r in rows)} of {len(rows)} lines have a price."] + ([f"Priced so far: {cur} {sm:,.0f}", f"With {ex:.0%} extra for surprises: {cur} {sm * (1 + ex):,.0f}"] if sm else [])); q.notes("To confirm", ["Quantities are measured from this concept, with nothing added for waste.", "Ask at least two builders to price it. The engineer's design will change the structure lines."])
    return [dict(no=q.no, title=q.title, about=a, svg=q.svg()) for q, a in out]


def sign(q, d, col):
    k, x, y = d[:3]; t = SIGN[k]
    if k == "eave": q.dot(x, y, .9, col, col); return
    q.dot(x, y, 1.2 if k in ("light", "socket", "gfci") else 1.9, "#fff", col, .3)
    if k == "socket": q.path([(x - 1.2 / q.s, y), (x + 1.2 / q.s, y)], col, .3)
    if t: q.text(x, y, t, 1.7 if len(t) < 3 else 1.3, col, True)


def roof(q):
    h = q.h; s = h.s; U = s.UNITS; flat_ = s.LOOK["roof"] == "flat"; deg = math.degrees(math.atan(s.LOOK["slope"])); tint = {(0, 1): "#f3efe6", (0, -1): "#e3ddd0", (1, 0): "#ebe6da", (-1, 0): "#dad3c4", (0, 0): "#eeeae0"}
    for g, dx, dy in h.faces: q.shape(g, tint[dx, dy])
    for i, (g, ax, ay) in enumerate(h.faces):
        for k, bx, by in h.faces[i + 1:]:
            e = g.buffer(.05).intersection(k.buffer(.05))
            for p in parts(e):
                m = p.minimum_rotated_rectangle
                if m.geom_type != "Polygon": continue
                c = list(m.exterior.coords); a, b, d = c[0], c[1], c[2]; long = math.dist(a, b) > math.dist(b, d); l = [((a[0] + c[3][0]) / 2, (a[1] + c[3][1]) / 2), ((b[0] + d[0]) / 2, (b[1] + d[1]) / 2)] if long else [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ((d[0] + c[3][0]) / 2, (d[1] + c[3][1]) / 2)]
                if math.dist(*l) < 1: continue
                if (ax, ay) == (-bx, -by): q.path(l, "#222", .7); continue
                mx, my = (l[0][0] + l[1][0]) / 2, (l[0][1] + l[1][1]) / 2; near = g.intersection(Point(mx, my).buffer(.8)).representative_point(); up = ax * (mx - near.x) + ay * (my - near.y) > 0; q.path(l, "#222" if up else COL["cold"], .4 if up else .7, dash=None if up else "2 1")
    q.shape(h.foot, "none", "#777", .3, "1.6 1.2"); q.shape(h.porch, "none", "#aaa", .25, "1 1"); q.shape(h.outline, "none", "#222", .5); t = .5
    for d, c, a, b in h.gutter: q.path([at(d, c, a), at(d, c, b)], COL["cold"], 1.1)
    for x, y in h.pipes_down: q.dot(x, y, 1.7, "#fff", COL["cold"], .6)
    for g, dx, dy in h.faces:
        c = g.representative_point(); x, y = c.x, c.y
        if flat_ or g.area * q.s ** 2 < 180: continue
        k = 5 / q.s; q.path([(x + dx * k, y + dy * k), (x - dx * k, y - dy * k)], "#a4583c", .5); q.path([(x - dx * k + (dx + dy) * k * .3, y - dy * k + (dy + dx) * k * .3), (x - dx * k, y - dy * k), (x - dx * k + (dx - dy) * k * .3, y - dy * k + (dy - dx) * k * .3)], "#a4583c", .5); q.text(x, y, f"{deg:.0f}°", 3, "#a4583c", True, dx=5 if dy else 0, dy=0 if dy else -3)
    x0, y0, x1, y1 = h.outline.bounds; q.dim(x0, x1, y0 - 5 / q.s); q.dim(y0, y1, x0 - 5 / q.s, False)
    q.notes("Key", ["Red arrows point downhill", "Thick black: ridge, the top. Thin black: hip, an outside corner", "Blue dashes: valley, an inside corner. These leak first", "Thick blue: gutter. Circles: downpipes", "Grey dashes: the walls below"])
    q.notes("Sizes", ([f"Slope: {deg:.0f} degrees, {s.LOOK['slope'] * 12:.1f} in 12", f"Ridge: {size(h.top - GROUND, U)} above the ground"] if not flat_ else ["Flat, with a small fall to the edges for the rain"]) + [f"Overhang: {size(s.LOOK['eave'], U)} past the walls", f"Roof to cover, along the slope: {area(h.roof_true, U)}", f"Gutter: {size(sum(r[3] - r[2] for r in h.gutter), U)}, with {len(h.pipes_down)} downpipes"])
    q.notes("To confirm", ["Seamless gutters are made on site in one length, so there are no joints to leak. Ask if somebody near you makes them.", "The engineer sizes the timbers or trusses and the straps that hold the roof down in high wind."]); north(q); scale(q)


def elevation(q, side, px, py, pw, ph):
    """Looks at one side. Far parts are drawn first, near parts cover them."""
    h = q.h; s = h.s; b = h.outline.bounds; ax = side in ("front", "back"); u0, u1 = (b[0], b[2]) if ax else (b[1], b[3]); k = min(pw / (u1 - u0), ph / (h.top - GROUND + 2)); mir = side in ("back", "left")
    X = lambda u: px + pw / 2 + ((u - (u0 + u1) / 2) * (-1 if mir else 1)) * k; Y = lambda z: py + ph - (z - GROUND) * k; near = -1 if side in ("front", "left") else 1
    def poly(pts, fill, w=.25): q.o.append('<path d="M' + "L".join(f"{X(u):.2f} {Y(z):.2f}" for u, z in pts) + f'Z" fill="{fill}" stroke="#333" stroke-width="{w}"/>')
    r4 = lambda a, c, z0, z1, f, w=.25: poly([(a, z0), (c, z0), (c, z1), (a, z1)], f, w); L = s.LOOK; items = []; tint = "#" + "".join(f"{round(int(L['roof_colour'][i:i + 2], 16) * .6 + 255 * .4):02x}" for i in (1, 3, 5))
    for i, (d, c, a, e, ext) in enumerate(h.walls):
        if not ext or (d == "x") != ax or h.shell.contains(Point(at(d, c, (a + e) / 2, near * .2))): continue
        items.append((c * near, 0, lambda a=a, e=e, i=i: (r4(a - EXT / 2, e + EXT / 2, GROUND, h.eave_z, "#f7f5ef"), [r4(o.a, o.b, max(o.sill, GROUND), o.top, "#cfe3e8" if o.type in ("window", "slide") else "#e4ddd0") for o in h.ops if o.wall == i])))
    for x, y in h.posts: items.append(((y if ax else x) * near, 1, lambda u=(x if ax else y): r4(u - .35, u + .35, GROUND, h.eave_z, "#eee9dd")))
    for x0, y0, x1, y1 in h.rects:
        (a, e), (n0, n1) = ((x0, x1), (y0, y1)) if ax else ((y0, y1), (x0, x1)); edge = (n0 if near < 0 else n1) * near; w, dp = e - a, n1 - n0; r = min(w, dp) / 2; z, t = h.eave_z, h.eave_z + L["slope"] * r; ev = L["eave"]
        if L["roof"] == "flat": items.append((edge, 2, lambda a=a, e=e: r4(a, e, z, h.top, "#ddd9d0")))
        elif L["roof"] == "hip": items.append((edge - .01, 2, lambda a=a, e=e, r=r, t=t: poly([(a, z), (e, z), (max(e - r, a + r), t), (min(a + r, e - r), t)], tint)))
        elif w >= dp if ax else w > dp: items.append((edge, 2, lambda a=a, e=e, t=t: r4(a, e, z, t, tint)))
        else: items.append((edge, 2, lambda a=a, e=e, t=t: poly([(a, z), (e, z), ((a + e) / 2, t)], "#f0ece2")))
    for _, _, f in sorted(items, key=lambda i: i[:2]): f()
    q.o.append(f'<path d="M{px} {Y(GROUND):.2f}h{pw}" stroke="#222" stroke-width=".6"/>'); face = "north east south west".split(); turn = dict(back=0, right=1, front=2, left=3)[side]
    q.text(px + pw / 2, py + ph + 6, f"{side.capitalize()}, facing {face[(turn + round(s.NORTH / 90)) % 4]}" if s.NORTH % 90 == 0 else side.capitalize(), 3.4, bold=True, paper=True)

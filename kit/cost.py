"""Counts what the house needs, and adds up the prices the owner or their AI has found. It never makes up a price."""
import csv, io, math
from .plan import GROUND, need

APPLIANCES = dict(sink="Kitchen sink and tap", hob="Hob and oven", dishwasher="Dishwasher", fridge="Fridge", washer="Washing machine", dryer="Dryer", wc="Toilet", basin="Basin and tap", shower="Shower", bath="Bath and tap")
DOORS = dict(front="Front door", door="Inside and side doors", slide="Sliding glass doors", garage="Garage door")


def lines(h):
    """[group, item, quantity, unit, price each or None, where the price comes from]"""
    s = h.s; m = s.UNITS == "m"; T = s.SITE; out = []; box_ = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    add = lambda g, item, q, u="each": q > .005 and out.append([g, item, round(q, 1) if u != "each" else round(q), u])
    A = lambda g, item, v: add(g, item, v * .092903 if m else v, "sq m" if m else "sq ft"); L = lambda g, item, v: add(g, item, v * .3048 if m else v, "m" if m else "ft")
    hole = lambda ext: sum(o.w * (o.top - max(o.sill, 0)) for o in h.ops if h.walls[o.wall][4] == ext); run = lambda ext: sum(w[3] - w[2] for w in h.walls if w[4] == ext); C = h.ceil
    ext, inn = run(True) * (C - GROUND) - hole(True), run(False) * C - hole(False)
    g = "Structure"; L(g, "Foundation under the outside walls", run(True)); A(g, "Ground floor slab", h.foot.area + h.porch.area); A(g, "Outside walls", ext); A(g, "Inside walls", inn); add(g, "Porch posts", len(h.posts))
    g = "Roof"; A(g, "Roof frame, covering and insulation", h.roof_true); L(g, "Gutter", sum(r[3] - r[2] for r in h.gutter)); add(g, "Downpipes", len(h.pipes_down))
    g = "Openings"; A(g, "Windows", sum(o.w * (o.top - o.sill) for o in h.ops if o.type == "window")); [add(g, n, sum(o.type == k for o in h.ops)) for k, n in DOORS.items()]
    g = "Finishes"; wet = sum(p.area for n, p in h.net.items() if h.kind[n] in ("bath", "laundry")); gar = sum(p.area for n, p in h.net.items() if h.kind[n] == "garage")
    A(g, "Floor finish, dry rooms", sum(p.area for p in h.net.values()) - wet - gar); A(g, "Floor tiles, wet rooms", wet); A(g, "Porch paving", h.porch.area); A(g, "Ceilings", sum(p.area for p in h.net.values())); A(g, "Paint and plaster, inside", ext * C / (C - GROUND) + inn * 2); A(g, "Paint or cladding, outside", ext)
    g = "Kitchen and bathrooms"; L(g, "Kitchen and laundry counters and cupboards", sum(max(t.r[2] - t.r[0], t.r[3] - t.r[1]) for t in h.things if t.k in ("counter", "island"))); L(g, "Wardrobes", sum(max(t.r[2] - t.r[0], t.r[3] - t.r[1]) for t in h.things if t.k == "wardrobe")); [add(g, n, sum(t.k == k for t in h.things)) for k, n in APPLIANCES.items()]
    g = "Water and drains"; far = lambda p: sum(math.dist(a, b) for a, b in zip(p["pts"], p["pts"][1:])); L(g, "Water pipe", sum(far(p) for p in h.pipes if p["k"] in ("cold", "hot"))); seen = {(p["k"], a, b): math.dist(a, b) for p in h.pipes if p["k"] in ("waste", "vent") for a, b in zip(map(tuple, p["pts"]), map(tuple, p["pts"][1:]))}; L(g, "Drain and vent pipe", sum(seen.values())); add(g, "Water heater", 1); add(g, s.SERVICES["waste_kind"], 1)
    g = "Electrics"; n = lambda *k: sum(q[0] in k for c in h.circuits for q in c.dev); L(g, "Cable", sum(far(w) for w in h.wires)); add(g, "Lights", n("light", "eave")); add(g, "Switches", n("switch")); add(g, "Sockets", n("socket", "gfci")); add(g, "Air con units", n("ac")); add(g, "Smoke alarms", n("smoke")); add(g, "Breaker board with breakers", 1); add(g, "Car charger", n("car"))
    g = "Outside"; W, D = s.LOT; A(g, "Drive, paths and paving", sum(map(box_, [*T.get("drive", []), *T.get("paths", []), *T.get("paving", [])]))); gates = T.get("gates", []) if T.get("fence") else []; L(g, "Fence or wall", 2 * (W + D) - sum(b - a for a, b in gates) if T.get("fence") else 0); add(g, "Gates", len(gates)); A(g, "Pool", box_(T["pool"]) if T.get("pool") else 0); A(g, "Planting beds", sum(map(box_, T.get("beds", [])))); add(g, "Trees", len(T.get("trees", [])))
    g = "People and papers"; add(g, "Builder's labour", 1, "total"); add(g, "Architect, engineer and surveys", 1, "total"); add(g, "Permits and connections", 1, "total")
    price = dict(s.COSTS.get("prices") or {}); names = {r[1] for r in out}; odd = sorted(set(price) - names); need(not odd, f"COSTS: {'; '.join(odd)} is not in the cost list. The names are: {'; '.join(r[1] for r in out)}")
    for r in out:
        p = price.get(r[1]); p = (p, "") if isinstance(p, (int, float)) else p or (None, ""); need(len(p) == 2 and (p[0] is None or p[0] >= 0), f"COSTS: {r[1]} needs a price, or (price, where it came from)"); r += [p[0], p[1]]
    return out


def total(rows): return sum(r[2] * r[4] for r in rows if r[4] is not None)


def sheet(h, rows):
    """A spreadsheet file with live sums, so changing a price changes the total. It opens in Excel, Numbers and Google Sheets."""
    f = io.StringIO(); w = csv.writer(f); safe = lambda t: "'" + t if t[:1] in tuple("=+-@") else t; extra = h.s.COSTS.get("extra", .1)
    w.writerow(["Part", "Item", "Quantity", "Unit", f"Price each, {h.s.COSTS.get('currency', '')}".strip(", "), "Total", "Where the price comes from"])
    for i, r in enumerate(rows, 2): w.writerow([r[0], r[1], r[2], r[3], "" if r[4] is None else r[4], f'=IF(E{i}="","",C{i}*E{i})', safe(r[5])])
    n = len(rows) + 1; w.writerow([]); w.writerow(["", "Sum of the priced lines", "", "", "", f"=SUM(F2:F{n})"]); w.writerow(["", f"Extra for surprises, {extra:.0%}", "", "", "", f"=F{n + 2}*{extra}"]); w.writerow(["", "Total", "", "", "", f"=F{n + 2}+F{n + 3}"]); return f.getvalue()

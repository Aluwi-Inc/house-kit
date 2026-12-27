"""Puts the model, the drawings and the checks into one web page that works on its own."""
import base64, json
from html import escape as E
from pathlib import Path
from shapely.geometry import Point
from . import cost
from .plan import EXT, INT, GROUND, LIVED, PERSON, at, parts, runs, area, size

HERE = Path(__file__).parent
r2 = lambda pts: [[round(float(v), 2) for v in p] for p in pts]


def model(h):
    """Everything the 3D model needs, as plain numbers."""
    s, C = h.s, h.ceil; walls = []
    for i, (d, c, a, b, ext) in enumerate(h.walls):
        t = EXT if ext else INT; out = 0 if not ext else -1 if h.shell.contains(Point(at(d, c, (a + b) / 2, .3))) else 1; cur = a - t / 2; low = GROUND - .3 if ext else 0
        def add(u0, u1, z0, z1):
            if u1 - u0 > .01 and z1 - z0 > .01: walls.append(dict(d=d, ext=ext, out=out, b=[round(v, 3) for v in ((u0, c - t / 2, z0, u1, c + t / 2, z1) if d == "x" else (c - t / 2, u0, z0, c + t / 2, u1, z1))]))
        for o in sorted((o for o in h.ops if o.wall == i), key=lambda o: o.a): add(cur, o.a, low, C); add(o.a, o.b, low, o.sill); add(o.a, o.b, o.top, C); cur = o.b
        add(cur, b + t / 2, low, C)
    ops = []
    for o in h.ops: d, c, a, b, ext = h.walls[o.wall]; out = 1 if not ext or not h.shell.contains(Point(at(d, c, o.u, .3))) else -1; ops.append(dict(t=o.type, d=d, c=c, a=o.a, b=o.b, w=o.w, z0=o.sill, z1=o.top, out=out, h=o.hinge, lo=a, hi=b))
    rooms = []
    for n, p in h.poly.items():
        g = h.net.get(n, p); q = g.representative_point(); rooms.append(dict(n=n, x=round(q.x, 2), y=round(q.y, 2), a=round(g.area), size=area(g.area, s.UNITS), open=h.kind[n] == "porch", p=r2(p.exterior.coords)))
    foot = r2(h.foot.exterior.coords); F = s.SITE; ring = lambda p: r2(p.exterior.coords); spot = lambda t: 0 if t.room in h.net else 2 if h.kind.get(t.room) == "porch" else 1
    return dict(lot=s.LOT, bounds=[round(v, 2) for v in h.foot.union(h.porch).bounds], ground=GROUND, ceil=C, eave_z=h.eave_z, top=h.top, look=s.LOOK, units=s.UNITS, walls=walls, ops=ops, foot=foot, floor=[foot], porches=[ring(p) for p in parts(h.porch)], tiled=[ring(h.net[n]) for n in h.net if h.kind[n] in ("bath", "laundry")], garage=[ring(h.net[n]) for n in h.net if h.kind[n] == "garage"],
        posts=h.posts, rects=h.rects, outline=[r2(h.outline.exterior.coords)] + [r2(i.coords) for i in h.outline.interiors], downpipes=r2(h.pipes_down), roof_area=round(h.outline.area), things=[[t.k, *t.r, t.back, spot(t)] for t in h.things], rooms=[r for r in rooms if not r["open"]], porchNames=[r for r in rooms if r["open"]],
        site=dict(pool=F.get("pool"), drive=F.get("drive", []), paths=F.get("paths", []), paving=F.get("paving", []), beds=F.get("beds", []), trees=F.get("trees", []), fence=F.get("fence"), gates=F.get("gates", [])), pipes=h.pipes, wires=h.wires, circuits=[vars(c) for c in h.circuits], blocks=h.blocks, start=h.start, door=h.door if h.start else None, person=PERSON, north=s.NORTH, lat=s.LATITUDE, place=s.PLACE, waste_z=h.waste_z, waste_kind=s.SERVICES["waste_kind"], **{k: s.SERVICES[k] for k in ("water", "heater", "waste", "power", "board")})


def build(h, res, sheets):
    s = h.s; U = s.UNITS; bad = [r for r in res if not r[1]]; kinds = list(h.kind.values()); R = s.RULES
    count = lambda n, one, many: f"{n} {one if n == 1 else many}"
    facts = [(area(h.living, U), "inside, with the outside walls"), (count(kinds.count("bedroom"), "bedroom", "bedrooms"), count(kinds.count("bath"), "bathroom", "bathrooms")), (f"{h.cover:.0%}", "of the land covered"), (size(h.top - GROUND, U), "to the top of the roof")]
    rows = "".join(f"<tr><th>{E(n)}</th><td><span class='nb'>{size(g.bounds[2] - g.bounds[0], U)}</span> x <span class='nb'>{size(g.bounds[3] - g.bounds[1], U)}</span></td><td class='nb'>{area(g.area, U)}</td></tr>" for n, p in h.poly.items() for g in [h.net.get(n, p)])
    want = "".join(f'<tr><th>{E(t)}</th><td>{E(d)}</td><td class="{"yes" if ok else "no"}">{"Yes" if ok else "No"}</td></tr>' for g, ok, t, d in res if g != "Plan")
    names = dict(cover="ground cover", front="distance from the street", side="distance from the sides", back="distance from the back", height="height"); miss = f'<p class="warn"><b>Not looked up yet:</b> {", ".join(names[k] for k in h.unknown)}. Ask the local planning office before relying on this plan.</p>' if h.unknown else ""
    wrong = f'<div class="warn"><b>{count(len(bad), "check fails", "checks fail")}</b><ul>' + "".join(f"<li>{E(t)}{' (' + E(d) + ')' if d and d != '[]' else ''}</li>" for _, _, t, d in bad) + "</ul></div>" if bad else ""
    src = E(R.get("source") or "Not looked up yet."); src = f'<a href="{E(R["link"])}">{src}</a>' if str(R.get("link") or "").startswith("http") else src
    data = json.dumps(model(h), separators=(",", ":")).replace("<", "\\u003c")
    # small lookups the model needs: the wall corner a downpipe runs down, the wall behind a roof-edge light, and which lights hang in a porch
    f = h.foot.exterior; near = {}; corners = {}
    for c in h.circuits:
        for k, x, y, z in c.dev:
            if k == "eave": q = f.interpolate(f.project(Point(x, y))); near[f"{x},{y}"] = [round(q.x + (x - q.x) * .12, 2), round(q.y + (y - q.y) * .12, 2), abs(x - q.x) > abs(y - q.y)]
    body = h.foot.union(h.porch.buffer(EXT / 2, join_style="mitre")).buffer(.15, join_style="mitre")
    for x, y in h.pipes_down: q = min(((v[0], v[1]) for g in parts(body) for v in g.exterior.coords), key=lambda v: abs(v[0] - x) + abs(v[1] - y)); corners[f"{x:.2f},{y:.2f}"] = r2([q])[0]
    porch = [f"{x},{y}" for c in h.circuits for k, x, y, z in c.dev if k == "light" and h.porch.contains(Point(x, y))]
    pre = f"const H={data},_n={json.dumps(near)},_c={json.dumps(corners)},_p={json.dumps(porch)};H.wallNear=(x,y)=>_n[x+','+y]||_n[Object.keys(_n).find(k=>k.split(',').every((v,i)=>+v===[x,y][i]))];H.inPorch=(x,y)=>_p.some(k=>k.split(',').every((v,i)=>+v===[x,y][i]));H.corner=(x,y)=>{{let b,d=1e9;for(const k in _c){{const[p,q]=k.split(',').map(Number),e=Math.abs(p-x)+Math.abs(q-y);if(e<d){{d=e;b=_c[k]}}}}return b}};"
    js = (HERE / "view.js").read_text(encoding="utf-8").replace("\nconst [W, D]", "\n" + pre + "\nconst [W, D]", 1)
    fill = dict(NAME=E(s.NAME), PLACE=E(s.PLACE), ABOUT=E(s.ABOUT), FACTS="".join(f"<li><b>{a}</b>{b}</li>" for a, b in facts), ROOMS=rows, WANT=want, MISS=miss, WRONG=wrong, SOURCE=src, PASSED=str(sum(r[0] == "Plan" and r[1] for r in res)), PLANCHECKS=str(sum(r[0] == "Plan" for r in res)), CONFIRM="".join(f"<li>{E(t)}</li>" for t in s.TO_CONFIRM),
        TABS="".join(f'<button type="button" data-k="{i}" aria-pressed="{"true" if x["no"] == "A-2" else "false"}">{E(x["title"])}</button>' for i, x in enumerate(sheets)), SHEETS="".join(f'<div class="sheet" data-about="{E(x["about"])}"{"" if x["no"] == "A-2" else " hidden"}>{x["svg"]}</div>' for x in sheets), THREE=(HERE / "three.min.js").read_text(encoding="utf-8"), JS=js)
    rows_ = cost.lines(h); done = sum(r[4] is not None for r in rows_); cur = E(s.COSTS.get("currency", "")); sm = cost.total(rows_); ex = s.COSTS.get("extra", .1); part = None; body_ = ""
    for r in rows_:
        if r[0] != part: part = r[0]; body_ += f'<tr class="part"><th colspan="4">{E(part)}</th></tr>'
        body_ += f"<tr><th>{E(r[1])}{f'<small>{E(r[5])}</small>' if r[5] else ''}</th><td>{r[2]:,g}{'' if r[3] == 'each' else ' ' + r[3]}</td><td>{'' if r[4] is None else f'{r[4]:,.2f}'}</td><td>{'Not priced' if r[4] is None else f'{r[2] * r[4]:,.0f}'}</td></tr>"
    lead = f"{cur} {sm * (1 + ex):,.0f} for the {'whole list' if done == len(rows_) else f'{done} of {len(rows_)} lines priced so far'}, with {ex:.0%} added for surprises." if done else "This counts everything the house needs. No prices have been looked up yet."
    fill.update(COSTLEAD=lead, COSTS=body_, COSTFILE=base64.b64encode(("\ufeff" + cost.sheet(h, rows_)).encode()).decode())
    page = (HERE / "page.html").read_text(encoding="utf-8")
    for k, v in fill.items(): page = page.replace("{{" + k + "}}", v)
    return page

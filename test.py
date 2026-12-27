"""Breaks the sample house in known ways and makes sure the kit notices. Run: python test.py"""
import copy, math
from kit import cost, page, plan, sheets
from pathlib import Path

base = plan.load(Path(__file__).parent / "house.py")

def fails(change):
    s = copy.deepcopy(base); change(s)
    try: h = plan.solve(s); res = plan.checks(h); page.build(h, res, sheets.draw(h))
    except plan.PlanError as e: return ["STOP " + str(e)]
    return [r[2] for r in res if not r[1]]

def swap(s, name, old, new): l = getattr(s, name); l[l.index(old)] = new
def find(s, name, f): return next(x for x in getattr(s, name) if f(x))

assert fails(lambda s: None) == [], fails(lambda s: None)
CASES = [
    ("rooms overlap", lambda s: s.ROOMS.append(("Spare", "store", (40, 40, 60, 50))), "overlap"),
    ("house in two pieces", lambda s: s.ROOMS.append(("Shed", "store", (80, 90, 88, 98))), "two pieces"),
    ("a room with no door", lambda s: s.DOORS.remove(find(s, "DOORS", lambda d: d[0] == "Bedroom 2")), "walk to Bedroom 2"),
    ("a door in thin air", lambda s: s.DOORS.append(("Living", "outside", (40, 45), 3, "door")), "no wall"),
    ("a window on an inside wall", lambda s: s.WINDOWS.append(("Bedroom 2", (20, 66), 3, 3, 4)), "outside wall of Bedroom 2"),
    ("a dark bedroom", lambda s: s.WINDOWS.remove(find(s, "WINDOWS", lambda w: w[0] == "Bedroom 3")), "Bedroom 3 has daylight"),
    ("furniture in a wall", lambda s: s.THINGS.append(("sofa", (48, 46, 53, 49), "back")), "clear of the walls"),
    ("furniture in a doorway", lambda s: s.THINGS.append(("shelves", (30.5, 87.8, 31.5, 90.2), "left")), "does not block"),
    ("too close to the street", lambda s: s.RULES.update(front=35), "from the street"),
    ("too much of the land", lambda s: s.RULES.update(cover=.2), "of the land"),
    ("one bedroom short", lambda s: s.BRIEF.update(bedrooms=4), "4 bedrooms"),
    ("a tree on the drive", lambda s: s.SITE["trees"].append(("palm", 60, 20)), "off the paving"),
    ("the heater behind a door", lambda s: s.SERVICES.update(heater=(57.8, 61)), "in the way of the water heater"),
    ("no parking", lambda s: s.BRIEF.update(cars=3), "Parking for 3"),
    ("septic tank by the house", lambda s: s.SERVICES.update(waste=(74, 50)), "septic tank is clear"),
    ("shelves across the hall", lambda s: s.THINGS.append(("shelves", (26.4, 76, 29.6, 77.2), "front")), "walk from the front door into"),
    ("a fridge that cannot open", lambda s: s.THINGS.append(("shelves", (43.6, 63, 46.4, 64.6), "back")), "stand at the fridge"),
    ("a chair facing away", lambda s: s.THINGS.append(("chair", (40.8, 38, 43.4, 40.1), "back")), "its back to the table"),
    ("a price for nothing", lambda s: s.COSTS.update(prices={"Moat": 5}), "not in the cost list"),
]
for name, change, want in CASES:
    got = fails(change); assert any(want in g for g in got), f"{name}: expected '{want}', got {got}"
for roof in ("gable", "flat"): assert fails(lambda s: s.LOOK.update(roof=roof)) == []
def metric(s): s.UNITS = "m"; s.SERVICES["system"] = "230"; s.RULES = dict(cover=None, front=None, side=None, back=None, height=None, source=None, link=None); s.SITE = dict(drive=s.SITE["drive"]); s.LOOK["walls"] = "#e8c9a0"
assert fails(metric) == [], fails(metric)
def bare(s): s.DOORS, s.WINDOWS, s.THINGS = [], [], []
assert fails(bare)      # the first step in AGENTS.md: rooms only. It must draw, and must not pass
# sockets stay out of the glass
s = copy.deepcopy(base); s.WINDOWS.append(("Laundry", (58, 68), 3, 3, 4)); h = plan.solve(s)
assert not [q for q in h.dev["Laundry"] if q[0] == "gfci" and 56.4 < q[1] < 59.6 and q[2] > 67]
# a hip roof rises half its short side times the slope
h = plan.solve(base); assert abs(h.top - (h.eave_z + base.LOOK["slope"] * max(min(r[2] - r[0], r[3] - r[1]) / 2 for r in h.rects))) < 1e-6
# the roof pieces cover the roof exactly once, every edge of a hip roof has a gutter, and only the two low edges of a plain gable do
for roof in ("hip", "gable", "flat"):
    s = copy.deepcopy(base); s.LOOK["roof"] = roof; h = plan.solve(s); assert abs(sum(g.area for g, *_ in h.faces) - h.outline.area) < 2, roof
    assert roof == "gable" or abs(sum(r[3] - r[2] for r in h.gutter) - h.outline.length) < 1, roof
# prices add up, unpriced lines add nothing, and the spreadsheet holds live sums
s = copy.deepcopy(base); s.COSTS = dict(currency="USD", extra=.1, prices={"Fridge": 900, "Toilet": (150, "=a shop")}); h = plan.solve(s); rows = cost.lines(h); f = cost.sheet(h, rows)
assert cost.total(rows) == 1200 and "=SUM(F2:F" in f and "'=a shop" in f and page.build(h, plan.checks(h), sheets.draw(h))
print(f"All good: the sample passes and {len(CASES)} broken houses were caught.")

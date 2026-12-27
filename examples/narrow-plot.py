"""THE HOUSE. This is the only file you change to design a different one. Then run: python build.py

Feet, in lot positions: (0, 0) is the front-left corner of the land as you stand in the street.
x runs to the right along the street, y runs away from the street towards the back.
Room edges are the MIDDLE of the walls. Everything is square to the axes. One storey.
This sample house, its land and its rules are invented."""

NAME = "Verandah house"
PLACE = "Sample plot in Accra, Ghana, 15 m x 30 m"
ABOUT = "A small one-storey brick home with two bedrooms, two bathrooms, an open living room and kitchen, a front verandah and parking for one car."
UNITS = "m"                 # "ft" or "m": what people read. The numbers in this file are always feet.
LATITUDE = 5.6                # degrees from the equator, south is negative. It sets how high the sun climbs in the walk-through
NORTH = 90                    # which way the BACK of the land faces, in degrees clockwise from north. 0 = back faces north, 90 = east

LOT = (49.21, 98.43)              # width along the street, depth
CEILING = 10
BRIEF = dict(bedrooms=2, bathrooms=2, cars=1)

# Local rules. Use None for anything you have not looked up: the page then says so. Never guess.
RULES = dict(cover=None, front=None, side=None, back=None, height=None, source=None, link=None)

# name, kind, one or more rectangles (x0, y0, x1, y1)
# indoors: living dining kitchen bedroom study bath hall closet laundry store garage     roofed but open: porch
ROOMS = [
    ("Living", "living", (7, 29, 26, 47)),
    ("Kitchen", "kitchen", (26, 29, 41, 47)),
    ("Hall", "hall", (22, 47, 27, 59), (27, 47, 34, 51)),
    ("Store", "store", (27, 51, 34, 55)),
    ("Guest bathroom", "bath", (34, 47, 41, 55)),
    ("En-suite", "bath", (7, 47, 16, 55)),
    ("Closet", "closet", (16, 47, 22, 55)),
    ("Main bedroom", "bedroom", (7, 55, 22, 70)),
    ("Bedroom 2", "bedroom", (27, 55, 41, 70)),
    ("Laundry", "laundry", (22, 59, 27, 70)),
    ("Verandah", "porch", (7, 22, 41, 29)),
]
OPEN = [("Living", "Kitchen"), ("Living", "Hall")]      # neighbours with no wall between them

# room it opens into, other side ("outside" or a room), middle of the opening, width, type
# types: front, door, open (no leaf), slide (glass), garage
DOORS = [
    ("Living", "outside", (22, 29), 3.5, "front"),
    ("Main bedroom", "Hall", (22, 57), 2.8, "door"),
    ("Bedroom 2", "Hall", (27, 57), 2.8, "door"),
    ("Guest bathroom", "Hall", (34, 49), 2.8, "door"),
    ("Store", "Hall", (30.5, 51), 2.8, "door"),
    ("Laundry", "Hall", (24.5, 59), 2.8, "door"),
    ("Laundry", "outside", (24.5, 70), 2.8, "door"),
    ("En-suite", "Main bedroom", (12, 55), 2.8, "door"),
    ("Closet", "Main bedroom", (18, 55), 2.8, "open"),
]
# room, middle of the window, width, height of the sill, height of the window
WINDOWS = [
    ("Living", (13, 29), 8, 2, 5.5), ("Living", (7, 44), 4, 2, 5.5),
    ("Kitchen", (33, 29), 7, 3.8, 3.7), ("Kitchen", (41, 36.2), 4, 3.7, 3),
    ("En-suite", (7, 51), 2.5, 5, 2.5), ("Guest bathroom", (41, 53), 2.5, 5, 2.5),
    ("Main bedroom", (14.5, 70), 7, 2, 5.5), ("Main bedroom", (7, 68), 3, 2, 5.5),
    ("Bedroom 2", (34, 70), 7, 2, 5.5), ("Bedroom 2", (41, 67.5), 3, 2, 5.5),
]

# kind, rectangle, the side its back is against (front, back, left, right)
# bed sofa chair table desk wardrobe shelves tv counter island hob sink dishwasher fridge washer dryer wc basin shower bath car lounger
THINGS = [
    ("tv", (7.4, 36, 8.7, 40.5), "left"), ("table", (11, 36.5, 13.2, 40), "left"), ("sofa", (15.5, 35, 18.5, 42), "right"),
    ("table", (27.5, 32, 33.5, 35.2), "front"),
    ("counter", (38.7, 32, 40.6, 43.5), "right"), ("sink", (38.8, 35, 40.6, 37.4), "right"), ("hob", (38.6, 39.6, 40.6, 42), "right"),
    ("fridge", (38.2, 44.2, 40.6, 46.6), "right"), ("island", (32.5, 38, 35, 43.5), "right"),
    ("shelves", (27.4, 51.4, 28.7, 54.6), "left"),
    ("basin", (37.4, 47.3, 40.4, 49.1), "front"), ("wc", (38.8, 52.4, 40.4, 54.7), "back"), ("shower", (34.4, 51.6, 38, 54.7), "back"),
    ("basin", (12.4, 47.3, 15.4, 49.1), "front"), ("wc", (7.4, 48, 9.7, 49.6), "left"), ("shower", (7.4, 51.6, 10.4, 54.7), "back"),
    ("wardrobe", (19.7, 47.3, 21.7, 52.3), "right"),
    ("bed", (7.4, 60, 14.1, 65), "left"), ("bed", (33.9, 60, 40.6, 65), "right"), ("wardrobe", (33, 55.3, 39, 57.3), "front"),
    ("washer", (22.4, 63.5, 24.8, 65.9), "left"),
    ("car", (30.8, 3, 37.2, 18.5), "back"),
    ("table", (10, 23.5, 14, 26.5), "back"), ("chair", (7.6, 23.5, 9.8, 26.5), "left"), ("chair", (14.2, 23.5, 16.4, 26.5), "right"),
]

LOOK = dict(
    walls="brick",           # white, stone, brick, timber, concrete or any "#rrggbb"
    accent="timber",         # the same choices, for the panels beside the front door
    roof="gable",              # hip, gable or flat
    roof_colour="#3c4044", slope=.42, eave=2.5,        # slope = rise over run
    frames="#2b2a28", door="#8a5a33")

SITE = dict(
    drive=[(28, 0, 40, 22)], paths=[(20, 0, 24, 22), (22.5, 70, 26.5, 78)], paving=[],
    pool=None, beds=[(7, 19, 19, 21.5), (1, 24, 4, 44)],
    trees=[("palm", 3, 4), ("tree", 8, 90), ("tree", 24, 92)],
    fence=6, gates=[(20, 24), (28, 40)])             # fence height round the land, None for no fence; gates are gaps along the street

# where services meet the land and the house
SERVICES = dict(
    water=(3, 0), heater=(26.1, 64),              # water meter; hot water heater, where every tap's own pipe starts
    waste=(43, 90), waste_kind="Septic tank",       # where the drains end: "Sewer" or "Septic tank"
    power=(46, 0), board=(33.4, 53),                 # electricity meter; breaker board
    system="230",                                # "120/240" (Americas) or "230" (most other places)
    aircon=True, car_charger=False)

# What things cost. The kit counts the quantities; you or your AI find the prices. Leave a line out until it has a real price.
# "Item name as in the cost list": price each, or (price each, "where it came from"). Prices are per the unit in the list.
COSTS = dict(currency="GHS", extra=.10, prices={})

# plain sentences for the page: what the owner still has to decide or confirm
TO_CONFIRM = [
    "Accra planning rules (how much of the plot you may cover, distances from the boundaries, height) were not found. Ask the Municipal Assembly's planning office.",
    "Septic tank assumed. Check whether your street has a sewer, and where the water and electricity really come in.",
    "The plot is assumed flat and exactly 15 m x 30 m. Have it surveyed.",
]

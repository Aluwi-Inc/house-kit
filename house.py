"""THE HOUSE. This is the only file you change to design a different one. Then run: python build.py

Feet, in lot positions: (0, 0) is the front-left corner of the land as you stand in the street.
x runs to the right along the street, y runs away from the street towards the back.
Room edges are the MIDDLE of the walls. Everything is square to the axes. One storey.
This sample house, its land and its rules are invented."""

NAME = "Courtyard house"
PLACE = "Sample plot, not a real address"
ABOUT = "A one-storey L-shaped home wrapped around a covered terrace and a pool. Three bedrooms, a study and a garage."
UNITS = "ft"                 # "ft" or "m": what people read. The numbers in this file are always feet.
LATITUDE = 35                # degrees from the equator, south is negative. It sets how high the sun climbs in the walk-through
NORTH = 0                    # which way the BACK of the land faces, in degrees clockwise from north. 0 = back faces north, 90 = east

LOT = (90, 120)              # width along the street, depth. Exact, so 15 m is 49.21; keep the rooms on whole feet
CEILING = 9
BRIEF = dict(bedrooms=3, bathrooms=2, cars=1)       # what the owner asked for. cars counts garage spaces and any "car" standing outside

# Local rules. Use None for anything you have not looked up: the page then says so. Never guess.
RULES = dict(cover=.40, front=20, side=6, back=15, height=30, source="Invented numbers for the sample. Look up the real ones.", link=None)

# name, kind, one or more rectangles (x0, y0, x1, y1)
# indoors: living dining kitchen bedroom study bath hall closet laundry store garage     roofed but open: porch
ROOMS = [
    ("Entry", "hall", (24, 36, 30, 46)),
    ("Study", "study", (14, 36, 24, 46)),
    ("Living", "living", (30, 36, 50, 54)),
    ("Kitchen", "kitchen", (30, 54, 50, 68)),
    ("Laundry", "laundry", (50, 60, 60, 68)),
    ("Garage", "garage", (50, 36, 70, 60)),
    ("Hall", "hall", (26, 46, 30, 78)),
    ("Bathroom", "bath", (14, 46, 26, 54)),
    ("Bedroom 2", "bedroom", (14, 54, 26, 66)),
    ("Bedroom 3", "bedroom", (14, 66, 26, 78)),
    ("Main bedroom", "bedroom", (14, 78, 30, 92)),
    ("En-suite", "bath", (30, 78, 40, 86)),
    ("Closet", "closet", (30, 86, 40, 92)),
    ("Front porch", "porch", (22, 30, 38, 36)),
    ("Terrace", "porch", (30, 68, 50, 78)),
]
OPEN = [("Entry", "Living"), ("Entry", "Hall"), ("Living", "Kitchen")]      # neighbours with no wall between them

# room it opens into, other side ("outside" or a room), middle of the opening, width, type
# types: front, door, open (no leaf), slide (glass), garage
DOORS = [
    ("Entry", "outside", (27, 36), 3.5, "front"),
    ("Study", "Entry", (24, 43.5), 2.8, "door"),
    ("Bathroom", "Hall", (26, 48.5), 2.8, "door"),
    ("Bedroom 2", "Hall", (26, 63.5), 2.8, "door"),
    ("Bedroom 3", "Hall", (26, 75.5), 2.8, "door"),
    ("Main bedroom", "Hall", (28, 78), 2.8, "door"),
    ("En-suite", "Main bedroom", (30, 80.2), 2.8, "door"),
    ("Closet", "Main bedroom", (30, 89), 2.8, "open"),
    ("Kitchen", "Terrace", (37, 68), 12, "slide"),
    ("Laundry", "Kitchen", (50, 65.8), 2.8, "door"),
    ("Garage", "Laundry", (57.8, 60), 2.8, "door"),
    ("Hall", "Terrace", (30, 73), 5, "slide"),
    ("Garage", "outside", (60, 36), 16, "garage"),
]
# room, middle of the window, width, height of the sill, height of the window
WINDOWS = [
    ("Study", (19, 36), 6, 2, 5.5), ("Living", (43.8, 36), 9, 1, 6.5),
    ("Bathroom", (14, 50), 3, 5, 2.5), ("Bedroom 2", (14, 60), 6, 2, 5.5), ("Bedroom 3", (14, 72), 6, 2, 5.5),
    ("Main bedroom", (22, 92), 9, 1, 6.5), ("Main bedroom", (14, 85), 4, 2, 5.5), ("En-suite", (40, 82), 3, 5, 2.5),
    ("Laundry", (60, 64), 3, 4, 3), ("Garage", (70, 50), 5, 5, 2.5),
]

# kind, rectangle, the side its back is against (front, back, left, right)
# bed sofa chair table desk wardrobe shelves tv counter island hob sink dishwasher fridge washer dryer wc basin shower bath car lounger
THINGS = [
    ("desk", (15, 36.8, 21, 39), "front"), ("shelves", (14.6, 41.5, 15.8, 45.5), "left"),
    ("sofa", (38, 44, 46, 47.2), "back"), ("table", (40, 40.3, 44.5, 42.6), "back"), ("tv", (46.5, 36.6, 49.6, 37.9), "front"), ("chair", (32, 38, 35, 41), "left"),
    ("table", (33, 50, 40, 53.4), "back"),
    ("counter", (47.6, 54.6, 49.7, 63.6), "right"), ("sink", (47.8, 56, 49.6, 58.4), "right"), ("dishwasher", (47.7, 58.7, 49.7, 60.7), "right"), ("hob", (47.7, 61, 49.7, 63.4), "right"),
    ("fridge", (43.6, 65.2, 46.4, 67.6), "back"), ("island", (36, 58, 43.5, 61.2), "back"),
    ("washer", (54.2, 65.2, 56.7, 67.6), "back"), ("dryer", (56.9, 65.2, 59.4, 67.6), "back"),
    ("basin", (17, 46.3, 21, 48.1), "front"), ("wc", (14.6, 49.2, 16.9, 50.8), "left"), ("bath", (15, 51.2, 20.5, 53.7), "back"),
    ("bed", (15.5, 54.4, 20.5, 61.2), "front"), ("wardrobe", (16, 63.6, 22, 65.7), "back"),
    ("bed", (15.5, 66.4, 20.5, 73.2), "front"), ("wardrobe", (16, 75.6, 22, 77.7), "back"),
    ("bed", (14.6, 82, 21.4, 88.3), "left"), ("chair", (23, 88.4, 25.8, 91.2), "back"),
    ("basin", (33.5, 78.4, 37, 80.2), "front"), ("wc", (37.2, 81.5, 39.5, 83.1), "right"), ("shower", (30.5, 82.6, 34.5, 85.7), "back"),
    ("wardrobe", (33, 89.7, 39.4, 91.6), "back"),
    ("car", (54, 39, 60.4, 54.5), "back"),
    ("table", (36, 71.5, 43, 75), "back"), ("lounger", (53, 71, 55.4, 77), "back"), ("lounger", (57, 71, 59.4, 77), "back"),
]

LOOK = dict(
    walls="white",           # white, stone, brick, timber, concrete or any "#rrggbb"
    accent="timber",         # the same choices, for the panels beside the front door
    roof="hip",              # hip, gable or flat
    roof_colour="#8b4a35", slope=.42, eave=2,        # slope = rise over run
    frames="#2b2a28", door="#1f5a57")

SITE = dict(
    drive=[(51, 0, 69, 36)], paths=[(25, 0, 29, 30)], paving=[(50, 68, 66, 78)],
    pool=(46, 81, 66, 93), beds=[(14, 31.5, 21.5, 35), (39, 31.5, 49.5, 35)],
    trees=[("palm", 8, 24), ("palm", 76, 76), ("tree", 76, 20), ("tree", 12, 106), ("palm", 44, 100), ("tree", 82, 112)],
    fence=4, gates=[(25, 29), (51, 69)])             # fence height round the land, None for no fence; gates are gaps along the street

# where services meet the land and the house
SERVICES = dict(
    water=(82, 0), heater=(68.6, 58.6),              # water meter; hot water heater, where every tap's own pipe starts
    waste=(82, 100), waste_kind="Septic tank",       # where the drains end: "Sewer" or "Septic tank"
    power=(74, 0), board=(69.4, 54),                 # electricity meter; breaker board
    system="120/240",                                # "120/240" (Americas) or "230" (most other places)
    aircon=True, car_charger=True)

# What things cost. The kit counts the quantities; you or your AI find the prices. Leave a line out until it has a real price.
# "Item name as in the cost list": price each, or (price each, "where it came from"). Prices are per the unit in the list.
COSTS = dict(currency="USD", extra=.10, prices={})

# plain sentences for the page: what the owner still has to decide or confirm
TO_CONFIRM = [
    "The land, rules and address are invented, so none of this can be built as it stands.",
    "A pool usually needs its own safety fence. Check the local rule.",
]

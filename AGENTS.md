# House Kit: instructions for the AI

You are helping someone design their own house. They are probably not a developer. Talk in plain words, keep code out of your messages, and give them something to look at early.

`house.py` describes one house. `python build.py` turns it into `out/index.html`: a 3D model you can walk through, with rooms, pipes, wiring and rain, eleven drawings, a cost list, and a list of checks. **Change only `house.py`.** Everything in `kit/` works itself out from it.

## 1. Ask first, in one message

Ask only for what they have not already told you. Offer a sensible default for each, so they can answer "you choose".

1. The land: width along the street, depth, and which way the back faces. Is there a slope?
2. Which country and town, for the local rules and the electrics.
3. Bedrooms, bathrooms, parking, and any other rooms.
4. The feeling: a photo, a style, or three words. Wall and roof material and colour.
5. What they must have (pool, big kitchen, office) and what they do not want.
6. Feet or metres.

If they only gave you an idea ("a small beach house"), choose the rest, build it, and tell them what you assumed.

**Tell them now if they want something the kit cannot do:** more than one storey, basements, curved or angled walls, or sloping land. Offer the nearest thing it can do. Do not fake it.

## 2. Look up the local rules

Search for the planning rules of their town: how much of the land a house may cover, distance from the street, sides and back, and height. Put the numbers in `RULES` with `source` and `link`. If you cannot find one, set it to `None`: the page will say it was not looked up. **Never invent a rule or use the sample's numbers.** Set `SERVICES["system"]` to match the country's mains voltage, and `LATITUDE` so the sun in the walk-through is right.

## 3. Set up

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
.venv/bin/python build.py
```

Needs Python 3.10 or newer. Build the sample once, so you know the setup works.

## 4. Write house.py

Keep every name in the file; the comments beside each one say what it takes. Replace all the sample's values, including `NAME`, `PLACE`, `ABOUT`, `RULES`, `COSTS` and `TO_CONFIRM`.

Work in this order and run `build.py` after each step. Do not write the whole file and hope.

1. **`LOT`, `ROOMS`, `OPEN`.** Draw rectangles on a grid of whole feet. Room edges are the middle of the walls, so neighbours share the same number. Leave no gaps: a gap between rooms becomes an outside wall. `LOT` can be exact, but keep rooms on whole feet. For this step set `DOORS`, `WINDOWS` and `THINGS` to `[]`.
2. **`DOORS` and `WINDOWS`.** Give the middle of the opening, on a room edge. Doors choose their own swing.
3. **`THINGS`.** The last word is the side the back is against. Put the sink, hob and dishwasher on top of a `counter`.
4. **`SITE`, `SERVICES`, `LOOK`.** The water heater and breaker board go on a wall in a garage, laundry, store, closet, hall or kitchen.

Metres to feet: multiply by 3.281. Parking in the open: put a `car` on the `drive`.

### Sizes that work (feet, wall middle to wall middle)

| | Good | Smallest |
|---|---|---|
| Main bedroom | 14 x 14 | 12 x 11 |
| Bedroom | 12 x 12 | 10 x 10 |
| Bathroom | 9 x 8 | 8 x 6 |
| Living | 18 x 16 | 14 x 12 |
| Kitchen | 14 x 12 | 11 x 10 |
| Hall | 4 to 5 wide | 3.6 wide |
| Garage, one car / two | 14 x 22 / 22 x 22 | 12 x 20 / 20 x 20 |

Things, width x depth: queen bed 5 x 6.7, king 6.3 x 6.7, single 3.3 x 6.4, sofa 7 x 3, table for six 6 x 3.2, desk 5 x 2.2, wardrobe 6 x 2, counter 2 deep, sink 2.4 x 1.8, hob 2.4 x 2, fridge 2.8 x 2.4, washer 2.4 x 2.4, wc 1.6 x 2.3 deep, basin 3 x 1.8, shower 3.5 x 3, bath 5.5 x 2.5, car 6.2 x 15.5, front door 3.5, inside door 2.8, garage door 9 or 16.

### What makes a good plan

- The front door opens into an entry or living room, not a bedroom.
- Every bedroom has an outside wall and is reached without crossing another bedroom.
- Bathrooms, kitchen and laundry sit near each other, so pipes are short. Give each bathroom an outside wall for a high window; if it cannot have one, tell the owner it needs a fan.
- Bedrooms away from the garage and the street if you can.
- Big glass towards the view or garden. In hot places, use porches and deep eaves on the sunny sides.
- Halls short. If a hall is over a tenth of the house, try again.
- Leave room to use things, not only to fit them: 2 ft or more in front of a fridge, wardrobe, toilet and basin, and a clear way past the furniture. The checks look for this.
- Chairs face the table or the view, never the other way.
- Few outside lights. A row of bulbs looks like a runway.
- Wood outside goes in a few chosen places, such as beside the front door. Not in every gap.
- A simple outline costs less and has fewer roof valleys to leak.

## 5. Make every check pass

`build.py` prints each failure with the numbers behind it. Fix `house.py` until it says all passed.

- `STOP` means it could not draw the house at all; the message says why.
- `Plan` failures are mistakes in the plan. Fix them all.
- `Asked for` and `Local rules` failures may be a real conflict, such as too many rooms for the land. Tell the owner and offer choices. Never change `BRIEF` or `RULES` just to make them pass.
- Never edit `kit/` to silence a check.

## 6. Look at it

Checks cannot tell you if it is a nice house. Run `.venv/bin/python shots.py` and open every picture in `out/shots/`: the views of the model, every room at eye level (`walk-...`) and the drawings. No Chrome? Open `out/index.html` yourself, or ask the owner to. Look for:

- `rooms`: can you walk from the front door to every room without squeezing past furniture? Is any room mostly empty or odd in shape?
- `walk-...`: would you like to stand there? Does a chair face the wrong way, or a door hide something?
- `street` and `garden`: is the front door easy to find? These look in from the front right and back right, so keep trees out of those two corners.
- the drawings: is anything covered, squashed or off the page?
- `above`: is the roof simple?

Fix what you find, then build again.

## 7. Prices, if they want them

The kit counts the quantities. You find the prices.

1. Run `build.py`, then read `out/cost.csv`. The names there are the names to use.
2. For each line, search for a real price near them: a shop, an importer, a builder's rate or a government list. If things are imported, add freight, duty and sales tax. Compare a few and tell them where the cheapest good one is.
3. Put it in `COSTS["prices"]` as `"Item": (price each, "shop or page, month and year")`, in the unit the list shows, and set `currency`.
4. **Never guess a price or fill a gap to make the list look finished.** Leave the line out: the page says "Not priced" and how many lines have a price.
5. Say it is a rough figure until a builder has quoted.

## 8. Room designs, if they want them

`shots.py` saves every room at eye level, or they can tap **Walk inside**, stand in a room, **Save a photo** and **Copy a design request**. An AI that makes pictures can turn the two into design ideas. When they pick one, fit what makes sense into `THINGS` and `LOOK` at real sizes. A picture often shows more furniture than the room holds, so say what you left out.

## 9. Hand it over

Give them `out/index.html`. It is one file that opens in any browser and can be emailed or put on any web host. In your message:

- what you made, in two sentences, and what to try first (tap **Walk inside**, then **Rain**);
- what you assumed;
- what you could not find out, such as a missing local rule;
- **that it is a concept.** An architect, an engineer, a plumber and an electrician must check it before anyone applies for permission or builds. Never call it approved, safe or ready to build.

Then ask what they would like to change, and go round again.

## Changing the kit itself

Only if the owner asks for something `house.py` cannot say, such as a new kind of furniture. `kit/plan.py` works out the house and holds the checks, `kit/sheets.py` the drawings, `kit/cost.py` the cost list, `kit/view.js` the 3D, `kit/page.html` the page. Add a check for anything new, and run `.venv/bin/python test.py` afterwards.

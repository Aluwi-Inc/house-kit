# House Kit

**Describe a house to your AI. Get a 3D model you can walk around, a set of drawings, and a list of what is wrong with the plan.**

![The sample house from the street](docs/street.jpg)

| Take the roof off | See every pipe |
|---|---|
| ![Rooms](docs/rooms.jpg) | ![Water](docs/water.jpg) |
| **Follow every wire** | **Watch the rain run off** |
| ![Wiring](docs/power.jpg) | ![Rain](docs/rain.jpg) |
| **Walk through it** | **See it in the evening** |
| ![Walking in the living room](docs/walk.jpg) | ![The kitchen at night](docs/evening.jpg) |

## Make yours

You need an AI that can run files on a computer, such as Claude Code, Codex or Cursor. It has been tested with Claude Code so far. Paste this in, with your own idea at the end:

```
Get https://github.com/Aluwi-Inc/house-kit and follow its AGENTS.md to design my house.
My idea: 3 bedrooms and a pool on 60 x 120 ft of land in ...
```

It asks a few questions, looks up your local planning rules, and gives you one web page to open or send.

## It works for very different houses

This one was designed by an AI that had only this repo and one paragraph from its owner: a narrow plot in Accra, in metres, with an open kitchen and a verandah. It could not find the local planning rules, so the page says so. The file is [`examples/narrow-plot.py`](examples/narrow-plot.py).

![A brick house with a gable roof, designed from one paragraph](docs/narrow-plot.jpg)

## What you get

- **A 3D model**: outside by day and evening, rooms with the roof off, water and drains, wiring by circuit, and rain running down the real roof slopes.
- **A walk inside**: walls and furniture stop you, doors open as you come close, and a slider sets the time of day. Save a photo of any room and copy a ready-made request, then give both to an AI that makes pictures to get design ideas.
- **Eleven drawings**, ready to print on A3: land, floor plan, roof plan, four sides, doors and windows, water, drains, lights, power, breaker board and cost list.
- **A cost list**: everything the house needs, counted from the plan, in a spreadsheet you can download. Your AI looks up the prices and says where each one came from. Lines without a price say so.
- **More than 200 checks**: every room can be walked into without squeezing past furniture, there is space to stand at the fridge, doors open without hitting things, bedrooms have a way out, drains run downhill, and the house keeps to the local rules your AI found.

The whole house is one short file, [`house.py`](house.py). Change a number and the walls, roof, pipes, wires and drawings all follow.

## What it cannot do

One storey only. Straight walls and flat land only. No structure or foundations. It counts what the house needs but does not know any prices until your AI looks them up.

**This makes concepts, not building plans.** Pipe, cable and breaker sizes are first guesses. A registered architect, an engineer, a plumber and an electrician must check any design before you apply for permission or build. The sample house, its land and its rules are invented.

## Run it yourself

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py       # makes out/index.html
.venv/bin/python shots.py       # pictures of every view and drawing, needs Google Chrome
.venv/bin/python test.py        # checks the kit itself
```

Python 3.10 or newer. The finished page works without the internet.

## Licence

[MIT](LICENSE). The 3D runs on [three.js](https://threejs.org), also MIT ([licence](kit/three-LICENSE.txt)).

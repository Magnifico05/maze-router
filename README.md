# maze-router

A Lee maze router for a three-layer grid (CSCE 3304 Digital Design II, Project 2, Option 4).
It connects the pins of every net on M1, M2 and M3, keeps to the three design rules, and keeps
the total cost low: wirelength + VIA_COST × vias.

On the public cases it scores 50 / 50 with the course grader, and both full cases land exactly
on the reference cost (multi 130, bus 232).

## Run it

`run.py` uses only the Python standard library (Python 3.10 or later).

```
python run.py route bus.txt > bus.out         # route: the routes go to standard output
python run.py draw bus.txt bus.out > bus.svg  # draw: an SVG picture of the routes
python test_all.py HANDOUT                    # route and draw every public case into results/
```

`HANDOUT` is the folder that holds `grade.py` and `tests/`, for example `..\option4_maze\option4_maze`.

## How it works

* **Grid:** points are `(x, y, layer)`. M1 and M3 run east-west and M2 runs north-south, so every turn needs a via.
  Pins are on M1.
* **One branch (`route_branch`):** Lee's wave, which with a via cost is Dijkstra's algorithm. A heap finishes the
  cheapest point first; a wire step costs 1 and a via costs VIA_COST. Every point of the net's tree starts at label 0,
  so a new branch can leave the tree anywhere. The trace-back goes from the pin down the labels, trying neighbours in
  the order N, E, S, W, Up, Down, so the result is always the same.
* **Design rules (`legal_moves`):** the search only offers legal steps.
  * DR1, one net per point: other nets' points and pins are in the `blocked` set.
  * DR2, preferred direction: a layer only offers steps in its own direction.
  * DR3, via spacing: the 3 × 3 square around every via of another net is in `bad_vias`.
* **Multi-pin nets (`route_net`):** the net grows as a tree, one branch per pin, in file order. Pins that have not
  joined yet are blocked.
* **Many nets (`route_all`):** nets are routed in file order. If one fails, everything is ripped up and the failed net
  moves to the front. If an order comes back, it is shuffled with a fixed seed. It stops when every net is routed,
  or after 100 s.

## What else is implemented (`experiments/`)

* **Alternative 1, A\*:** the same search, but the heap is ordered by label + a guess of the remaining distance to the
  pin (Manhattan distance plus one via per layer above M1). It finds the same cost and labels far fewer points.
* **Alternative 2, PathFinder:** nets may share a point, but sharing gets more expensive every round, and every net is
  re-routed every round until nothing is shared.
* **Comparison:** Lee (ours), A\* and PathFinder on the public cases and on 45 generated inputs (hidden-style and
  growing grids), with cost and run time. Every result is checked with the course grader.
* **Report items:** the four items the handout asks for on `bus.txt`.
* **Unroutable proof:** a check that proves the inputs our router fails have no legal routing at all.
* **Interactive viewer:** shows the routers working step by step in the browser.

Run these from the `experiments` folder (Python standard library only):

```
cd experiments
python gen_cases.py                 # makes the extra inputs in cases/ (already committed)
python report_bus.py HANDOUT        # the four bus.txt report items -> results/report_bus.md
python compare.py HANDOUT           # Lee vs A* vs PathFinder -> results/compare.md  (~15 min)
python prove_unroutable.py HANDOUT  # which inputs can't be routed -> results/unroutable.md  (~5 min)
```

### The interactive viewer

```
cd experiments
python viewer_app.py HANDOUT
```

This starts a small local server and opens `http://127.0.0.1:8765/` in your browser (stop it with Ctrl+C).
The routing is done by the real router code; the page only shows it.

1. **Case:** pick a public case, a generated one, or **＋ New empty grid**. **✎ Edit** changes the grid size,
   via cost, pins (click on M1) and blocks (drag to paint).
2. **Method:** **Lee**, **A\***, **Lee vs A\* side by side** (branch by branch: the wave, then the trace-back),
   **PathFinder** (round by round, shared points marked), or **Compare all three** (final routing, cost and time).
3. **Controls:** Play/Pause (space), step (← →), Start/End (Home/End), the slider and the speed. The sidebar
   explains each step in one sentence.

## Results

| case | cost | reference | bound | rip-ups | time |
|---|---|---|---|---|---|
| open | 14 | 14 | exact | 0 | 0.07 s |
| block | 15 | 15 | exact | 0 | 0.10 s |
| tree | 20 | 20 | exact | 0 | 0.08 s |
| multi | 130 | 130 | 149.5 | 6 | 0.17 s |
| bus | 232 | 232 | 266.8 | 1 | 0.13 s |
| wall (hidden) | 188 | 188 | 216.2 | 18 | 0.26 s |
| dense (hidden) | 517 | 517 | 594.55 | 19 | 1.31 s |
| channel (hidden) | 290 | 290 | 333.5 | 12 | 0.59 s |

With the hidden tests released on December 6, the course grader passes all 10 checks (50 / 50), and every
full case lands exactly on the reference cost.

Measured on an AMD Ryzen 7 7435HS laptop (16 GB RAM, Windows 11, Python 3.13): the public cases with
`test_all.py`, the hidden ones with `run.py route`. The routes, pictures and grader report are in `results/`,
and the hidden cases in `results/hidden/`.

## Files

### Top level
| File | What it is or does |
|---|---|
| `run.py` | The router, and the only file the grader runs. `route` reads an input and prints every net's branches; `draw` turns an input and its routes into an SVG picture. |
| `test_all.py` | Routes and draws every public case, saves everything in `results/`, and runs the course grader on it. |
| `README.md` | This file. |
| `AI_USE.md` | Log of AI use, one entry per commit. |
| `slides.pdf` | The full deck (30 slides): the problem, the solution, the alternatives and the results. |
| `presentation.pdf` | The shorter deck for the in-class talk (5 minutes plus a live demo). |

### `results/` (written by `test_all.py`)
| File | What it is |
|---|---|
| `X.out` | The route output of `run.py route` for public case X (`open`, `block`, `tree`, `multi`, `bus`). |
| `X.svg` | The picture of that output, from `run.py draw`. |
| `summary.txt` | Cost, run time, rip-ups and the final net order for every public case. |
| `grade.txt` | The course grader's PASS/FAIL report. |
| `hidden/` | Route output (`.out`), picture (`.svg`) and `summary.txt` (cost, reference, time, rip-ups) for the three hidden cases. |

### `experiments/` (alternatives study; see `experiments/README.md` for how to run each one)
| File | What it is or does |
|---|---|
| `common.py` | Shared code. It imports `run.py` and adds a search that can run as Lee or as A\* and counts the grid points it labels, a switch to turn DR3 off, and the same rip-up loop as `run.py`. |
| `pathfinder.py` | Alternative 2, PathFinder (negotiated congestion): nets may share a point, but sharing costs more every round, until nothing is shared. Alternative 1, A\*, is `common.search(directed=True)`. |
| `gen_cases.py` | Writes the extra test inputs into `cases/`. |
| `report_bus.py` | The handout's four report items on `bus.txt`: the picture, the via-cost trade-off, what DR3 costs, and points labelled by Lee vs A\*. |
| `compare.py` | Runs Lee + rip-up, A\* + rip-up and PathFinder on the same inputs and checks every result with the grader. |
| `prove_unroutable.py` | Proves which inputs have no legal routing at all, so failing them is not the router's fault. |
| `viewer_app.py` | Starts a small local web server and opens the interactive viewer in the browser. The routing is done here, with the real router code. |
| `viewer_app.html` | The viewer page: watch Lee, A\* or PathFinder step by step on any case, or on a grid you draw yourself. |
| `cases/block_S.txt` | 12 × 9 grid, 5 nets, a block across the straight path (shaped like hidden case 1), 10 versions. |
| `cases/many_S.txt` | 20 × 14 grid, 13 nets, via cost 3 (shaped like hidden case 2), 10 versions. |
| `cases/wall_S.txt` | 22 × 12 grid, 8 nets, a wall with two gaps (shaped like hidden case 3), 10 versions. |
| `cases/scale_N_S.txt` | N × N grids for N = 10, 20, 30, 40, 60, to see how time grows with size. |
| `results/report_bus.md` | The four report items on `bus.txt`. |
| `results/bus_dr3_on.*`, `bus_dr3_off.*` | `bus.txt` routed with DR3 on and off (routes and pictures), used for the DR3 report item. |
| `results/compare.md` | Cost, run time and labelled points of every method on every input. |
| `results/compare_summary.md` | The same, totalled per group of inputs. |
| `results/unroutable.md` | Which inputs are impossible to route, and the pins that prove it. |

### `slides/` (builds the decks; needs python-pptx, matplotlib, Pillow and Chrome)
| File | What it is or does |
|---|---|
| `make_figures.py` | Makes every picture the slides use, into `fig/`: the route pictures as PNG, the DR3 close-ups, Lee vs A\* on one branch, the design-rule sketches and the unroutable example. |
| `build_slides.py` | Builds `slides.pptx` (full deck) and `presentation.pptx` (talk), reading the numbers from `results/` and `experiments/results/`. |
| `slides.pptx`, `presentation.pptx` | The editable decks; `slides.pdf` and `presentation.pdf` are exported from them. |
| `fig/` | The pictures made by `make_figures.py`. |

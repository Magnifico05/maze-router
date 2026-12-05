# Experiments

This folder holds the alternatives study and the report numbers. The grader never runs
anything here: `run.py` is the submitted router. Everything uses only the Python standard
library, and every result is checked as legal with the course grader (`grade.py`).

`HANDOUT` below is the folder that holds `grade.py` and `tests/`, for example
`..\..\option4_maze\option4_maze`. Run every command from this `experiments` folder.

| File | What it is |
|---|---|
| `common.py` | Shared code. It imports `../run.py`, and adds `search()` (Lee or A*, and it counts labelled points), DR3 on/off, and the same rip-up loop as `run.py`. |
| `pathfinder.py` | Alternative 2: PathFinder negotiated-congestion routing (McMurchie & Ebeling, 1995). |
| `gen_cases.py` | Writes the extra inputs into `cases/`: hidden-style cases and scaling cases. |
| `report_bus.py` | The handout's four report items on `bus.txt`. |
| `compare.py` | Lee + rip-up (ours), A* + rip-up and PathFinder on the same inputs. |
| `prove_unroutable.py` | Proves which inputs have no legal routing at all, so a failure there is not the router's fault. |
| `viewer_app.py` + `viewer_app.html` | Interactive step-by-step viewer: Lee vs A* branch by branch, or PathFinder round by round, on any case or on a grid you draw yourself. |

## How to run

```
python gen_cases.py                 # makes cases/ (already committed)
python report_bus.py HANDOUT        # -> results/report_bus.md, results/bus_dr3_on.svg, bus_dr3_off.svg
python compare.py HANDOUT           # -> results/compare.md, results/compare_summary.md  (~15 min)
python prove_unroutable.py HANDOUT  # -> results/unroutable.md  (~5 min)
python viewer_app.py HANDOUT        # opens the interactive viewer in your browser (Ctrl+C to stop)
```

### The viewer

`viewer_app.py` starts a small local web server (Python's built-in `http.server`) and opens
`http://127.0.0.1:8765/`. The page never routes anything by itself. It sends the problem to Python,
which uses the real router code (`../run.py`, plus `common.py` and `pathfinder.py`) and records every step.

* **Case:** a public case, a generated one from `cases/`, or **＋ New empty grid**. Use **✎ Edit** to change any case:
  grid size, via cost, the pins of each net (click on M1; the number shows the join order) and blocks
  (on one layer or all three; drag to paint).
* **Method:**
  * **Lee**, **A\*** or **Lee vs A\* side by side** go branch by branch. Every step shows which point gets finished and
    which neighbours it offers a label to (dashed orange). Waiting points have dashed outlines, and finished points are
    coloured by their label. Then comes the trace-back. The last entry in the branch list shows the final routing of all nets.
  * **PathFinder** shows every round. Shared points are marked with a red ✕ and DR3 conflicts with an orange ring,
    until nothing is shared.
  * **Compare all three** shows the final routing of each method, with its cost, run time and labelled points.
* **Sidebar:** a short description of the chosen method, one sentence on what just happened, the result,
  and a legend.
* **Controls:** Play/Pause (space), step (← →), Start/End (Home/End), the slider, and the speed.


## The alternatives

1. **A\*** (Hart, Nilsson & Raphael, 1968), in `common.search(directed=True)`. This is the same search and the same trace-back,
   but the heap is ordered by `label + h`. Here `h` is the Manhattan distance to the target plus one via for each layer above M1,
   which never overestimates the cost still needed. The search stops when the target leaves the heap. It gives the same cost
   but labels far fewer points.
2. **PathFinder** (McMurchie & Ebeling, 1995), in `pathfinder.py`. Nets may share a point, but sharing has a price that grows
   every round. A point that stays fought over gets a history cost. A via that breaks DR3 is priced the same way. Every round,
   every net is ripped up and routed again, until nothing is shared and no DR3 rule is broken. Blocks and other nets' pins stay
   hard rules.

## Inputs (`cases/`)

* `block_S`: 12 x 9 grid, 5 nets, a block across the straight path (like hidden case 1).
* `many_S`: 20 x 14 grid, 13 nets, via cost 3 (like hidden case 2).
* `wall_S`: 22 x 12 grid, 8 nets, a wall on all three layers with two 2-wide gaps (like hidden case 3).
* `scale_N_S`: N x N grid with N/2 nets, for N = 10, 20, 30, 40, 60. These show how time and labels grow.

The pins are random, so some inputs may have no legal routing at all. Each method gets 20 s per input.

### Unroutable inputs (`prove_unroutable.py`)

Pins are on M1, and M1 runs east-west only. So every group of pins in a row (between blocks, the edge and
other nets' pins) must leave the row through a via on its own stretch of M1. Different nets can't share M1
wire, and their vias must be at least 2 apart (DR3). The script searches every choice of via spots; if none
works, the input is **impossible** for any router. It found this for every input that our router fails:
block_8, many_0-3, many_7-9, wall_5-7 and scale_10_1. For example in `many_8`, N11's pin at (3,12) and
N12's pin at (4,12) are boxed in on M1, so both need a via on the pin itself, and those vias are too close.
On every input our router does route, the check finds no problem, as it should.

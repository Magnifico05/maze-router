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

## How to run

```
python gen_cases.py                 # makes cases/ (already committed)
python report_bus.py HANDOUT        # -> results/report_bus.md, results/bus_dr3_on.svg, bus_dr3_off.svg
python compare.py HANDOUT           # -> results/compare.md, results/compare_summary.md  (~15 min)
```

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

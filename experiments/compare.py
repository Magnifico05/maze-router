"""Compare the three routers on the same inputs.

  Lee + rip-up      the submitted method (run.py), Dijkstra labels every reachable point
  A* + rip-up       same rip-up loop, directed search (common.search with directed=True)
  PathFinder        negotiated congestion (pathfinder.py)

Inputs: multi.txt and bus.txt, plus everything in cases/ (run gen_cases.py first).
Every result is checked with the course grader; an illegal result counts as a failure.
Each router gets 20 s per input.

Usage:  python compare.py HANDOUT_FOLDER
Writes results/compare.md (one row per input) and results/compare_summary.md.
"""

import glob
import os
import sys
import time

import common
from pathfinder import pathfinder

RESULTS = os.path.join(common.HERE, "results")
METHODS = ["Lee + rip-up", "A* + rip-up", "PathFinder"]


def run_method(method, W, H, V, B, nets):
    """Returns (routes or None, labelled points or '-', extra info)."""
    if method == "PathFinder":
        routes, rounds = pathfinder(W, H, V, B, nets)
        return routes, "-", f"{rounds} rounds"
    routes, counts, rip_ups, _ = common.rip_up_router(W, H, V, B, nets, directed=(method == "A* + rip-up"))
    return routes, sum(c[2] for c in counts), f"{rip_ups} rip-ups"


def main():
    tests = common.setup(sys.argv[1])
    os.makedirs(RESULTS, exist_ok=True)
    files = [os.path.join(tests, "multi.txt"), os.path.join(tests, "bus.txt")]
    files += sorted(glob.glob(os.path.join(common.HERE, "cases", "*.txt")))

    rows = ["| input | grid | nets | method | routed | cost | labelled points | time (s) | notes |",
            "|---|---|---|---|---|---|---|---|---|"]
    stats = {m: {} for m in METHODS}          # method -> group -> [routed, tried, time, cost list]
    for path in files:
        name = os.path.basename(path)[:-4]
        group = name.split("_")[0] if "_" in name else "public"
        if group == "scale":
            group = "scale " + name.split("_")[1]
        W, H, V, B, nets = common.run.parse(path)
        for m in METHODS:
            start = time.time()
            routes, labelled, info = run_method(m, W, H, V, B, nets)
            seconds = time.time() - start
            msg = common.legal(path, nets, routes) if routes else "no route"
            ok = not msg
            cost = common.totals(routes, V)[2] if ok else "-"
            s = stats[m].setdefault(group, [0, 0, 0.0, []])
            s[0] += ok
            s[1] += 1
            s[2] += seconds
            if ok:
                s[3].append((name, cost))
            rows.append(f"| {name} | {W}x{H} | {len(nets)} | {m} | {'yes' if ok else 'NO'} | {cost} | "
                        f"{labelled if ok else '-'} | {seconds:.2f} | {info if ok else msg[:60]} |")
            print(rows[-1], flush=True)

    # Summary per group of inputs: how many routed, total time, and the cost on the
    # inputs that ALL three methods routed (so the costs are comparable).
    summary = ["| inputs | method | routed | total time (s) | cost on inputs all three routed |",
               "|---|---|---|---|---|"]
    for group in stats[METHODS[0]]:
        common_names = set.intersection(*({n for n, _ in stats[m][group][3]} for m in METHODS))
        for m in METHODS:
            routed, tried, seconds, costs = stats[m][group]
            total = sum(c for n, c in costs if n in common_names)
            summary.append(f"| {group} | {m} | {routed}/{tried} | {seconds:.1f} | {total} ({len(common_names)} inputs) |")
    with open(os.path.join(RESULTS, "compare.md"), "w") as f:
        f.write("\n".join(rows) + "\n")
    with open(os.path.join(RESULTS, "compare_summary.md"), "w") as f:
        f.write("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()

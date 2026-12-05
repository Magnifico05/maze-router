"""Prove that some inputs have NO legal routing, so no router could route them.

Usage:  python prove_unroutable.py HANDOUT      -> results/unroutable.md

The idea (a necessary condition, so "impossible" here is a proof):
  * Pins are on M1, and M1 wires run east-west only.  So a pin can only move along its
    own row on M1, and to reach anything in another row its net must go up a via.
  * Take one row.  Blocks, the grid edge and other nets' pins split it into stretches.
    A "group" is a run of pins of one net with no other net's pin between them.  Unless
    the group is the whole net, its M1 wire is a piece of the row, from the group to one
    via spot, and that via spot must not have a block above it on M2.
  * Groups of different nets can't share M1 wire, and their vias must be >= 2 apart (DR3).
If no choice of one via spot per group satisfies all of this, the input is unroutable.
If a choice exists, that proves nothing (the real routing has many more rules).

Groups only affect groups in the same or a neighbouring row that are close by, so they
are split into small independent clusters and each cluster is searched by backtracking.
"""

import glob
import os
import sys

import common

BUDGET = 5_000_000          # backtracking steps per cluster before giving up ("undecided")


def groups_of(W, H, blocks, nets):
    """Every group of pins that must leave its row through a via, with its possible via spots."""
    owner = {(x, y): name for name, pins in nets for x, y, _ in pins}
    size = {name: len(pins) for name, pins in nets}
    groups = []
    for y in range(H):
        x = 0
        while x < W:
            if (x, y, 1) in blocks:
                x += 1
                continue
            start = x                                   # a free stretch of M1: start .. x-1
            while x < W and (x, y, 1) not in blocks:
                x += 1
            pins = [(px, owner[(px, y)]) for px in range(start, x) if (px, y) in owner]
            i = 0
            while i < len(pins):
                j = i                                   # pins i..j are one group (same net)
                while j + 1 < len(pins) and pins[j + 1][1] == pins[i][1]:
                    j += 1
                name = pins[i][1]
                if j - i + 1 < size[name]:              # the net has pins elsewhere: needs a via
                    lo = pins[i - 1][0] + 1 if i > 0 else start           # up to the next other pin
                    hi = pins[j + 1][0] - 1 if j + 1 < len(pins) else x - 1
                    groups.append({"net": name, "y": y, "a": pins[i][0], "b": pins[j][0],
                                   "spots": [s for s in range(lo, hi + 1) if (s, y, 2) not in blocks]})
                i = j + 1
    return groups


def near(g, h):
    """Can these two groups get in each other's way at all?"""
    g_lo, g_hi = min([g["a"]] + g["spots"]), max([g["b"]] + g["spots"])
    h_lo, h_hi = min([h["a"]] + h["spots"]), max([h["b"]] + h["spots"])
    return abs(g["y"] - h["y"]) <= 1 and g_lo <= h_hi + 1 and h_lo <= g_hi + 1


def clusters(groups):
    out, seen = [], set()
    for i in range(len(groups)):
        if i in seen:
            continue
        seen.add(i)
        stack, part = [i], []
        while stack:
            k = stack.pop()
            part.append(groups[k])
            for j in range(len(groups)):
                if j not in seen and near(groups[k], groups[j]):
                    seen.add(j)
                    stack.append(j)
        out.append(part)
    return out


def fits(groups):
    """Backtracking: True if every group can get a via spot, False if not,
    None if it gave up after BUDGET steps."""
    groups = sorted(groups, key=lambda g: len(g["spots"]))      # tightest groups first
    chosen = []                                                 # (group, spot, wire lo, wire hi)
    steps = [0]

    def ok(g, s):
        lo, hi = min(g["a"], s), max(g["b"], s)
        for h, t, h_lo, h_hi in chosen:
            if h["net"] == g["net"]:
                continue
            if abs(s - t) <= 1 and abs(g["y"] - h["y"]) <= 1:       # DR3
                return False
            if g["y"] == h["y"] and lo <= h_hi and h_lo <= hi:       # M1 wires overlap
                return False
        return True

    def place(k):
        steps[0] += 1
        if steps[0] > BUDGET:
            raise TimeoutError
        if k == len(groups):
            return True
        g = groups[k]
        for s in g["spots"]:
            if ok(g, s):
                chosen.append((g, s, min(g["a"], s), max(g["b"], s)))
                if place(k + 1):
                    return True
                chosen.pop()
        return False

    try:
        return place(0)
    except TimeoutError:
        return None


def check(path):
    """Returns ("impossible", the cluster that can't fit), ("not ruled out", None)
    or ("undecided", None)."""
    W, H, V, blocks, nets = common.run.parse(path)
    undecided = False
    for part in sorted(clusters(groups_of(W, H, blocks, nets)), key=len):   # small ones first
        result = fits(part)
        if result is False:
            for g in list(part):                        # keep only the groups that really clash
                rest = [h for h in part if h is not g]
                if fits(rest) is False:
                    part = rest
            return "impossible", part
        if result is None:
            undecided = True
    return ("undecided" if undecided else "not ruled out"), None


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python prove_unroutable.py HANDOUT")
    tests = common.setup(sys.argv[1])
    paths = [os.path.join(tests, n + ".txt") for n in ("open", "block", "tree", "multi", "bus")]
    paths += sorted(glob.glob(os.path.join(common.HERE, "cases", "*.txt")))
    lines = ["# Which inputs can't be routed at all", "",
             "From `prove_unroutable.py`. **impossible** is a proof: the pins that must leave their row on M1",
             "can't all get a via spot without sharing M1 wire or breaking DR3. **not ruled out** proves nothing.", "",
             "| Input | Result | Why (the groups that can't all fit: net, pins in row y, possible via x) |", "|---|---|---|"]
    for path in paths:
        name = os.path.basename(path)[:-4]
        result, part = check(path)
        why = ""
        if part:
            why = "; ".join(f"{g['net']} x={g['a']}" + (f"-{g['b']}" if g["b"] != g["a"] else "") +
                            f" y={g['y']} via x {g['spots'][0]}..{g['spots'][-1]}" if g["spots"] else
                            f"{g['net']} x={g['a']} y={g['y']} no via spot" for g in part)
        print(f"{name:12s} {result}")
        lines.append(f"| {name} | {result} | {why} |")
    os.makedirs(os.path.join(common.HERE, "results"), exist_ok=True)
    with open(os.path.join(common.HERE, "results", "unroutable.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote results/unroutable.md")


if __name__ == "__main__":
    main()

"""Shared code for the experiments.

It imports the real router (../run.py) and adds two things run.py does not need:
  * search():  the same Lee/Dijkstra search as run.route_branch, but it can also run
               as A* (directed=True) and it reports how many grid points got a label;
  * flags to switch DR3 off, used to measure what DR3 costs.
"""

import contextlib
import heapq
import io
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import run                                              # the submitted router, ../run.py


def setup(handout):
    """Make the course grader importable; return the folder of the public test cases."""
    handout = os.path.abspath(handout)
    sys.path.insert(0, handout)
    return os.path.join(handout, "tests", "maze", "visible")


def search(tree, target, blocked, bad_vias, W, H, via_cost, directed=False):
    """One branch, like run.route_branch.  Returns (branch or None, labelled points).

    directed=False: Lee / Dijkstra, labels every point it can reach (what run.py does).
    directed=True:  A*.  The heap is ordered by label + h, where h is a lower bound on
                    the cost still needed: Manhattan distance to the target plus one via
                    per layer above M1 (the target is a pin, so it is on M1).  It stops
                    as soon as the target leaves the heap.
    """
    def h(p):
        if not directed:
            return 0
        return abs(p[0] - target[0]) + abs(p[1] - target[1]) + (p[2] - 1) * via_cost

    label = {p: 0 for p in tree}
    heap = [(h(p), 0, p) for p in tree]
    heapq.heapify(heap)
    while heap:
        f, d, p = heapq.heappop(heap)
        if d > label[p]:
            continue
        if directed and p == target:
            break
        for q, c in run.legal_moves(p, blocked, bad_vias, W, H, via_cost):
            if d + c < label.get(q, float("inf")):
                label[q] = d + c
                heapq.heappush(heap, (d + c + h(q), d + c, q))
    if target not in label:
        return None, len(label)
    # Same trace-back as run.py (first neighbour in N, E, S, W, Up, Down order).
    path, p = [target], target
    while label[p] != 0:
        for q, c in run.legal_moves(p, blocked, bad_vias, W, H, via_cost):
            if q in label and label[q] + c == label[p]:
                p = q
                break
        path.append(p)
    return path[::-1], len(label)


def route_in_order(order, pin_list, W, H, via_cost, blocks, directed=False, dr3=True):
    """Like run.try_order, with the A* and DR3 switches.

    Returns (routes, failed_net, counts); counts is a list of (net, branch number, labelled points).
    """
    all_pins = set().union(*pin_list.values())
    used, vias, routes, counts = set(), set(), {}, []
    for name in order:
        pins = pin_list[name]
        blocked = blocks | used | (all_pins - set(pins))
        bad_vias = set()
        if dr3:
            bad_vias = {(x + dx, y + dy, c) for x, y, c in vias for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        tree, branches = {pins[0]}, []
        for i in range(1, len(pins)):
            b, n = search(tree, pins[i], blocked | set(pins[i + 1:]), bad_vias, W, H, via_cost, directed)
            counts.append((name, i, n))
            if b is None:
                return None, name, counts
            branches.append(b)
            tree.update(b)
        routes[name] = branches
        for b in branches:
            used.update(b)
            for p, q in zip(b, b[1:]):
                if p[2] != q[2]:
                    vias.add((p[0], p[1], min(p[2], q[2])))
    return routes, None, counts


def rip_up_router(W, H, via_cost, blocks, nets, directed=False, time_limit=20):
    """The same rip-up loop as run.route_all (move to front, shuffle when going in circles).

    Returns (routes or None, counts of the successful try, rip-ups, order that worked).
    """
    pin_list = {name: list(pins) for name, pins in nets}
    order = [name for name, _ in nets]
    tried, rng, rip_ups, start = set(), random.Random(1), 0, time.time()
    while time.time() - start < time_limit:
        routes, failed, counts = route_in_order(order, pin_list, W, H, via_cost, blocks, directed)
        if routes:
            return routes, counts, rip_ups, list(order)
        rip_ups += 1
        order.remove(failed)
        order.insert(0, failed)
        if tuple(order) in tried:
            rng.shuffle(order)
            for pins in pin_list.values():
                rng.shuffle(pins)
        tried.add(tuple(order))
    return None, [], rip_ups, None


def totals(routes, via_cost):
    """(WL, vias, cost) over all nets."""
    wl = nv = 0
    for branches in routes.values():
        a, b = run.count_wl_vias(branches)
        wl, nv = wl + a, nv + b
    return wl, nv, wl + via_cost * nv


def routes_text(nets, routes):
    """The route output (as run.py prints it) as a string."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run.print_routes(nets, routes)
    return buf.getvalue()


def legal(path, nets, routes):
    """Check the routes with the course grader.  Returns '' if legal, else the reason."""
    import grade
    W, H, V, B, N = grade.o5_parse(path)
    return legal_problem(W, H, V, B, N, routes)


def legal_problem(W, H, via_cost, blocks, nets, routes):
    """Same check for a problem given directly (not as a file)."""
    import grade
    _, msg = grade.o5_check(W, H, via_cost, blocks, nets, routes_text(nets, routes))
    return msg


def save_drawing(in_path, nets, routes, out_prefix):
    """Write out_prefix.out (routes) and out_prefix.svg (run.py's draw picture)."""
    with open(out_prefix + ".out", "w") as f:
        f.write(routes_text(nets, routes))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run.draw(in_path, out_prefix + ".out")
    with open(out_prefix + ".svg", "w") as f:
        f.write(buf.getvalue())

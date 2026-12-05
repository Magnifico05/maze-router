"""PathFinder: negotiated-congestion routing, an alternative to rip-up and re-route.

L. McMurchie and C. Ebeling, "PathFinder: A Negotiation-Based Performance-Driven
Router for FPGAs," Proc. ACM FPGA, 1995.

Idea: instead of forbidding two nets from sharing a grid point, ALLOW it but make it
expensive, and make it more expensive every round.  Every round, every net is ripped up
and re-routed with the current prices.  Nets that have cheap alternatives move away from
shared points; the net that really needs a point keeps it.  Stop when no point is shared.

Price of entering point q (on top of the normal step cost, 1 or VIA_COST):
    (1 + history[q]) * (1 + present * sharing[q])
  sharing[q]  how many OTHER nets use q right now
  present     grows every round (x1.5), so sharing gets more and more expensive
  history[q]  +1 every round q is over-used, so long-fought points stay expensive
A via that breaks DR3 against another net's via is treated the same way: allowed, but
priced like a shared point, with its own history.
Blocks and other nets' pins are still hard rules (never allowed).
"""

import heapq
import time

import common


def cheapest_branch(tree, target, blocked, W, H, via_cost, price):
    """Dijkstra from the tree to target where the step p -> q costs step cost * price(p, q).
    Prices are fractions, so the branch is rebuilt from parent pointers."""
    label = {p: 0 for p in tree}
    parent = {}
    heap = [(0, p) for p in tree]
    heapq.heapify(heap)
    while heap:
        d, p = heapq.heappop(heap)
        if d > label[p]:
            continue
        if p == target:
            break
        for q, c in common.run.legal_moves(p, blocked, set(), W, H, via_cost):
            nd = d + c * price(p, q)
            if nd < label.get(q, float("inf")):
                label[q] = nd
                parent[q] = p
                heapq.heappush(heap, (nd, q))
    if target not in label:
        return None
    path = [target]
    while path[-1] not in tree:
        path.append(parent[path[-1]])
    return path[::-1]


def vias_of(routes, skip=None):
    """Every via of every net (except skip) as (x, y, cut)."""
    return [(p[0], p[1], min(p[2], q[2])) for n, bs in routes.items() if n != skip
            for b in bs for p, q in zip(b, b[1:]) if p[2] != q[2]]


def dr3_conflicts(routes):
    """Via spots, as ("via", x, y, cut), that are too close to another net's via."""
    out = []
    for name in routes:
        others = set(vias_of(routes, skip=name))
        for x, y, c in set(vias_of({name: routes[name]})):
            if any((x + dx, y + dy, c) in others for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                out.append(("via", x, y, c))
    return out


def pathfinder(W, H, via_cost, blocks, nets, max_rounds=100, time_limit=20, on_round=None, on_net=None):
    """Returns (routes or None, rounds used).
    For the viewer only:
      on_net(round, net, present, routes, users, history)          after each net is re-routed
      on_round(round, present, routes, shared points, DR3 conflicts)  after every round"""
    pin_list = {name: list(pins) for name, pins in nets}
    all_pins = set().union(*pin_list.values())
    routes = {}                     # net -> branches
    points = {}                     # net -> set of its points
    users = {}                      # point -> how many nets use it
    history = {}
    present = 0.5
    start = time.time()
    for rnd in range(1, max_rounds + 1):
        for name, pins in nets:
            for p in points.pop(name, ()):                          # rip up this net
                users[p] -= 1
            routes.pop(name, None)
            # How many other nets' vias each via spot would break DR3 with.
            too_close = {}
            for x, y, c in vias_of(routes):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        too_close[(x + dx, y + dy, c)] = too_close.get((x + dx, y + dy, c), 0) + 1
            blocked = blocks | (all_pins - set(pins))

            def price(p, q):
                if p[2] == q[2]:
                    key, n = q, users.get(q, 0)
                else:                                               # a via: its DR3 conflicts
                    spot = (q[0], q[1], min(p[2], q[2]))
                    key, n = ("via",) + spot, too_close.get(spot, 0) + users.get(q, 0)
                return (1 + history.get(key, 0)) * (1 + present * n)

            tree, branches = {pins[0]}, []
            for i in range(1, len(pins)):
                b = cheapest_branch(tree, pins[i], blocked | set(pins[i + 1:]), W, H, via_cost, price)
                if b is None:
                    break
                branches.append(b)
                tree.update(b)
            if len(branches) == len(pins) - 1:
                routes[name] = branches
                points[name] = tree
                for p in tree:
                    users[p] = users.get(p, 0) + 1
            if on_net:
                on_net(rnd, name, present, routes, users, history)
        shared = [p for p, n in users.items() if n > 1]
        conflicts = dr3_conflicts(routes)
        if on_round:
            on_round(rnd, present, routes, shared, conflicts)
        if not shared and not conflicts and len(routes) == len(nets):
            return routes, rnd
        for key in shared + conflicts:
            history[key] = history.get(key, 0) + 1
        present *= 1.5
        if time.time() - start > time_limit:
            break
    return None, rnd

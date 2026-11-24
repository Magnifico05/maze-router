"""Lee maze router on a three-layer grid (M1, M2, M3)."""

# Preferred routing direction of each layer (design rule DR2):
#   True  = horizontal (east-west, x changes)    --> M1 and M3
#   False = vertical   (north-south, y changes)  --> M2
HORIZONTAL = {1: True, 2: False, 3: True}

# How many times route_all may rip up and retry before giving up.
MAX_TRIES = 200


import heapq

def parse(path):
    """Read an input file.

    Returns:
      W, H      grid size (x goes 0..W-1, y goes 0..H-1)
      via_cost  cost of one via (a wire step always costs 1)
      blocks    set of (x, y, layer) points nothing may enter
      nets      list of (name, [pin1, pin2, ...]) in file order;
                each pin is (x, y, 1) because pins are always on M1
    """
    W = H = 0
    via_cost = 1
    blocks = set()
    nets = []
    for line in open(path):
        # Drop everything after '#' (a comment), then split into tokens.
        t = line.split("#")[0].split()
        if not t:
            continue                                    # empty or comment-only line
        if t[0] == ".grid":                             # .grid W H
            W, H = int(t[1]), int(t[2])
        elif t[0] == ".via_cost":                       # .via_cost V
            via_cost = int(t[1])
        elif t[0] == ".block":                          # .block L x1 y1 x2 y2
            # L is 1, 2, 3, or '*' meaning all three layers.
            layers = (1, 2, 3) if t[1] == "*" else (int(t[1]),)
            x1, y1, x2, y2 = map(int, t[2:6])
            # The rectangle is inclusive on both ends; min/max in case the
            # corners are given in the other order.
            for l in layers:
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    for y in range(min(y1, y2), max(y1, y2) + 1):
                        blocks.add((x, y, l))
        elif t[0] == ".net":                            # .net NAME x1 y1 x2 y2 ...
            xy = list(map(int, t[2:]))
            # Pair up the numbers: (x1, y1), (x2, y2), ... and put each pin on layer 1.
            pins = [(xy[k], xy[k + 1], 1) for k in range(0, len(xy), 2)]
            nets.append((t[1], pins))
    return W, H, via_cost, blocks, nets


def moves(p, W, H, via_cost):
    """All neighbours of point p that the grid geometry allows, with their cost.
       The order matters and follows the handout 
    """
    x, y, l = p
    out = []
    # Wire steps in N, E, S, W order;  (dx, dy) is the direction
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        # (dx != 0) is True for an east/west step.  Keep it only if this layer is horizontal; keep north/south steps only if it is vertical (DR2).
        same_direction_as_layer = (dx != 0) == HORIZONTAL[l]
        inside_grid = 0 <= x + dx < W and 0 <= y + dy < H
        if same_direction_as_layer and inside_grid:
            out.append(((x + dx, y + dy, l), 1))        # a wire step costs 1
    # Vias, Up then Down: same (x, y), one layer up or down.
    for dl in (1, -1):
        if 1 <= l + dl <= 3:
            out.append(((x, y, l + dl), via_cost))
    return out


def allowed(p, q, blocked, bad_vias):
    """May the current net step from p to its neighbour q?

    blocked   points this net may not enter (blocks, other nets, other nets' pins,
              and this net's own pins that are not connected yet)
    bad_vias  via spots forbidden by DR3, as (x, y, cut).  A "cut" is named by
              its lower layer: cut 1 joins M1-M2, cut 2 joins M2-M3.
    """
    if q in blocked:
        return False
    if p[2] != q[2]:                                    # layers differ -> this step is a via
        cut = min(p[2], q[2])
        return (p[0], p[1], cut) not in bad_vias
    return True


def route_branch(tree, target, blocked, bad_vias, W, H, via_cost):
    """Find the cheapest branch from the net's existing tree to target.

    tree      set of points already in this net's tree (at first: just the first pin)
    target    the pin we want to connect now

    Step 1 (labelling, the "wave"): Dijkstra starting from ALL tree points at once,
      each with label 0.  label[q] ends up as the minimum cost from the tree to q.
    Step 2 (trace-back): start at target and keep stepping to the first neighbour
      (in N, E, S, W, Up, Down order) whose label + move cost equals our label.
      That neighbour is one step closer to the tree on a cheapest path.  Stop at
      a point with label 0, i.e. a tree point.

    Returns the branch as a list of points from its tree point to target
    (both included), or None if target cannot be reached.
    """
    #Step 1: labelling (Dijkstra)
    label = {p: 0 for p in tree}                        # point -> best known cost from the tree
    heap = [(0, p) for p in tree]                       # (cost, point); smallest cost pops first
    heapq.heapify(heap)                                 # turn the list into a heap
    while heap:
        d, p = heapq.heappop(heap)                      # the cheapest point not yet expanded
        if d > label[p]:
            # We already found a cheaper way to p after this entry was pushed; this entry is stale, skip it.
            continue
        for q, c in moves(p, W, H, via_cost):
            new_cost = d + c
            # Improve q if the step is legal and cheaper than what we knew.
            # label.get(q, inf): an unreached point counts as infinitely far.
            if allowed(p, q, blocked, bad_vias) and new_cost < label.get(q, float("inf")):
                label[q] = new_cost
                heapq.heappush(heap, (new_cost, q))

    if target not in label:
        return None                                     # target is walled off

    # Step 2: trace-back from target to the tree
    path = [target]
    p = target
    while label[p] != 0:                                # label 0 means p is on the tree
        for q, c in moves(p, W, H, via_cost):
            # q must have been reached, the step must be legal, and q must lie on a cheapest path: label[q] + cost of the step == label[p].
            if q in label and allowed(p, q, blocked, bad_vias) and label[q] + c == label[p]:
                p = q
                break                                   # take the FIRST such neighbour only
        path.append(p)
    # We walked from target back to the tree; the output goes tree -> target.
    return path[::-1]

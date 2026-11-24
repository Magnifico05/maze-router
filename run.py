"""Lee maze router on a three-layer grid (M1, M2, M3)."""

# Preferred routing direction of each layer (design rule DR2):
#   True  = horizontal (east-west, x changes)    --> M1 and M3
#   False = vertical   (north-south, y changes)  --> M2
HORIZONTAL = {1: True, 2: False, 3: True}

# How many times route_all may rip up and retry before giving up.
MAX_TRIES = 200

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

    The ORDER matters: the handout's trace-back rule says to try
    N (y+1), E (x+1), S (y-1), W (x-1), Up (layer+1), Down (layer-1).
    This function does not know about blocks or other nets; that is allowed()'s job.
    """
    x, y, l = p
    out = []
    # Wire steps, in N, E, S, W order.  (dx, dy) is the direction.
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        # (dx != 0) is True for an east/west step.  Keep it only if this layer
        # is horizontal; keep north/south steps only if it is vertical (DR2).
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

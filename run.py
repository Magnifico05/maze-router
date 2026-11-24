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

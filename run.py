"""Lee maze router on a three-layer grid (M1, M2, M3)."""

# Preferred routing direction of each layer (design rule DR2):
#   True  = horizontal (east-west, x changes)    --> M1 and M3
#   False = vertical   (north-south, y changes)  --> M2
HORIZONTAL = {1: True, 2: False, 3: True}

# How many seconds route_all may keep ripping up and retrying (the grader allows 120).
TIME_LIMIT = 100


import heapq
import random  # used to shuffle the order when rip-up goes in circles
import sys     # sys.argv = the command-line words, sys.exit = stop with a message
import time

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


def legal_moves(p, blocked, bad_vias, W, H, via_cost):
    """Every step the current net may take from point p, as (neighbour, cost).
       The order matters and follows the handout: N, E, S, W, Up, Down.

    blocked   points this net may not enter (blocks, other nets, other nets' pins,
              and this net's own pins that are not connected yet)
    bad_vias  via spots forbidden by DR3, as (x, y, cut).  A "cut" is named by
              its lower layer: cut 1 joins M1-M2, cut 2 joins M2-M3.
    """
    x, y, l = p
    out = []
    # Wire steps in N, E, S, W order;  (dx, dy) is the direction
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        q = (x + dx, y + dy, l)
        # (dx != 0) is True for an east/west step.  Keep it only if this layer is horizontal; keep north/south steps only if it is vertical (DR2).
        same_direction_as_layer = (dx != 0) == HORIZONTAL[l]
        inside_grid = 0 <= x + dx < W and 0 <= y + dy < H
        if same_direction_as_layer and inside_grid and q not in blocked:
            out.append((q, 1))                          # a wire step costs 1
    # Vias, Up then Down: same (x, y), one layer up or down.
    for dl in (1, -1):
        q = (x, y, l + dl)
        cut = min(l, l + dl)                            # the lower of the two layers
        if 1 <= l + dl <= 3 and q not in blocked and (x, y, cut) not in bad_vias:
            out.append((q, via_cost))
    return out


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
        for q, c in legal_moves(p, blocked, bad_vias, W, H, via_cost):
            new_cost = d + c
            # Improve q if this is cheaper than what we knew.
            # label.get(q, inf): an unreached point counts as infinitely far.
            if new_cost < label.get(q, float("inf")):
                label[q] = new_cost
                heapq.heappush(heap, (new_cost, q))

    if target not in label:
        return None                                     # target is walled off

    # Step 2: trace-back from target to the tree
    path = [target]
    p = target
    while label[p] != 0:                                # label 0 means p is on the tree
        for q, c in legal_moves(p, blocked, bad_vias, W, H, via_cost):
            # q must have been reached, and q must lie on a cheapest path: label[q] + cost of the step == label[p].
            if q in label and label[q] + c == label[p]:
                p = q
                break                                   # take the FIRST such neighbour only
        path.append(p)
    # We walked from target back to the tree; the output goes tree -> target.
    return path[::-1]


def route_net(pins, blocked, bad_vias, W, H, via_cost):
    """Route one net as a tree: one branch per pin after the first, in pin order.

    pins      the net's pins in file order, e.g. [(1,1,1), (8,1,1), (4,6,1), (8,6,1)]
    Returns the list of branches (each a list of points), or None if a pin can't be reached.
    """
    tree = {pins[0]}                                    # the tree starts as the first pin
    branches = []
    for i in range(1, len(pins)):                       # pins[1], pins[2], ... join one by one
        # A branch may not pass through this net's own pins that join later.
        later_pins = set(pins[i + 1:])
        b = route_branch(tree, pins[i], blocked | later_pins, bad_vias, W, H, via_cost)
        if b is None:
            return None
        branches.append(b)
        tree.update(b)          # every point of the new branch joins the tree (label 0 next time)
    return branches


def try_order(order, pin_list, W, H, via_cost, blocks):
    """Route every net, one after another, in the given order.

    order     list of net names, e.g. ["N3", "N1", "N2"]
    pin_list  dict: net name -> its pins, in the order they should join
    Returns (routes, None) if every net fits, or (None, name) for the first net that fails.
    """
    all_pins = set().union(*pin_list.values())          # every pin of every net
    used = set()                                        # points taken by the nets routed so far
    vias = set()                                        # their vias, as (x, y, cut)
    routes = {}
    for name in order:
        # DR1: we may not touch other nets' points, or other nets' pins (routed yet or not).
        other_pins = all_pins - set(pin_list[name])
        blocked = blocks | used | other_pins
        # DR3: our via may not sit on or next to (diagonals too) another net's via on the
        # same cut, so every via already placed forbids the 3x3 square around it.
        bad_vias = {(x + dx, y + dy, cut) for x, y, cut in vias
                    for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        branches = route_net(pin_list[name], blocked, bad_vias, W, H, via_cost)
        if branches is None:
            return None, name
        routes[name] = branches
        # Remember this net's points and vias so the next nets avoid them.
        for b in branches:
            used.update(b)
            for p, q in zip(b, b[1:]):
                if p[2] != q[2]:                        # a layer change = a via
                    vias.add((p[0], p[1], min(p[2], q[2])))
    return routes, None


def route_all(W, H, via_cost, blocks, nets):
    """Route all nets, ripping up and re-routing when one fails.

    Start with the file order.  When a net fails, move it to the FRONT of the order
    (so it gets routed while the grid is still empty) and route everything again.
    If an order comes back that we already tried, we are going in circles, so we
    shuffle the net order and every net's pin order (the full cases allow any pin order).
    The shuffle uses a fixed seed, so every run gives the same answer.
    """
    pin_list = {name: list(pins) for name, pins in nets}
    order = [name for name, _ in nets]
    tried = set()                                       # orders we already tried
    rng = random.Random(1)                              # fixed seed
    rip_ups = 0
    start = time.time()
    while time.time() - start < TIME_LIMIT:
        routes, failed = try_order(order, pin_list, W, H, via_cost, blocks)
        if routes:
            # Goes to stderr, so the grader ignores it; useful for the report.
            print("rip-ups:", rip_ups, "order:", " ".join(order), file=sys.stderr)
            return routes
        rip_ups += 1
        order.remove(failed)
        order.insert(0, failed)                         # the failed net goes first
        if tuple(order) in tried:
            rng.shuffle(order)
            for pins in pin_list.values():
                rng.shuffle(pins)
        tried.add(tuple(order))
    sys.exit("could not route every net in time")


def print_routes(nets, routes):
    """Print every net in FILE order, in the handout's format:

        NET name
        BRANCH
        x y l          (one line per point, tree point first, new pin last)
        ...
        END
        WL n VIAS v    (n = wire steps, v = vias, over all branches)

    routes    dict: net name -> list of branches
    """
    for name, _ in nets:                                # _ = the pins, not needed here
        print("NET", name)
        for b in routes[name]:
            print("BRANCH")
            for x, y, l in b:
                print(x, y, l)
        print("END")
        wl, nvias = count_wl_vias(routes[name])
        print("WL", wl, "VIAS", nvias)


def count_wl_vias(branches):
    """Return (wire steps, vias) over all branches of one net."""
    wl = nvias = 0
    for b in branches:
        # zip(b, b[1:]) pairs each point with the next one: each pair is one step.
        # A layer change is a via, anything else is a wire step.
        for p, q in zip(b, b[1:]):
            if p[2] != q[2]:
                nvias += 1
            else:
                wl += 1
    return wl, nvias


def parse_routes(path):
    """Read a routes file (the output of 'route') back into dict: net name -> list of branches."""
    routes = {}
    data = open(path, "rb").read()
    # Windows PowerShell's '>' saves files as UTF-16 (they start with the bytes FF FE),
    # so decode those as UTF-16 and everything else as normal text.
    text = data.decode("utf-16") if data[:2] in (b"\xff\xfe", b"\xfe\xff") else data.decode("utf-8-sig")
    for line in text.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] == "NET":
            name = t[1]
            routes[name] = []
        elif t[0] == "BRANCH":
            routes[name].append([])                     # start a new, empty branch
        elif len(t) == 3:                               # "x y l": a point of the current branch
            routes[name][-1].append(tuple(map(int, t)))
        # END and WL lines carry nothing we need
    return routes


# ---------------------------------------------------------------------------
# Drawing (python3 run.py draw FILE ROUTES): prints an SVG picture to stdout.
# ---------------------------------------------------------------------------

# Strong, easy-to-tell-apart net colours; nets past the end reuse them from the start.
COLOURS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#00a6a6", "#f032e6",
           "#9a6324", "#808000", "#000075", "#ff6f91", "#2f4f4f", "#bfa100", "#7a0019"]
CELL = 28        # size of one grid square, in pixels
GAP = 50         # space between panels (room for the coordinate numbers)
TOP = 70         # space above the panels (picture title + panel titles)


def svg_line(x1, y1, x2, y2, colour, width):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" '
            f'stroke-width="{width}" stroke-linecap="round"/>')


def svg_rect(x, y, w, h, fill, stroke="none", width=0, extra=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}" {extra}/>')


def svg_circle(cx, cy, r, fill, stroke="black", width=2, extra=""):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'


def svg_text(x, y, words, size=12, anchor="start", weight="normal", colour="#222"):
    # The white outline behind the letters keeps labels readable on top of wires.
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
            f'fill="{colour}" stroke="white" stroke-width="3" paint-order="stroke">{words}</text>')


def draw(in_path, routes_path):
    """One panel per layer (M1, M2, M3, left to right) and a legend below them."""
    W, H, via_cost, blocks, nets = parse(in_path)
    routes = parse_routes(routes_path)
    colour = {name: COLOURS[i % len(COLOURS)] for i, (name, _) in enumerate(nets)}
    panel_w, panel_h = W * CELL, H * CELL

    # Top-left corner of grid point (x, y) in the panel of layer l.
    # SVG's y grows downwards but ours grows north, so y is flipped.
    def left(l):
        return GAP + (l - 1) * (panel_w + GAP)

    def px(x, l):
        return left(l) + x * CELL + CELL // 2           # centre of the square, in pixels

    def py(y):
        return TOP + (H - 1 - y) * CELL + CELL // 2

    out = []

    # 1. Panels: frame, grid, coordinate numbers, blocks.
    for l in (1, 2, 3):
        direction = "horizontal, east-west" if HORIZONTAL[l] else "vertical, north-south"
        out.append(svg_text(left(l), TOP - 12, f"M{l}  ({direction})", 15, weight="bold"))
        out.append(svg_rect(left(l), TOP, panel_w, panel_h, "#fafafa", "#888", 1))
        for x in range(W):
            out.append(svg_line(px(x, l), TOP, px(x, l), TOP + panel_h, "#e4e4e4", 1))
            out.append(svg_text(px(x, l), TOP + panel_h + 14, x, 9, "middle", colour="#888"))
        for y in range(H):
            out.append(svg_line(left(l), py(y), left(l) + panel_w, py(y), "#e4e4e4", 1))
            out.append(svg_text(left(l) - 5, py(y) + 3, y, 9, "end", colour="#888"))
        for bx, by, bl in blocks:
            if bl == l:
                out.append(svg_rect(px(bx, l) - CELL // 2, py(by) - CELL // 2, CELL, CELL,
                                    "#9e9e9e", extra='fill-opacity="0.85"'))

    # 2. Wires (thick lines on their layer).  Drawn before vias and pins so those sit on top.
    for name, _ in nets:
        for b in routes.get(name, []):
            for p, q in zip(b, b[1:]):
                if p[2] == q[2]:
                    l = p[2]
                    out.append(svg_line(px(p[0], l), py(p[1]), px(q[0], l), py(q[1]), colour[name], 6))

    # 3. Vias: a black-ringed square on BOTH layers it joins.
    for name, _ in nets:
        for b in routes.get(name, []):
            for p, q in zip(b, b[1:]):
                if p[2] != q[2]:
                    for l in (p[2], q[2]):
                        out.append(svg_rect(px(p[0], l) - 7, py(p[1]) - 7, 14, 14, colour[name], "black", 2))

    # 4. Pins: a filled circle on M1 (where pins live) with the net's name,
    #    and a faint dashed ring at the same spot on M2 and M3 to help find them.
    for name, pins in nets:
        for x, y, _ in pins:
            for l in (2, 3):
                out.append(svg_circle(px(x, l), py(y), 9, "none", colour[name], 1.5, 'stroke-dasharray="3 2"'))
            out.append(svg_circle(px(x, 1), py(y), 9, colour[name]))
            out.append(svg_text(px(x, 1), py(y) - 12, name, 10, "middle", weight="bold", colour=colour[name]))

    # 5. Legend below the panels: one entry per net, in columns, then the symbol key.
    legend_top = TOP + panel_h + 50
    per_column = 5
    total = 0
    for i, (name, pins) in enumerate(nets):
        wl, nvias = count_wl_vias(routes.get(name, []))
        total += wl + via_cost * nvias
        x = GAP + (i // per_column) * 230
        y = legend_top + (i % per_column) * 22
        out.append(svg_rect(x, y - 12, 16, 16, colour[name], "black", 1))
        out.append(svg_text(x + 24, y, f"{name}: {len(pins)} pins, WL {wl}, vias {nvias}", 13))
    key_x = GAP + ((len(nets) - 1) // per_column + 1) * 230 + 20
    out.append(svg_circle(key_x + 8, legend_top - 4, 8, "white"))
    out.append(svg_text(key_x + 24, legend_top, "pin (on M1)", 13))
    out.append(svg_rect(key_x + 1, legend_top + 22 - 11, 14, 14, "white", "black", 2))
    out.append(svg_text(key_x + 24, legend_top + 22, "via (shown on both layers)", 13))
    out.append(svg_rect(key_x, legend_top + 44 - 12, 16, 16, "#9e9e9e"))
    out.append(svg_text(key_x + 24, legend_top + 44, "block", 13))

    # Picture title, and the SVG wrapper around everything.
    file_name = in_path.replace("\\", "/").split("/")[-1]
    out.insert(0, svg_text(GAP, 26, f"{file_name}: {len(nets)} nets, "
                                    f"{W} x {H} grid, via cost {via_cost}, total cost {total}", 17, weight="bold"))
    width = 3 * panel_w + 4 * GAP
    height = legend_top + per_column * 22 + 20
    out.insert(0, svg_rect(0, 0, width, height, "white"))
    out.insert(0, f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                  f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif">')
    out.append("</svg>")
    print("\n".join(out))


def main():

    if len(sys.argv) == 3 and sys.argv[1] == "route":
        W, H, via_cost, blocks, nets = parse(sys.argv[2])
        routes = route_all(W, H, via_cost, blocks, nets)
        print_routes(nets, routes)
    elif len(sys.argv) == 4 and sys.argv[1] == "draw":
        draw(sys.argv[2], sys.argv[3])
    else:
        sys.exit("usage: python3 run.py route FILE  |  python3 run.py draw FILE ROUTES")


if __name__ == "__main__":
    main()

"""The four "Report" items of the handout, on bus.txt.

Usage:  python report_bus.py HANDOUT_FOLDER
Writes results/report_bus.md, and results/bus_dr3_on.* / bus_dr3_off.* (routes + pictures).
"""

import os
import sys

import common

RESULTS = os.path.join(common.HERE, "results")


def main():
    tests = common.setup(sys.argv[1])
    path = os.path.join(tests, "bus.txt")
    W, H, V, B, nets = common.run.parse(path)
    os.makedirs(RESULTS, exist_ok=True)
    md = ["# Report items on bus.txt", ""]

    # 1. Total cost, WL, vias, net order that worked, rip-ups.
    routes, counts_lee, rip_ups, order = common.rip_up_router(W, H, V, B, nets)
    wl, nv, cost = common.totals(routes, V)
    md += ["## 1. Result", "",
           f"Total cost {cost} = WL {wl} + {V} x {nv} vias (reference 232, bound 266.8).  ",
           f"Net order that worked: {' '.join(order)}, after {rip_ups} rip-up(s).  ",
           f"Legal: {common.legal(path, nets, routes) or 'yes'}", ""]

    # 2. VIA_COST 1, 2, 5.
    md += ["## 2. Via cost sweep", "", "| VIA_COST | WL | vias | total cost | rip-ups |", "|---|---|---|---|---|"]
    for v in (1, 2, 5):
        r, _, ru, _ = common.rip_up_router(W, H, v, B, nets)
        a, b, c = common.totals(r, v)
        md.append(f"| {v} | {a} | {b} | {c} | {ru} |")
    md.append("")

    # 3. What DR3 costs: same net order, DR3 switched off, compare net by net.
    pin_list = {name: list(pins) for name, pins in nets}
    off, failed, _ = common.route_in_order(order, pin_list, W, H, V, B, dr3=False)
    md += ["## 3. DR3 (via spacing)", ""]
    if off is None:
        md.append(f"Without DR3 the same order fails at {failed}.")
    else:
        md += ["Same net order, DR3 off; only nets whose route changed are listed.", "",
               "| net | cost with DR3 | cost without DR3 | extra cost from DR3 |", "|---|---|---|---|"]
        for name, _ in nets:
            a = common.run.count_wl_vias(routes[name])
            b = common.run.count_wl_vias(off[name])
            if routes[name] != off[name]:
                md.append(f"| {name} | {a[0] + V * a[1]} | {b[0] + V * b[1]} | {a[0] + V * a[1] - b[0] - V * b[1]} |")
        md += ["", f"Total without DR3: {common.totals(off, V)[2]} (with DR3: {cost}).  ",
               f"Without DR3 the grader says: {common.legal(path, nets, off) or 'legal'}", ""]
        common.save_drawing(path, nets, off, os.path.join(RESULTS, "bus_dr3_off"))
    common.save_drawing(path, nets, routes, os.path.join(RESULTS, "bus_dr3_on"))

    # 4. Labelled points per branch: Lee (run.py) against A*, same order.
    _, _, counts_astar = common.route_in_order(order, pin_list, W, H, V, B, directed=True)
    md += ["## 4. Grid points labelled per branch", "",
           "| net | branch | Lee (run.py) | A* | A* / Lee |", "|---|---|---|---|---|"]
    for (name, i, n_lee), (_, _, n_astar) in zip(counts_lee, counts_astar):
        md.append(f"| {name} | {i} | {n_lee} | {n_astar} | {n_astar / n_lee:.0%} |")
    lee, ast = sum(c[2] for c in counts_lee), sum(c[2] for c in counts_astar)
    md += [f"| all | | {lee} | {ast} | {ast / lee:.0%} |", "",
           f"The grid has {W * H * 3} points.", ""]

    with open(os.path.join(RESULTS, "report_bus.md"), "w") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()

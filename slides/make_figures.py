"""Make every picture the slides use, into slides/fig/.

Usage (from maze-router/):  python slides/make_figures.py HANDOUT
  * draw pictures (SVG from run.py draw) -> PNG with headless Chrome
  * DR3 detour crops (bus with DR3 on and off), with the vias circled
  * Lee vs A* labels on one bus branch (matplotlib)
  * small pictures of the three design rules (matplotlib)
"""

import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "slides", "fig")
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import common                                    # noqa: E402
import viewer_app                                # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CELL, GAP, TOP = 28, 50, 70                      # same as run.py draw


def svg_to_png(svg, png):
    head = open(svg, encoding="utf-8").read(300)
    w = int(head.split('width="')[1].split('"')[0])
    h = int(head.split('height="')[1].split('"')[0])
    url = "file:///" + svg.replace("\\", "/").replace(" ", "%20")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--user-data-dir=" + os.path.join(os.environ["TEMP"], "chromeshot"),
                    "--force-device-scale-factor=2", f"--window-size={w},{h}",
                    "--screenshot=" + png, url], capture_output=True)


def dr3_crops():
    """Top rows (y 6..11) of the bus picture with DR3 on and off, N9's vias circled."""
    H, W = 12, 16
    pw = W * CELL

    def xy(x, y, l):                              # pixel centre in the 2x PNG
        return 2 * (GAP + (l - 1) * (pw + GAP) + x * CELL + CELL // 2), 2 * (TOP + (H - 1 - y) * CELL + CELL // 2)

    for name, rings in (("bus_dr3_on", [(0, 8, 1), (0, 8, 2), (0, 10, 2), (0, 10, 3)]),
                        ("bus_dr3_off", [(4, 8, 1), (5, 8, 1), (4, 8, 2), (5, 8, 2)])):
        im = Image.open(os.path.join(FIG, name + ".png")).convert("RGB")
        d = ImageDraw.Draw(im)
        for x, y, l in rings:
            cx, cy = xy(x, y, l)
            d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline=(230, 0, 0), width=7)
        top, bottom = 2 * (TOP - 30), 2 * (TOP + 6 * CELL + 6)
        im.crop((2 * 30, top, im.width - 2 * 20, bottom)).save(os.path.join(FIG, name + "_crop.png"))


def lee_vs_astar(tests):
    """Labelled points of one bus branch (N1 to its first pin): Lee above, A* below."""
    W, H, V, blocks, nets = common.run.parse(os.path.join(tests, "bus.txt"))
    data = viewer_app.lee_vs_astar(W, H, V, blocks, nets)
    b = next(b for b in data["branches"] if b["net"] == "N1" and b["i"] == 1)
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.2))
    for row, key, title in ((0, "lee", "Lee (run.py)"), (1, "astar", "A*")):
        run = b[key]
        top = max(s[3] for s in run["steps"]) or 1
        for l in (1, 2, 3):
            ax = axes[row][l - 1]
            ax.set_xlim(-0.5, W - 0.5); ax.set_ylim(-0.5, H - 0.5); ax.set_aspect("equal")
            ax.set_xticks([]); ax.set_yticks([])
            for x, y, bl in blocks:
                if bl == l:
                    ax.add_patch(Rectangle((x - .5, y - .5), 1, 1, color="#9aa0a6"))
            for x, y, bl in b["used"]:
                if bl == l:
                    ax.add_patch(Rectangle((x - .5, y - .5), 1, 1, color="#dfe3e8"))
            for x, y, sl, lab, _ in run["steps"]:
                if sl == l:
                    ax.add_patch(Rectangle((x - .45, y - .45), .9, .9, color=plt.cm.YlGnBu(0.15 + 0.8 * lab / top)))
            pts = [p for p in run["path"] if p[2] == l]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], "o", color="#d62728", ms=4)
            for p, q in zip(run["path"], run["path"][1:]):
                if p[2] == q[2] == l:
                    ax.plot([p[0], q[0]], [p[1], q[1]], color="#d62728", lw=3)
            for x, y, tl in b["tree"]:
                if tl == l:
                    ax.plot(x, y, "s", color="black", ms=8)
            if l == 1:
                tx, ty, _ = b["target"]
                ax.plot(tx, ty, "*", color="black", ms=14)
            ax.set_title(f"{title} - M{l}   ({len(run['steps'])} points finished)" if l == 1 else f"M{l}", fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "lee_vs_astar_N1.png"), dpi=200)
    plt.close(fig)
    return len(b["lee"]["steps"]), len(b["astar"]["steps"])


def design_rules():
    """Three small pictures: DR1, DR2, DR3, each a broken and a legal example."""
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax in axes:
        ax.set_xlim(-0.5, 5.5); ax.set_ylim(-0.5, 3.5); ax.set_aspect("equal")
        ax.set_xticks(range(6)); ax.set_yticks(range(4)); ax.grid(color="#e4e4e4"); ax.tick_params(labelsize=8, colors="#888")
        for s in ax.spines.values():
            s.set_color("#bbb")
    a = axes[0]                                   # DR1: one net per point
    a.plot([0, 5], [2, 2], color="#e6194b", lw=6); a.plot([3, 3], [0, 3.2], color="#4363d8", lw=6, alpha=.85)
    a.plot(3, 2, "x", color="black", ms=16, mew=4)
    a.set_title("DR1: a point has one net\n(red and blue both use (3,2) ✗)", fontsize=11)
    a = axes[1]                                   # DR2: preferred direction
    a.plot([0, 2], [1, 1], color="#3cb44b", lw=6); a.plot([2, 2], [1, 3], color="#3cb44b", lw=6, ls=":")
    a.plot(2, 2, "x", color="black", ms=16, mew=4)
    a.set_title("DR2: M1 runs east-west only\n(a north step on M1 ✗; use a via to M2)", fontsize=11)
    a = axes[2]                                   # DR3: via spacing
    for (x, y), c in (((1, 2), "#e6194b"), ((2, 1), "#4363d8"), ((4, 2), "#3cb44b")):
        a.add_patch(Rectangle((x - .3, y - .3), .6, .6, facecolor=c, edgecolor="black", lw=2))
    a.plot([1, 2], [2, 1], color="black", lw=1.5, ls="--"); a.text(1.55, 1.75, "✗", fontsize=18, color="#b42318")
    a.plot([2, 4], [1, 2], color="black", lw=1.5, ls="--"); a.text(3.05, 1.65, "✓", fontsize=18, color="#1b7f3b")
    a.set_title("DR3: vias of different nets on one cut\nneed Chebyshev distance ≥ 2", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "design_rules.png"), dpi=200)
    plt.close(fig)


def unroutable_example():
    """many_8, row y = 12 on M1: N11 and N12 are boxed in, so both must via on the pin."""
    pins = {2: ("N4", "#4363d8"), 3: ("N11", "#e6194b"), 4: ("N12", "#3cb44b"), 5: ("N2", "#f58231")}
    fig, ax = plt.subplots(figsize=(5.6, 2.6))
    ax.set_xlim(-0.5, 10.5); ax.set_ylim(10.5, 13.5); ax.set_aspect("equal")
    ax.set_xticks(range(11)); ax.set_yticks(range(11, 14)); ax.grid(color="#e4e4e4")
    ax.tick_params(labelsize=9, colors="#888")
    for x, (name, c) in pins.items():
        ax.plot(x, 12, "o", ms=20, color=c, mec="black", mew=2)
        ax.text(x, 12.42, name, ha="center", fontsize=11, color=c, fontweight="bold")
    for x in (3, 4):
        ax.add_patch(Rectangle((x - 1.5, 10.5), 3, 3, fill=False, ec="#b42318", lw=2, ls="--"))
    ax.annotate("both must via here:\nonly 1 apart (DR3)", xy=(3.5, 11.75), xytext=(6.2, 11.0), fontsize=11,
                color="#b42318", arrowprops=dict(arrowstyle="->", color="#b42318"))
    ax.set_title("many_8, M1 row y = 12: no legal routing", fontsize=12, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "unroutable_example.png"), dpi=200)
    plt.close(fig)


FONT = {                                         # 5 x 7 pixel letters, top row first
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
}


def thank_you():
    """THANK YOU as blocks on all three layers, and nets routed through it by run.py."""
    return routed_word("THANK YOU", "thank_you.png", seed=7, n_nets=9)


def routed_word(word, png, seed, n_nets):
    """A word as blocks on all three layers, with n_nets random nets routed around it by run.py."""
    import random
    run = common.run
    gap, left, bottom = 2, 2, 4
    W, H = left * 2 + len(word) * (5 + gap) - gap, 7 + 2 * bottom
    blocks, gaps, x = set(), [], left
    for ch in word:
        if ch != " ":
            for r, row in enumerate(FONT[ch]):
                for c, v in enumerate(row):
                    if v == "#":
                        for l in (1, 2, 3):
                            blocks.add((x + c, bottom + 6 - r, l))
        gaps.append(x + 5)
        x += 5 + gap
    rng = random.Random(seed)
    free = [(x, y) for x in range(W) for y in list(range(bottom)) + list(range(H - bottom, H))]
    rng.shuffle(free)
    nets, used = [], set()
    for i in range(n_nets):                      # one pin below the word, one above, maybe a third
        pins = []
        for want_low in (True, False) + ((rng.random() < 0.5,) if i % 2 else ()):
            for x, y in free:
                if (x, y) not in used and (y < bottom) == want_low and all(abs(x - a) + abs(y - b) > 1 for a, b in used):
                    used.add((x, y)); pins.append((x, y, 1)); break
        nets.append((f"N{i + 1}", pins))
    routes = run.route_all(W, H, 2, blocks, nets)
    wl = vias = 0
    for name, _ in nets:
        a, b = run.count_wl_vias(routes[name]); wl += a; vias += b
    colours = ["#4cc9f0", "#f72585", "#b5e48c", "#ffd166", "#c77dff", "#06d6a0", "#ff9f1c", "#90e0ef", "#ef476f", "#fdffb6", "#9bf6ff", "#ffadad"]
    fig, ax = plt.subplots(figsize=(W / 4, H / 4))
    fig.patch.set_facecolor("#14213D"); ax.set_facecolor("#14213D")
    ax.set_xlim(-0.7, W - 0.3); ax.set_ylim(-0.7, H - 0.3); ax.set_aspect("equal"); ax.axis("off")
    for gx in range(W):
        for gy in range(H):
            ax.plot(gx, gy, ".", color="#2b3a5c", ms=2)
    for bx, by, bl in blocks:
        if bl == 1:
            ax.add_patch(Rectangle((bx - .45, by - .45), .9, .9, color="#C8702A"))
    for (name, pins), col in zip(nets, colours):
        for br in routes[name]:
            for p, q in zip(br, br[1:]):
                if p[2] == q[2]:
                    ax.plot([p[0], q[0]], [p[1], q[1]], color=col, lw=3.2 if p[2] != 3 else 2.0,
                            ls="-" if p[2] != 3 else (0, (2, 1)), solid_capstyle="round")
                else:
                    ax.add_patch(Rectangle((p[0] - .22, p[1] - .22), .44, .44, facecolor="white", edgecolor=col, lw=1.5, zorder=5))
        for px, py, _ in pins:
            ax.plot(px, py, "o", ms=9, color=col, mec="white", mew=1.5, zorder=6)
    fig.savefig(os.path.join(FIG, png), dpi=220, facecolor=fig.get_facecolor(), bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return len(nets), wl, vias


# A small example grid for the method pictures: S on the left, T on the right, a wall between.
EX_W, EX_H, EX_S, EX_T = 12, 8, (1, 3), (10, 4)
EX_WALL = {(6, y) for y in range(1, 7)} | {(3, 5), (3, 6), (9, 2), (9, 3)}


def _ex_grid(ax, title):
    ax.set_xlim(-0.5, EX_W - 0.5); ax.set_ylim(-0.5, EX_H - 0.5); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for x in range(EX_W + 1):
        ax.plot([x - .5, x - .5], [-.5, EX_H - .5], color="#e4e4e4", lw=.8)
    for y in range(EX_H + 1):
        ax.plot([-.5, EX_W - .5], [y - .5, y - .5], color="#e4e4e4", lw=.8)
    for x, y in EX_WALL:
        ax.add_patch(Rectangle((x - .5, y - .5), 1, 1, color="#5B6770"))
    for (x, y), name in ((EX_S, "S"), (EX_T, "T")):
        ax.add_patch(Rectangle((x - .45, y - .45), .9, .9, facecolor="white", edgecolor="#14213D", lw=2.5, zorder=4))
        ax.text(x, y, name, ha="center", va="center", fontsize=13, fontweight="bold", color="#14213D", zorder=5)
    ax.set_title(title, fontsize=12, loc="left")


def _ex_free(x, y):
    return 0 <= x < EX_W and 0 <= y < EX_H and (x, y) not in EX_WALL


def lee_vs_hadlock():
    """Lee's wave and Hadlock's detour numbers on the same small grid (computed, not drawn by hand)."""
    from collections import deque
    steps = ((0, 1), (1, 0), (0, -1), (-1, 0))
    # Lee: breadth-first wave from S; stop after the wave that reaches T.
    dist, q = {EX_S: 0}, deque([EX_S])
    while q:
        p = q.popleft()
        if dist[p] >= dist.get(EX_T, 10 ** 9):
            continue
        for dx, dy in steps:
            n = (p[0] + dx, p[1] + dy)
            if _ex_free(*n) and n not in dist:
                dist[n] = dist[p] + 1; q.append(n)
    lee_path = [EX_T]
    while lee_path[-1] != EX_S:
        x, y = lee_path[-1]
        lee_path.append(next((x + dx, y + dy) for dx, dy in steps if dist.get((x + dx, y + dy)) == dist[(x, y)] - 1))
    # Hadlock: a move away from T costs detour 1, a move towards T costs 0; lowest detour first.
    man = lambda p: abs(p[0] - EX_T[0]) + abs(p[1] - EX_T[1])
    det, parent, done, dq = {EX_S: 0}, {}, set(), deque([EX_S])
    while dq:
        p = dq.popleft()
        if p in done:
            continue
        done.add(p)
        if p == EX_T:
            break
        for dx, dy in steps:
            n = (p[0] + dx, p[1] + dy)
            if not _ex_free(*n):
                continue
            c = det[p] + (1 if man(n) > man(p) else 0)
            if c < det.get(n, 10 ** 9):
                det[n], parent[n] = c, p
                (dq.appendleft if c == det[p] else dq.append)(n)
    had_path = [EX_T]
    while had_path[-1] != EX_S:
        had_path.append(parent[had_path[-1]])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for ax, labels, path, title, cmap in (
            (axes[0], {p: d for p, d in dist.items()}, lee_path, f"Lee: wave labels = steps from S  ({len(dist)} cells labelled)", plt.cm.Blues),
            (axes[1], {p: det[p] for p in done}, had_path, f"Hadlock: detour numbers  ({len(done)} cells expanded)", plt.cm.Oranges)):
        _ex_grid(ax, title)
        top = max(labels.values()) or 1
        for (x, y), v in labels.items():
            if (x, y) not in (EX_S, EX_T):
                ax.add_patch(Rectangle((x - .45, y - .45), .9, .9, color=cmap(0.15 + 0.55 * v / top)))
                ax.text(x, y, str(v), ha="center", va="center", fontsize=10, color="#1F2933")
        ax.plot([p[0] for p in path], [p[1] for p in path], color="#d62728", lw=3, zorder=3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "lee_vs_hadlock.png"), dpi=200, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    return len(dist), len(done), len(lee_path) - 1, len(had_path) - 1


def line_probe():
    """Mikami-Tabuchi line probes on the same grid: lines from S and T, new lines from points on old ones."""
    def shoot(px, py, horizontal):
        a, b = (px, px) if horizontal else (py, py)
        while _ex_free(*((a - 1, py) if horizontal else (px, a - 1))):
            a -= 1
        while _ex_free(*((b + 1, py) if horizontal else (px, b + 1))):
            b += 1
        return [(x, py) for x in range(a, b + 1)] if horizontal else [(px, y) for y in range(a, b + 1)]

    sides = {}
    for side, start in (("S", EX_S), ("T", EX_T)):
        sides[side] = [[{"pts": shoot(*start, h), "h": h, "base": start, "parent": None} for h in (True, False)]]
    level, meet = 0, None
    while meet is None and level < 6:
        s_pts = {pt: ln for lv in sides["S"] for ln in lv for pt in ln["pts"]}
        for lv in sides["T"]:
            for ln in lv:
                for pt in ln["pts"]:
                    if pt in s_pts:
                        meet = (pt, s_pts[pt], ln); break
                if meet: break
            if meet: break
        if meet:
            break
        level += 1
        for side in ("S", "T"):
            new = []
            for ln in sides[side][-1]:
                for pt in ln["pts"]:
                    new.append({"pts": shoot(*pt, not ln["h"]), "h": not ln["h"], "base": pt, "parent": ln})
            sides[side].append(new)

    def back(pt, ln):
        out = [pt]
        while ln is not None:
            out.append(ln["base"]); ln = ln["parent"]
        return out
    pt, ls, lt = meet
    path = back(pt, ls)[::-1] + back(pt, lt)[1:]
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    _ex_grid(ax, f"Mikami–Tabuchi: lines meet at level {level}")
    for side, col in (("S", "#2F6FD6"), ("T", "#F58231")):
        for lv, lines in enumerate(sides[side]):
            for ln in lines:
                xs, ys = [p[0] for p in ln["pts"]], [p[1] for p in ln["pts"]]
                off = -0.12 if side == "S" else 0.12
                if ln["h"]:
                    ax.plot([min(xs), max(xs)], [ys[0] + off] * 2, color=col, lw=2.2 - 0.9 * lv, alpha=0.9 - 0.35 * lv)
                else:
                    ax.plot([xs[0] + off] * 2, [min(ys), max(ys)], color=col, lw=2.2 - 0.9 * lv, alpha=0.9 - 0.35 * lv)
    ax.plot([p[0] for p in path], [p[1] for p in path], color="#d62728", lw=3.5, zorder=3)
    ax.plot(*pt, "o", color="#d62728", ms=11, zorder=6)
    ax.plot([], [], color="#2F6FD6", lw=2.2, label="lines from S")
    ax.plot([], [], color="#F58231", lw=2.2, label="lines from T")
    ax.plot([], [], color="#d62728", lw=3.5, label="path found")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, fontsize=10, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "line_probe.png"), dpi=200)
    plt.close(fig)
    return level, len(path)


def main():
    tests = common.setup(sys.argv[1])
    os.makedirs(FIG, exist_ok=True)
    for svg in ("results/bus.svg", "results/block.svg", "results/tree.svg", "results/multi.svg", "results/open.svg",
                "experiments/results/bus_dr3_on.svg", "experiments/results/bus_dr3_off.svg"):
        svg_to_png(os.path.join(ROOT, svg), os.path.join(FIG, os.path.basename(svg)[:-4] + ".png"))
    dr3_crops()
    print("N1 branch 1 labelled points (Lee, A*):", lee_vs_astar(tests))
    design_rules()
    unroutable_example()
    print("Lee vs Hadlock (labelled, expanded, Lee length, Hadlock length):", lee_vs_hadlock())
    print("line probe (level, path points):", line_probe())
    print("thank-you slide (nets, WL, vias):", thank_you())
    print("title slide (nets, WL, vias):", routed_word("MAZE ROUTER", "title_word.png", seed=3, n_nets=11))
    print("figures in", FIG)


if __name__ == "__main__":
    main()

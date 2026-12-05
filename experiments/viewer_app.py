"""Interactive step-by-step viewer for the maze router.

Usage:  python viewer_app.py HANDOUT
It starts a small local web server (Python standard library only) and opens the viewer
in your browser.  Close it with Ctrl+C.

In the page you can:
  * pick a public test case (or a generated one from cases/), or draw your own:
    grid size, via cost, pins of each net, and blocks on any layer;
  * watch Lee, A*, or both side by side, branch by branch; PathFinder round by round;
    or compare the final result of all three;
  * play, pause and step through it, with a sentence explaining every step.

The page never routes anything itself: it sends the problem here, and this file uses
the real router (../run.py, through common.py and pathfinder.py) and records each step.
"""

import glob
import heapq
import json
import os
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import common
from pathfinder import pathfinder

PORT = int(os.environ.get("PORT", 8765))   # the port the page is served on
MAX_SIDE = 40                    # largest custom grid allowed (keeps the page fast)
TESTS = None                     # folder of the public cases, set in main()


# ---------------------------------------------------------------------------
# Recording one branch (the same search as common.search, step by step)
# ---------------------------------------------------------------------------

def record(tree, target, blocked, bad_vias, W, H, via_cost, directed):
    """Returns {"steps": [[x, y, l, label, offers], ...] in the order points leave the heap,
                "path":  trace-back from target to the tree}.
    offers = the neighbours this step gave a new (lower) label to, as [x, y, l, label]."""
    def h(p):
        return abs(p[0] - target[0]) + abs(p[1] - target[1]) + (p[2] - 1) * via_cost if directed else 0

    label = {p: 0 for p in tree}
    heap = [(h(p), 0, p) for p in tree]
    heapq.heapify(heap)
    steps = []
    while heap:
        f, d, p = heapq.heappop(heap)
        if d > label[p]:
            continue
        offers = []
        if p not in tree:
            steps.append([p[0], p[1], p[2], d, offers])
        if directed and p == target:
            break
        for q, c in common.run.legal_moves(p, blocked, bad_vias, W, H, via_cost):
            if d + c < label.get(q, float("inf")):
                label[q] = d + c
                heapq.heappush(heap, (d + c + h(q), d + c, q))
                offers.append([q[0], q[1], q[2], d + c])
    path, p = [target], target
    while label[p] != 0:
        for q, c in common.run.legal_moves(p, blocked, bad_vias, W, H, via_cost):
            if q in label and label[q] + c == label[p]:
                p = q
                break
        path.append(p)
    return {"steps": steps, "path": [list(p) for p in path]}


def lee_vs_astar(W, H, V, blocks, nets):
    """Route with the submitted rip-up loop, then replay the order that worked and record
    every branch twice: Lee (as run.py does it) and A*."""
    routes, _, rip_ups, order = common.rip_up_router(W, H, V, blocks, nets)
    if routes is None:
        return {"ok": False, "message": "Rip-up and re-route found no legal routing within 20 s "
                                        "(this input may have no solution)."}
    # rip_up_router may have shuffled pin orders: take each net's pin order from its routes.
    pin_list = {}
    for name in order:
        bs = routes[name]
        pin_list[name] = [bs[0][0]] + [b[-1] for b in bs]
    all_pins = set().union(*pin_list.values())
    used, vias, branches = set(), set(), []
    for name in order:
        pins = pin_list[name]
        other_pins = all_pins - set(pins)
        bad_vias = {(x + dx, y + dy, c) for x, y, c in vias for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        tree = {pins[0]}
        for i, b in enumerate(routes[name], start=1):
            blocked = blocks | used | other_pins | set(pins[i + 1:])
            branches.append({
                "net": name, "i": i, "of": len(pins) - 1,
                "tree": [list(p) for p in tree], "target": list(pins[i]),
                "used": [list(p) for p in used],
                "pins": [list(p) for p in other_pins | set(pins[i + 1:])],
                "lee": record(tree, pins[i], blocked, bad_vias, W, H, V, False),
                "astar": record(tree, pins[i], blocked, bad_vias, W, H, V, True),
            })
            tree.update(b)
        used |= tree
        for b in routes[name]:
            for p, q in zip(b, b[1:]):
                if p[2] != q[2]:
                    vias.add((p[0], p[1], min(p[2], q[2])))
    wl, nv, cost = common.totals(routes, V)
    return {"ok": True, "order": order, "rip_ups": rip_ups, "wl": wl, "vias": nv, "cost": cost,
            "legal": common.legal_problem(W, H, V, blocks, nets, routes) or "legal",
            "routes": {n: [[list(p) for p in b] for b in bs] for n, bs in routes.items()},
            "branches": branches}


def pathfinder_rounds(W, H, V, blocks, nets):
    """Run PathFinder and keep a snapshot after every net and after every round."""
    steps = []

    def snap(routes):
        return {n: [[list(p) for p in b] for b in bs] for n, bs in routes.items()}

    def on_net(rnd, name, present, routes, users, history):
        steps.append({"kind": "net", "round": rnd, "net": name, "present": round(present, 3),
                      "routes": snap(routes),
                      "shared": [list(p) for p, n in users.items() if n > 1],
                      "price": [[*p, h] for p, h in history.items() if p[0] != "via"]})

    def on_round(rnd, present, routes, shared, conflicts):
        steps.append({"kind": "round", "round": rnd, "net": None, "present": round(present, 3),
                      "routes": snap(routes), "shared": [list(p) for p in shared],
                      "conflicts": [list(c[1:]) for c in conflicts],
                      "price": steps[-1]["price"] if steps else []})

    routes, used_rounds = pathfinder(W, H, V, blocks, nets, on_round=on_round, on_net=on_net)
    out = {"ok": routes is not None, "rounds": steps, "n_rounds": used_rounds}
    if routes is None:
        out["message"] = f"PathFinder did not settle within {used_rounds} rounds / 20 s (this input may have no solution)."
    else:
        wl, nv, cost = common.totals(routes, V)
        out.update(wl=wl, vias=nv, cost=cost,
                   legal=common.legal_problem(W, H, V, blocks, nets, routes) or "legal")
    return out


def compare_all(W, H, V, blocks, nets):
    """Final result of each method on the same problem, for the side-by-side comparison."""
    out = {}
    for key in ("lee", "astar", "pathfinder"):
        start = time.time()
        if key == "pathfinder":
            routes, rounds = pathfinder(W, H, V, blocks, nets)
            note = f"{rounds} round(s)"
        else:
            routes, counts, rip_ups, _ = common.rip_up_router(W, H, V, blocks, nets, directed=(key == "astar"))
            note = f"{rip_ups} rip-up(s), {sum(c[2] for c in counts)} points labelled"
        seconds = time.time() - start
        if routes is None:
            out[key] = {"ok": False, "note": "no legal routing found in 20 s"}
            continue
        wl, nv, cost = common.totals(routes, V)
        out[key] = {"ok": True, "wl": wl, "vias": nv, "cost": cost, "seconds": round(seconds, 3), "note": note,
                    "legal": common.legal_problem(W, H, V, blocks, nets, routes) or "legal",
                    "routes": {n: [[list(p) for p in b] for b in bs] for n, bs in routes.items()}}
    return {"ok": any(r["ok"] for r in out.values()), "methods": out,
            "message": "No method found a legal routing (this input may have no solution)."}


# ---------------------------------------------------------------------------
# Problems: public cases, generated cases, and problems drawn in the page
# ---------------------------------------------------------------------------

def case_files():
    files = {n: os.path.join(TESTS, n + ".txt") for n in ("open", "block", "tree", "multi", "bus")}
    for path in sorted(glob.glob(os.path.join(common.HERE, "cases", "*.txt"))):
        name = os.path.basename(path)[:-4]
        if not name.startswith(("scale_40", "scale_60")):        # too big to watch step by step
            files[name] = path
    return files


def problem_json(path):
    W, H, V, blocks, nets = common.run.parse(path)
    return {"W": W, "H": H, "via_cost": V, "blocks": sorted(blocks),
            "nets": [[name, [[x, y] for x, y, _ in pins]] for name, pins in nets]}


def problem_from_json(p):
    """Check a problem sent by the page and turn it into run.parse's format."""
    W, H, V = int(p["W"]), int(p["H"]), int(p["via_cost"])
    if not (2 <= W <= MAX_SIDE and 2 <= H <= MAX_SIDE):
        raise ValueError(f"grid must be between 2 x 2 and {MAX_SIDE} x {MAX_SIDE}")
    if not 1 <= V <= 20:
        raise ValueError("via cost must be between 1 and 20")
    blocks = {(int(x), int(y), int(l)) for x, y, l in p["blocks"]
              if 0 <= int(x) < W and 0 <= int(y) < H and int(l) in (1, 2, 3)}
    nets, seen = [], set()
    for name, pins in p["nets"]:
        pins = [(int(x), int(y), 1) for x, y in pins]
        if len(pins) < 2:
            raise ValueError(f"net {name} needs at least 2 pins")
        for q in pins:
            if not (0 <= q[0] < W and 0 <= q[1] < H):
                raise ValueError(f"pin {q[:2]} of {name} is outside the grid")
            if q in blocks:
                raise ValueError(f"pin {q[:2]} of {name} is on a block on M1")
            if q in seen:
                raise ValueError(f"two pins at {q[:2]}")
            seen.add(q)
        nets.append((str(name), pins))
    if not nets:
        raise ValueError("add at least one net")
    return W, H, V, blocks, nets


# ---------------------------------------------------------------------------
# The web server
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            with open(os.path.join(common.HERE, "viewer_app.html"), "rb") as f:
                self.send(200, f.read(), "text/html")
        elif self.path == "/api/cases":
            self.send(200, json.dumps(list(case_files())))
        elif self.path.startswith("/api/case?name="):
            name = self.path.split("=", 1)[1]
            files = case_files()
            if name in files:
                self.send(200, json.dumps(problem_json(files[name])))
            else:
                self.send(404, json.dumps({"error": "no such case"}))
        else:
            self.send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/api/route":
            self.send(404, json.dumps({"error": "not found"}))
            return
        try:
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            W, H, V, blocks, nets = problem_from_json(req["problem"])
        except (ValueError, KeyError, TypeError) as e:
            self.send(400, json.dumps({"error": str(e)}))
            return
        method = req.get("method")
        if method == "pathfinder":
            result = pathfinder_rounds(W, H, V, blocks, nets)
        elif method == "compare":
            result = compare_all(W, H, V, blocks, nets)
        else:                                           # "lee", "astar" or "both": same recording
            result = lee_vs_astar(W, H, V, blocks, nets)
        self.send(200, json.dumps(result))

    def log_message(self, *args):                      # keep the terminal quiet
        pass


def main():
    global TESTS
    if len(sys.argv) < 2:
        sys.exit("usage: python viewer_app.py HANDOUT  [--no-browser]")
    TESTS = common.setup(sys.argv[1])
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print("viewer running at", url, "  (Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

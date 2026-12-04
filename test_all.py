"""Route and draw every public test case, and save the results in results/.

Usage (from the maze-router folder):
    python test_all.py HANDOUT_FOLDER
where HANDOUT_FOLDER holds grade.py and tests/, e.g. ..\\option4_maze\\option4_maze

For each case X it writes:
    results/X.out   the route output  (python run.py route X.txt)
    results/X.svg   its picture        (python run.py draw X.txt X.out)
plus results/summary.txt (cost, rip-ups and time per case) and
results/grade.txt (the grader's PASS/FAIL report).
"""

import os
import subprocess
import sys
import time

CASES = ["open", "block", "tree", "multi", "bus"]


def run(args, folder=None):
    """Run a Python command (in folder, if given) and return (stdout, stderr)."""
    p = subprocess.run([sys.executable, "-B"] + args, capture_output=True, text=True, cwd=folder)
    return p.stdout, p.stderr


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python test_all.py HANDOUT_FOLDER")
    handout = os.path.abspath(sys.argv[1])
    tests = os.path.join(handout, "tests", "maze", "visible")
    here = os.path.dirname(os.path.abspath(__file__))
    run_py = os.path.join(here, "run.py")
    results = os.path.join(here, "results")
    os.makedirs(results, exist_ok=True)

    summary = []
    for case in CASES:
        txt = os.path.join(tests, case + ".txt")
        out_path = os.path.join(results, case + ".out")
        svg_path = os.path.join(results, case + ".svg")

        start = time.time()
        out, err = run([run_py, "route", txt])
        seconds = time.time() - start
        with open(out_path, "w") as f:
            f.write(out)

        svg, _ = run([run_py, "draw", txt, out_path])
        with open(svg_path, "w") as f:
            f.write(svg)

        # Total cost = sum of WL + via_cost * VIAS over the nets.
        via_cost = 1
        for line in open(txt):
            t = line.split()
            if t and t[0] == ".via_cost":
                via_cost = int(t[1])
        cost = 0
        for line in out.splitlines():
            t = line.split()
            if t and t[0] == "WL":
                cost += int(t[1]) + via_cost * int(t[3])

        summary.append(f"{case:6} cost {cost:4}   {seconds:5.2f} s   {err.strip()}")
        print(summary[-1])

    with open(os.path.join(results, "summary.txt"), "w") as f:
        f.write("\n".join(summary) + "\n")

    # The grader's own report, run on this repository.
    report, _ = run(["grade.py", "maze", "--sub", here], folder=handout)
    with open(os.path.join(results, "grade.txt"), "w") as f:
        f.write(report)
    print(report)


if __name__ == "__main__":
    main()

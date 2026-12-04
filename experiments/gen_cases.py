"""Generate extra test inputs into experiments/cases/.

  hidden-style cases (10 seeds each), shaped like the three hidden cases in the handout:
    block_S.txt  12 x 9,  5 nets, a block across the straight path, via cost 2
    many_S.txt   20 x 14, 13 nets, via cost 3, a few small blocks
    wall_S.txt   22 x 12, 8 nets, a wall on every layer at x = 11 with two 2-wide gaps
  scaling cases (3 seeds per size), to see how run time and labels grow:
    scale_N_S.txt  N x N grid, N // 2 nets, N // 5 small blocks, via cost 2

Pins are random, so some cases may have no legal solution at all.
Usage:  python gen_cases.py
"""

import os
import random

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases")


def make(W, H, via_cost, block_lines, n_nets, rng):
    blocked_xy = set()
    for line in block_lines:
        _, _, x1, y1, x2, y2 = line.split()
        for x in range(int(x1), int(x2) + 1):
            for y in range(int(y1), int(y2) + 1):
                blocked_xy.add((x, y))
    taken, nets = set(), []
    for i in range(n_nets):
        k = rng.choice((2, 2, 3, 4))                    # mostly 2-pin nets, some 3 and 4
        pins = []
        while len(pins) < k:
            p = (rng.randrange(W), rng.randrange(H))
            if p not in taken and p not in blocked_xy:  # pins sit on M1, so avoid every block
                taken.add(p)
                pins.append(p)
        nets.append(f".net N{i + 1} " + " ".join(f"{x} {y}" for x, y in pins))
    return [f".grid {W} {H}", f".via_cost {via_cost}"] + block_lines + nets


def write(name, lines):
    with open(os.path.join(OUT, name), "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    for s in range(10):
        rng = random.Random(s)
        write(f"block_{s}.txt", make(12, 9, 2, [".block 1 5 2 6 6"], 5, rng))
        blocks = []
        for _ in range(4):
            x, y = rng.randrange(2, 17), rng.randrange(2, 11)
            blocks.append(f".block {rng.choice('12')} {x} {y} {x + 1} {y + 1}")
        write(f"many_{s}.txt", make(20, 14, 3, blocks, 13, rng))
        wall = [".block * 11 0 11 2", ".block * 11 5 11 7", ".block * 11 10 11 11"]   # gaps y = 3-4, 8-9
        write(f"wall_{s}.txt", make(22, 12, 2, wall, 8, rng))
    for n in (10, 20, 30, 40, 60):
        for s in range(3):
            rng = random.Random(100 * n + s)
            blocks = []
            for _ in range(n // 5):
                x, y = rng.randrange(1, n - 2), rng.randrange(1, n - 2)
                blocks.append(f".block {rng.choice('123')} {x} {y} {x + 1} {y + 1}")
            write(f"scale_{n}_{s}.txt", make(n, n, 2, blocks, n // 2, rng))
    print("wrote", len(os.listdir(OUT)), "files to", OUT)


if __name__ == "__main__":
    main()

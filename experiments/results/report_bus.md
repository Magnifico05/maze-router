# Report items on bus.txt

## 1. Result

Total cost 232 = WL 150 + 2 x 41 vias (reference 232, bound 266.8).  
Net order that worked: N7 N1 N2 N3 N4 N5 N6 N8 N9, after 1 rip-up(s).  
Legal: yes

## 2. Via cost sweep

| VIA_COST | WL | vias | total cost | rip-ups |
|---|---|---|---|---|
| 1 | 133 | 35 | 168 | 0 |
| 2 | 150 | 41 | 232 | 1 |
| 5 | 150 | 41 | 355 | 1 |

## 3. DR3 (via spacing)

Same net order, DR3 off; only nets whose route changed are listed.

| net | cost with DR3 | cost without DR3 | extra cost from DR3 |
|---|---|---|---|
| N2 | 36 | 36 | 0 |
| N4 | 32 | 27 | 5 |
| N5 | 24 | 12 | 12 |
| N6 | 29 | 21 | 8 |
| N8 | 31 | 21 | 10 |
| N9 | 28 | 22 | 6 |

Total without DR3: 191 (with DR3: 232).  
Without DR3 the grader says: DR3: vias of N1 at (5, 8) and N9 at (4, 8) on cut 1-2 are too close

## 4. Grid points labelled per branch

| net | branch | Lee (run.py) | A* | A* / Lee |
|---|---|---|---|---|
| N7 | 1 | 515 | 234 | 45% |
| N1 | 1 | 498 | 29 | 6% |
| N1 | 2 | 499 | 36 | 7% |
| N2 | 1 | 484 | 54 | 11% |
| N2 | 2 | 485 | 19 | 4% |
| N2 | 3 | 486 | 238 | 49% |
| N3 | 1 | 451 | 18 | 4% |
| N4 | 1 | 443 | 80 | 18% |
| N4 | 2 | 445 | 63 | 14% |
| N4 | 3 | 446 | 53 | 12% |
| N5 | 1 | 413 | 226 | 55% |
| N6 | 1 | 391 | 22 | 6% |
| N6 | 2 | 392 | 200 | 51% |
| N8 | 1 | 362 | 105 | 29% |
| N9 | 1 | 306 | 158 | 52% |
| N9 | 2 | 307 | 34 | 11% |
| all | | 6923 | 1569 | 23% |

The grid has 576 points.

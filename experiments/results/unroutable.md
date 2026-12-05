# Which inputs can't be routed at all

From `prove_unroutable.py`. **impossible** is a proof: the pins that must leave their row on M1
can't all get a via spot without sharing M1 wire or breaking DR3. **not ruled out** proves nothing.

| Input | Result | Why (the groups that can't all fit: net, pins in row y, possible via x) |
|---|---|---|
| open | not ruled out |  |
| block | not ruled out |  |
| tree | not ruled out |  |
| multi | not ruled out |  |
| bus | not ruled out |  |
| block_0 | not ruled out |  |
| block_1 | not ruled out |  |
| block_2 | not ruled out |  |
| block_3 | not ruled out |  |
| block_4 | not ruled out |  |
| block_5 | not ruled out |  |
| block_6 | not ruled out |  |
| block_7 | not ruled out |  |
| block_8 | impossible | N2 x=8 y=3 via x 7..8; N5 x=10 y=4 via x 7..10; N4 x=11 y=4 via x 11..11; N3 x=9 y=3 via x 9..11 |
| block_9 | not ruled out |  |
| many_0 | impossible | N1 x=18 y=3 via x 18..19; N11 x=18 y=4 via x 18..19 |
| many_1 | impossible | N2 x=1 y=7 via x 1..1; N5 x=0 y=7 via x 0..0 |
| many_2 | impossible | N5 x=19 y=9 via x 12..19; N7 x=18 y=10 via x 18..19; N4 x=15 y=10 via x 15..15; N2 x=14 y=10 via x 12..14 |
| many_3 | impossible | N6 x=1 y=6 via x 1..1; N13 x=0 y=6 via x 0..0 |
| many_4 | undecided |  |
| many_5 | not ruled out |  |
| many_6 | not ruled out |  |
| many_7 | impossible | N6 x=1 y=10 via x 0..1; N9 x=1 y=11 via x 0..1 |
| many_8 | impossible | N11 x=3 y=12 via x 3..3; N12 x=4 y=12 via x 4..4 |
| many_9 | impossible | N4 x=19 y=11 via x 19..19; N8 x=18 y=12 via x 18..19 |
| scale_10_0 | not ruled out |  |
| scale_10_1 | impossible | N5 x=0 y=6 via x 0..0; N3 x=1 y=6 via x 1..1 |
| scale_10_2 | not ruled out |  |
| scale_20_0 | not ruled out |  |
| scale_20_1 | not ruled out |  |
| scale_20_2 | not ruled out |  |
| scale_30_0 | not ruled out |  |
| scale_30_1 | not ruled out |  |
| scale_30_2 | not ruled out |  |
| scale_40_0 | not ruled out |  |
| scale_40_1 | not ruled out |  |
| scale_40_2 | not ruled out |  |
| scale_60_0 | not ruled out |  |
| scale_60_1 | not ruled out |  |
| scale_60_2 | not ruled out |  |
| wall_0 | not ruled out |  |
| wall_1 | not ruled out |  |
| wall_2 | not ruled out |  |
| wall_3 | not ruled out |  |
| wall_4 | not ruled out |  |
| wall_5 | impossible | N3 x=19 y=2 via x 19..19; N1 x=18 y=2 via x 18..18 |
| wall_6 | impossible | N2 x=21 y=7 via x 20..21; N4 x=20 y=6 via x 20..21 |
| wall_7 | impossible | N4 x=17 y=5 via x 14..21; N1 x=21 y=6 via x 21..21; N7 x=20 y=6 via x 18..20; N6 x=17 y=6 via x 13..19; N7 x=12 y=6 via x 12..16; N1 x=13 y=5 via x 12..16 |
| wall_8 | not ruled out |  |
| wall_9 | not ruled out |  |

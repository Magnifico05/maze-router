# AI use

One entry per commit.

## Rip-up and re-route (2026-12-04)
Claude Opus 5.5 was used on 12/4/2026: asked to review the `route_all()` implementation
and to help test it with hidden-style test cases.

## Drawing and test script (2026-12-04)
Claude Opus 5.5 was used on 12/4/2026: asked to write the SVG drawing code
(`draw()`, `parse_routes()` and the svg helpers) and make the picture clear and readable,
to fix a bug where routes saved by PowerShell (UTF-16) could not be drawn, and to write
`test_all.py`, which routes and draws every public case into `results/`.
I reviewed and tested the output with the grader (50/50).


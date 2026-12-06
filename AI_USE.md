# AI use

One entry per commit.

## Parser and search (2026-11-24)
Claude Opus 5.5 was used on 11/24/2026: asked to go through the handout with me and explain
the Lee algorithm, to write the parser and the support functions, and to check that my
implementation works.

## Branches and trees (2026-11-26)
Claude Opus 5.5 was used on 11/26/2026: asked to help finish the branch and tree logic,
to test it on the core cases, and to check that it works in general.

## Rip-up and re-route (2026-12-04)
Claude Opus 5.5 was used on 12/4/2026: asked to review the `route_all()` implementation
and to help test it with hidden-style test cases.

## Drawing and test script (2026-12-04)
Claude Opus 5.5 was used on 12/4/2026: asked to write the SVG drawing code
(`draw()`, `parse_routes()` and the svg helpers) and make the picture clear and readable,
to fix a bug where routes saved by PowerShell (UTF-16) could not be drawn, and to write
`test_all.py`, which routes and draws every public case into `results/`.
I reviewed and tested the output with the grader (50/50).


## Experiments (2026-12-05)
Claude Opus 5.5 was used on 12/5/2026: asked to write the experiments folder:
A* search and PathFinder (negotiated congestion) as alternatives to my Lee router,
a generator for hidden-style and scaling test cases, a script for the four bus.txt
report items, and a script comparing the three methods on the same inputs.
I chose the alternatives, reviewed the code and checked every result with the course grader.

## Viewer and unroutable proof (2026-12-05)
Claude Opus 5.5 was used on 12/5/2026: asked to write an interactive step-by-step viewer
(`viewer_app.py` + `viewer_app.html`) that shows Lee, A* and PathFinder routing any case,
or a grid I draw myself, using the real router code; and to write `prove_unroutable.py`,
which proves that the test cases my router fails have no legal routing at all.
I tested the viewer on every case and checked every routing with the course grader.

## Slides, presentation and README (2026-12-05)
Claude Opus 5.5 was used on 12/5/2026: asked to write the scripts that build the full deck
and the presentation (`slides/make_figures.py`, `slides/build_slides.py`) and their figures,
to lay the slides out following the handout's outline, to cite my references correctly, to rewrite the README with how to run everything and what every file does, and to export `slides.pdf` and `presentation.pdf`.
I chose which slides go in the presentation, edited it myself, and reviewed every slide.

## Hidden tests and final talk (2026-12-06)
Claude Opus 5.5 was used on 12/6/2026: asked to run the hidden tests released today with my
router and save the outputs and pictures, to add the hidden results to the slides and the README,
and to shorten the presentation to 5 minutes for the new time limit.

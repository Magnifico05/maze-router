"""Build the two decks: slides.pptx (full deck) and presentation.pptx (10-minute talk).

Usage (from maze-router/):  python slides/make_figures.py HANDOUT   (once, makes slides/fig/)
                            python slides/build_slides.py
Numbers come from results/ and experiments/results/, so rerun after the experiments change.
Open the .pptx files in PowerPoint and export them to PDF (slides.pdf, presentation.pdf).
"""

import os
import re

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "slides", "fig")
OUT = os.path.join(ROOT, "slides")

AUTHOR = "Ali Mohamed Khattab"
REPO = "github.com/Magnifico05/maze-router"
MACHINE = "AMD Ryzen 7 7435HS laptop, 16 GB RAM, Windows 11, Python 3.13"

NAVY, COPPER, TEAL = "14213D", "C8702A", "1F7A8C"
INK, MUTED, LIGHT, LINE = "1F2933", "5B6770", "EEF2F6", "D5DBE1"
GREEN, RED, WHITE = "2E7D32", "B42318", "FFFFFF"
LEE, ASTAR, PF = "2F6FD6", "F58231", "3CB44B"
HEAD, BODY, MONO = "Cambria", "Calibri", "Courier New"


def rgb(h):
    return RGBColor.from_string(h)


# ---------------------------------------------------------------------------
# Numbers from the result files
# ---------------------------------------------------------------------------

def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def compare_rows():
    """compare.md rows: input, grid, nets, method, routed, cost, labelled, time, notes."""
    rows = []
    for line in read("experiments/results/compare.md").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 9 and cells[0] not in ("input", "---") and not cells[0].startswith("-"):
            rows.append(cells)
    return rows


def scaling():
    """Average labelled points and seconds per grid size, for each method (routed inputs only)."""
    out = {}
    for inp, grid, nets, method, routed, cost, lab, sec, notes in compare_rows():
        m = re.match(r"scale_(\d+)_", inp)
        if not m or routed != "yes":
            continue
        d = out.setdefault(int(m.group(1)), {}).setdefault(method, {"lab": [], "sec": []})
        if lab != "-":
            d["lab"].append(int(lab))
        d["sec"].append(float(sec))
    avg = lambda v: sum(v) / len(v) if v else 0
    return {n: {m: (avg(d["lab"]), avg(d["sec"])) for m, d in ms.items()} for n, ms in sorted(out.items())}


def summary_rows():
    rows = []
    for line in read("experiments/results/compare_summary.md").splitlines()[2:]:
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 5:
            rows.append(c)
    return rows


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

class Deck:
    def __init__(self, footer):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.footer = footer
        self.n = 0
        self.sections = []          # names shown in the small navigation line above each title
        self.section = None         # the current one

    def slide(self, title=None, dark=False, notes=None):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])        # blank
        self.n += 1
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(NAVY if dark else WHITE)
        if title and not dark and self.section:
            runs = []
            for i, name in enumerate(self.sections):
                here = name == self.section
                runs.append((f"{i + 1}  {name.upper()}", {"bold": here, "colour": COPPER if here else "B4BCC5"}))
                if i < len(self.sections) - 1:
                    runs.append(("      ", {}))
            text(s, [runs], 0.6, 0.32, 12.1, 0.3, size=11)
        if title:
            text(s, title, 0.6, 0.62, 12.1, 0.7, size=28, bold=True, font=HEAD,
                 colour=WHITE if dark else NAVY, anchor=MSO_ANCHOR.MIDDLE)
        if not dark:
            text(s, self.footer, 0.6, 7.02, 9, 0.3, size=10, colour=MUTED)
            text(s, str(self.n), 11.9, 7.02, 0.8, 0.3, size=10, colour=MUTED, align=PP_ALIGN.RIGHT)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def save(self, name):
        self.prs.save(os.path.join(OUT, name))
        print("wrote", name, "-", self.n, "slides")


def text(s, content, x, y, w, h, size=16, bold=False, colour=INK, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bullets=False, space=6, italic=False):
    """content: a string, or a list of paragraphs; a paragraph is a string or a list of
    (text, {"bold":..,"colour":..,"font":..}) runs."""
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    paras = content if isinstance(content, list) else [content]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        runs = para if isinstance(para, list) else [(para, {})]
        if bullets:
            runs = [("•  ", {"colour": COPPER, "bold": True})] + list(runs)
        for t, o in runs:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.italic = o.get("italic", italic)
            r.font.name = o.get("font", font)
            r.font.color.rgb = rgb(o.get("colour", colour))
    return box


def box(s, x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(1.25)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    return sh


def card(s, x, y, w, h, head, body, head_colour=NAVY, size=14, fill=LIGHT):
    box(s, x, y, w, h, fill=fill)
    text(s, head, x + 0.2, y + 0.15, w - 0.4, 0.45, size=17, bold=True, colour=head_colour, font=HEAD)
    text(s, body, x + 0.2, y + 0.65, w - 0.4, h - 0.8, size=size, bullets=isinstance(body, list))


def stat(s, x, y, w, number, label, colour=COPPER, size=44, label_colour=MUTED):
    text(s, number, x, y, w, 0.9, size=size, bold=True, colour=colour, font=HEAD)
    text(s, label, x, y + 0.85, w, 0.6, size=14, colour=label_colour)


def picture(s, name, x, y, w, h, align="center"):
    """Fit an image into the box, keeping its shape."""
    path = os.path.join(FIG, name)
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    s.shapes.add_picture(path, Inches(px), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    return px, y + (h - ph) / 2, pw, ph


def code(s, content, x, y, w, h, size=13):
    box(s, x, y, w, h, fill="1E2430", radius=0.03)
    text(s, content.split("\n"), x + 0.2, y + 0.15, w - 0.4, h - 0.3, size=size, font=MONO, colour="E8ECF1", space=0)


def table(s, rows, x, y, w, col_w=None, size=13, head_fill=NAVY, highlight=None, row_h=0.36):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows))).table
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        t.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.text = str(val)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            f = (p.runs[0] if p.runs else p.add_run()).font
            f.size, f.name = Pt(size), BODY
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = rgb(head_fill)
                f.bold, f.color.rgb = True, rgb(WHITE)
            else:
                hl = highlight and highlight(r, row)
                cell.fill.fore_color.rgb = rgb("FCEBD9" if hl else (WHITE if r % 2 else "F5F7F9"))
                f.color.rgb = rgb(INK)
                f.bold = bool(hl)
    return t


def chart(s, kind, cats, series, x, y, w, h, colours, title=None, y_title=None, x_title=None,
          labels=False, legend=True, number_format="0", gap=60):
    data = CategoryChartData()
    data.categories = cats
    for name, vals in series:
        data.add_series(name, vals)
    gf = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data)
    c = gf.chart
    c.font.size, c.font.name = Pt(12), BODY
    c.font.color.rgb = rgb(INK)
    c.has_title = bool(title)
    if title:
        c.chart_title.text_frame.text = title
        r = c.chart_title.text_frame.paragraphs[0].runs[0]
        r.font.size, r.font.bold = Pt(14), True
    c.has_legend = legend and len(series) > 1
    if c.has_legend:
        c.legend.position = XL_LEGEND_POSITION.TOP
        c.legend.include_in_layout = False
        c.legend.font.size = Pt(12)
    for i, ser in enumerate(c.plots[0].series):
        col = rgb(colours[i % len(colours)])
        if kind in (XL_CHART_TYPE.LINE_MARKERS, XL_CHART_TYPE.LINE):
            ser.format.line.color.rgb = col
            ser.format.line.width = Pt(2.75)
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = col
            ser.marker.format.line.color.rgb = col
            ser.smooth = False
        else:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
    if kind in (XL_CHART_TYPE.COLUMN_CLUSTERED, XL_CHART_TYPE.BAR_CLUSTERED):
        c.plots[0].gap_width = gap
        c.plots[0].overlap = -10
    if labels:
        pl = c.plots[0]
        pl.has_data_labels = True
        pl.data_labels.font.size = Pt(11)
        pl.data_labels.number_format = number_format
        pl.data_labels.number_format_is_linked = False
        if kind != XL_CHART_TYPE.LINE_MARKERS:
            pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    va = c.value_axis
    va.minimum_scale = 0
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("E3E7EB")
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.number_format = number_format
    va.tick_labels.number_format_is_linked = False
    ca = c.category_axis
    ca.tick_labels.font.size = Pt(11)
    ca.format.line.color.rgb = rgb("B0B8C1")
    for axis, t in ((va, y_title), (ca, x_title)):
        if t:
            axis.has_title = True
            axis.axis_title.text_frame.text = t
            r = axis.axis_title.text_frame.paragraphs[0].runs[0]
            r.font.size, r.font.bold = Pt(12), False
    return c


def arrow(s, x1, y1, x2, y2, colour=MUTED):
    ln = s.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = rgb(colour)
    ln.line.width = Pt(2)
    ln.line._get_or_add_ln().append(_arrow_head())
    return ln


def _arrow_head():
    from pptx.oxml.ns import qn
    from lxml import etree
    e = etree.SubElement(etree.Element("dummy"), qn("a:tailEnd"))
    e.set("type", "triangle")
    return e


def flow(s, steps, x, y, w, h, colours=None, size=14):
    """Boxes left to right joined by arrows."""
    n, gap = len(steps), 0.45
    bw = (w - gap * (n - 1)) / n
    for i, (head, body) in enumerate(steps):
        bx = x + i * (bw + gap)
        col = (colours or [NAVY])[i % len(colours or [NAVY])]
        box(s, bx, y, bw, h, fill=col)
        text(s, head, bx + 0.12, y + 0.12, bw - 0.24, 0.5, size=size + 2, bold=True, colour=WHITE, font=HEAD)
        text(s, body, bx + 0.12, y + 0.62, bw - 0.24, h - 0.7, size=size, colour=WHITE)
        if i < n - 1:
            arrow(s, bx + bw + 0.05, y + h / 2, bx + bw + gap - 0.05, y + h / 2)


# ---------------------------------------------------------------------------
# Slides (each function adds one slide; both decks reuse them)
# ---------------------------------------------------------------------------

def s_title(d, subtitle, notes=None):
    s = d.slide(dark=True, notes=notes)
    text(s, "CSCE 3304 Digital Design II  ·  Project 2  ·  Option 4", 0.8, 0.45, 11.5, 0.5, size=16, colour="AFC3D9")
    picture(s, "title_word.png", 0.5, 1.0, 12.33, 2.7)
    text(s, [[("Routed by run.py: ", {"colour": COPPER, "bold": True}),
              ("11 nets around letters blocked on all three layers, 0 rip-ups.", {"colour": "AFC3D9"})]],
         0.8, 3.75, 11.7, 0.4, size=12, italic=True, align=PP_ALIGN.RIGHT)
    text(s, "A three-layer maze router", 0.8, 4.3, 11.5, 1.0, size=44, bold=True, font=HEAD, colour=WHITE)
    text(s, subtitle, 0.8, 5.25, 11.5, 0.6, size=20, colour=COPPER)
    text(s, f"{AUTHOR}   ·   {REPO}   ·   Fall 2026", 0.8, 6.2, 11.5, 0.5, size=16, colour="AFC3D9")


def s_why(d, notes=None):
    s = d.slide("Why it matters: every connection on a chip must become real wire", notes=notes)
    flow(s, [("Placement", "every cell and pin gets a position"),
             ("Global routing", "each net gets a rough corridor through coarse tiles"),
             ("Detailed routing", "exact wires and vias on a grid of tracks, obeying design rules"),
             ("Sign-off", "DRC, timing, parasitics")],
         0.6, 1.6, 12.1, 2.0, colours=[MUTED, TEAL, COPPER, MUTED])
    w = (12.1 - 2 * 0.25) / 3
    for i, (head, col, body) in enumerate((
            ("Where it fits", TEAL,
             ["Detailed routing: exact wires on the metal layers and vias between them",
              "Lee's search always finds the cheapest path if one exists",
              "Used for the hard nets that faster routers leave behind"]),
            ("Why the result matters", COPPER,
             ["Every net must become real metal: one unrouted net and the chip can't be made",
              "Longer wires mean more delay and power",
              "Each via adds resistance and is a likely defect spot, so fewer vias is better"]),
            ("Why it is hard", NAVY,
             ["The rules come from manufacturing: one broken rule fails the DRC check",
              "Nets compete for the same tracks: the first nets can wall in the last",
              "So net order matters, and some nets must be ripped up and routed again"]))):
        x = 0.6 + i * (w + 0.25)
        box(s, x, 4.0, w, 2.8, fill=LIGHT)
        box(s, x, 4.0, w, 0.1, fill=col, shape=MSO_SHAPE.RECTANGLE)
        text(s, head, x + 0.2, 4.2, w - 0.4, 0.45, size=17, bold=True, colour=col, font=HEAD)
        text(s, body, x + 0.2, 4.7, w - 0.4, 2.05, size=13, bullets=True)


def s_model(d, notes=None):
    s = d.slide("Three layers with fixed directions: every turn needs a via", notes=notes)
    picture(s, "open.png", 0.5, 1.4, 7.6, 3.9)
    text(s, "open.txt routed by run.py: the net climbs to M2 to turn, and back down to M1",
         0.6, 5.35, 7.4, 0.5, size=12, colour=MUTED, italic=True)
    card(s, 8.4, 1.4, 4.35, 2.55, "The grid",
         ["Point = (x, y, layer), layers M1, M2, M3",
          "M1 and M3 run east-west, M2 north-south",
          "A via joins (x, y, l) and (x, y, l ± 1)",
          "Pins are on M1; blocks are forbidden"])
    box(s, 8.4, 4.2, 4.35, 2.55, fill=NAVY)
    text(s, "Cost of a routing", 8.6, 4.35, 4, 0.45, size=17, bold=True, colour=WHITE, font=HEAD)
    text(s, "WL + VIA_COST × vias", 8.6, 4.85, 4, 0.7, size=26, bold=True, colour=COPPER, font=HEAD)
    text(s, "WL = wire steps (cost 1 each). A via costs VIA_COST (2 in bus.txt).",
         8.6, 5.6, 4, 1.0, size=14, colour=WHITE)


def s_rules(d, notes=None):
    s = d.slide("Three design rules decide which moves are legal", notes=notes)
    picture(s, "design_rules.png", 0.5, 1.3, 12.3, 3.7)
    cols = [("DR1  one net per point", "A point belongs to at most one net. Other nets' pins are blocked even before they are routed."),
            ("DR2  preferred direction", "No wrong-way steps. To change direction a wire must change layer, so every turn costs vias."),
            ("DR3  via spacing", "Vias of different nets on the same cut need Chebyshev distance ≥ 2: no via in the 3 × 3 square around another net's via.")]
    for i, (h, b) in enumerate(cols):
        card(s, 0.6 + i * 4.1, 5.05, 3.9, 1.8, h, b, size=13)


def s_formats(d, notes=None):
    s = d.slide("Input is a text netlist; output lists every branch point by point", notes=notes)
    text(s, "Input (tree.txt)", 0.6, 1.35, 6, 0.4, size=16, bold=True, colour=TEAL)
    lines = [l for l in read_handout_case("tree.txt").splitlines() if not l.startswith("#")]
    code(s, "\n".join(lines), 0.6, 1.8, 5.9, 2.1, size=15)
    text(s, [".grid W H  ·  .via_cost V",
             ".block L x1 y1 x2 y2   (L = 1, 2, 3 or * for all)",
             ".net NAME x1 y1 x2 y2 …  pins in join order"], 0.6, 4.1, 5.9, 1.4, size=14, bullets=True)
    text(s, "Output (python run.py route open.txt)", 6.9, 1.35, 6, 0.4, size=16, bold=True, colour=TEAL)
    out = read("results/open.out").strip().split("\n")
    code(s, "\n".join(out[:14] + (["…"] if len(out) > 15 else []) + out[-1:]), 6.9, 1.8, 5.8, 4.9, size=13)
    text(s, ["Per net: one BRANCH per pin after the first, from a tree point to the new pin",
             "Last line: totals, WL n VIAS v"], 0.6, 5.5, 5.9, 1.3, size=14, bullets=True)


def read_handout_case(name):
    for base in ("../option4_maze/option4_maze/tests/maze/visible", "../../option4_maze/option4_maze/tests/maze/visible"):
        p = os.path.join(ROOT, base, name)
        if os.path.exists(p):
            return open(p).read().strip()
    return "(missing " + name + ")"


def s_lee(d, notes=None):
    s = d.slide("Lee's wave labels each point with its cheapest cost", notes=notes)
    picture(s, "block.png", 0.4, 1.3, 7.9, 3.7)
    text(s, "block.txt by run.py: blocks cover M1 and M2, so the cheapest route climbs to M3 (WL 7, 4 vias, cost 15)",
         0.6, 5.0, 7.6, 0.6, size=12, colour=MUTED, italic=True)
    steps = [("1  Wave", "Start: tree points get label 0. Repeatedly finish the cheapest waiting point and offer each neighbour label + move cost."),
             ("2  Stop", "When the heap is empty, every reachable point holds its minimum cost from the tree."),
             ("3  Trace back", "From the pin, step to a neighbour whose label + move cost equals the current label, until label 0.")]
    for i, (h, b) in enumerate(steps):
        card(s, 8.55, 1.3 + i * 1.85, 4.2, 1.7, h, b, size=13)


def s_search(d, notes=None):
    s = d.slide("Dijkstra on (x, y, layer), with the rules inside the moves", notes=notes)
    table(s, [["rule", "how it enters the search"],
              ["DR1  one net per point", "other nets' points and pins are in the blocked set"],
              ["DR2  preferred direction", "a layer only offers steps in its own direction"],
              ["DR3  via spacing", "the 3 × 3 square around each routed via is in bad_vias"]],
          0.6, 1.45, 7.7, col_w=[2.6, 5.1], size=14, row_h=0.6)
    card(s, 8.6, 1.45, 4.15, 2.4, "Data structures",
         ["label: dict point → cost", "heap of (cost, point)", "blocked, bad_vias: sets"], size=14)
    code(s, "def legal_moves(p, blocked, bad_vias, W, H, via_cost):\n"
            "    x, y, l = p\n"
            "    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):      # N, E, S, W\n"
            "        q = (x + dx, y + dy, l)\n"
            "        if (dx != 0) == HORIZONTAL[l] and inside(q) and q not in blocked:\n"
            "            out.append((q, 1))                            # wire step (DR2)\n"
            "    for dl in (1, -1):                                    # Up, Down\n"
            "        q, cut = (x, y, l + dl), min(l, l + dl)\n"
            "        if 1 <= l + dl <= 3 and q not in blocked and (x, y, cut) not in bad_vias:\n"
            "            out.append((q, via_cost))                     # via (DR3)", 0.6, 4.2, 12.15, 2.6, size=13)
    text(s, "Simplified from run.py", 10.3, 6.45, 2.3, 0.3, size=10, colour="AFB8C1", align=PP_ALIGN.RIGHT)


def s_trace(d, notes=None):
    s = d.slide("A fixed neighbour order makes the trace-back unique", notes=notes)
    order = [("N", "y + 1"), ("E", "x + 1"), ("S", "y − 1"), ("W", "x − 1"), ("Up", "l + 1"), ("Down", "l − 1")]
    for i, (a, b) in enumerate(order):
        x = 0.6 + i * 2.05
        box(s, x, 1.5, 1.8, 1.3, fill=COPPER if i < 4 else TEAL)
        text(s, a, x, 1.55, 1.8, 0.7, size=28, bold=True, colour=WHITE, align=PP_ALIGN.CENTER, font=HEAD)
        text(s, b, x, 2.2, 1.8, 0.5, size=14, colour=WHITE, align=PP_ALIGN.CENTER)
        if i < 5:
            arrow(s, x + 1.82, 2.15, x + 2.03, 2.15)
    card(s, 0.6, 3.2, 6.0, 3.5, "The rule",
         ["Start at the new pin, with its label L",
          "Try neighbours in the order N, E, S, W, Up, Down",
          "Take the first legal one whose label + move cost = L",
          "Stop at the first point with label 0 (a tree point)"], size=15)
    card(s, 6.85, 3.2, 5.9, 3.5, "Why it matters",
         ["Many paths can have the same cost; the order picks one",
          "The core cases check the points exactly, so the order must match the handout",
          "run.py passes all three core cases point for point (open, block, tree)"], size=15)


def s_multipin(d, notes=None):
    s = d.slide("Multi-pin nets grow as a tree, one branch per pin", notes=notes)
    picture(s, "tree.png", 0.4, 1.3, 7.9, 4.2)
    text(s, "tree.txt by run.py: 4 pins, 3 branches; the second branch splits off the middle of the first, at (6, 1)",
         0.6, 5.5, 7.6, 0.6, size=12, colour=MUTED, italic=True)
    card(s, 8.55, 1.3, 4.2, 5.4, "route_net",
         ["tree = {first pin}",
          "For each next pin: search from ALL tree points at once (all get label 0)",
          "The branch may leave the tree anywhere, so it can split off an earlier branch",
          "Pins that have not joined yet are blocked, so a branch never runs through them",
          "Add the branch to the tree; repeat"], size=14)


def s_ripup(d, notes=None):
    s = d.slide("Rip-up and re-route: move the net that failed to the front", notes=notes)
    flow(s, [("Try an order", "Route nets one by one (file order first)"),
             ("A net fails", "No path exists: the earlier nets walled it in"),
             ("Move it first", "Rip up everything; the failed net goes to the front of the order"),
             ("Seen before?", "If the new order repeats, shuffle nets and pin orders (seeded random)")],
         0.6, 1.5, 12.1, 2.1, colours=[TEAL, RED, COPPER, NAVY])
    card(s, 0.6, 4.05, 5.9, 2.7, "Why move-to-front",
         ["A net that fails is short of room; routed first, it gets the space it needs",
          "Simple, and cheap: one full re-route per try",
          "On multi.txt it needs 6 rip-ups, on bus.txt only 1"], size=14)
    card(s, 6.8, 4.05, 5.9, 2.7, "When it stops",
         ["Every net routed: print the routing",
          "Or after 100 s (TIME_LIMIT): report failure",
          "Every rip-up and the order that worked go to stderr",
          "random.Random(1): the same input always gives the same result"], size=14)


def s_complexity(d, notes=None):
    s = d.slide("One branch is O(N log N), and Lee labels most of the grid", notes=notes)
    stat(s, 0.6, 1.4, 3.8, "N = 3WH", "grid points (576 for bus.txt)", colour=NAVY)
    stat(s, 4.6, 1.4, 4.2, "O(N log N)", "one branch: each point leaves the heap once", colour=COPPER)
    stat(s, 9.0, 1.4, 3.8, "~75 %", "of bus's grid labelled per branch on average", colour=TEAL)
    card(s, 0.6, 3.2, 5.9, 3.5, "Whole routing",
         ["One search per branch: B branches cost O(B · N log N)",
          "Each rip-up repeats all of it, so the time grows with the number of tries",
          "bus.txt: 16 branches × ~430 labelled points ≈ 6,900 labels per try"], size=14)
    card(s, 6.8, 3.2, 5.9, 3.5, "Why Lee labels so much",
         ["Lee does not know where the target is: the wave spreads in every direction",
          "It labels until the heap is empty, so it pays for the whole grid every time",
          "A directed search (A*) can stop early: see the alternatives"], size=14)


def s_report1(d, notes=None):
    s = d.slide("Report 1: bus.txt routes at cost 232, exactly the reference", notes=notes)
    stat(s, 0.6, 1.3, 2.6, "232", "total cost (reference 232, bound 266.8)")
    stat(s, 3.4, 1.3, 2.2, "150", "wirelength", colour=NAVY)
    stat(s, 5.6, 1.3, 2.0, "41", "vias (× 2 = 82)", colour=NAVY)
    stat(s, 7.7, 1.3, 2.0, "1", "rip-up", colour=TEAL)
    stat(s, 9.7, 1.3, 3.0, "0.13 s", "run time", colour=TEAL)
    picture(s, "bus.png", 0.5, 2.85, 12.3, 3.75)
    text(s, "Order that worked: N7 N1 N2 N3 N4 N5 N6 N8 N9  (file order failed on N7)   ·   python run.py route bus.txt, then run.py draw",
         0.6, 6.62, 12.1, 0.35, size=12, colour=MUTED, italic=True)


def s_report2(d, notes=None):
    s = d.slide("Report 2: a higher via cost cannot remove vias that turns need", notes=notes)
    table(s, [["VIA_COST", "WL", "vias", "total cost", "rip-ups"],
              ["1", "133", "35", "168", "0"], ["2", "150", "41", "232", "1"], ["5", "150", "41", "355", "1"]],
          0.6, 1.45, 5.6, col_w=[1.3, 1.0, 1.0, 1.3, 1.0], size=15, row_h=0.45,
          highlight=lambda r, row: row[0] == "2")
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, ["VIA_COST 1", "VIA_COST 2", "VIA_COST 5"],
          [("WL", (133, 150, 150)), ("vias", (35, 41, 41))], 6.6, 1.3, 6.1, 3.5, [NAVY, COPPER],
          title="bus.txt: WL and vias against via cost", y_title="count", labels=True)
    card(s, 0.6, 3.6, 5.6, 3.2, "The trade-off",
         ["Cheap vias (1): the router may climb layers freely; with a different order it finds 35 vias and less wire",
          "At 2 and 5 the routes are identical: each via is needed to turn, so nothing cheaper exists",
          "Higher via cost only raises the bill"], size=14)
    text(s, "Each row: python run.py route bus.txt with .via_cost changed (experiments/report_bus.py)",
         6.6, 5.0, 6.1, 0.6, size=12, colour=MUTED, italic=True)


def s_report3(d, notes=None):
    s = d.slide("Report 3: DR3 forces N9 around N1's via, at +6 cost", notes=notes)
    text(s, "DR3 off: N9 drops to M1 at (4, 8), right next to N1's via at (5, 8). The grader rejects it.",
         0.6, 1.25, 12.1, 0.4, size=15, bold=True, colour=RED)
    picture(s, "bus_dr3_off_crop.png", 0.5, 1.65, 12.3, 1.7)
    text(s, "DR3 on (run.py): N9 goes west on M3 and comes down at x = 0 instead: WL 16, 6 vias (was WL 12, 5 vias).",
         0.6, 3.45, 12.1, 0.4, size=15, bold=True, colour=GREEN)
    picture(s, "bus_dr3_on_crop.png", 0.5, 3.85, 12.3, 1.7)
    table(s, [["net", "N4", "N5", "N6", "N8", "N9", "total"], ["extra cost from DR3", "+5", "+12", "+8", "+10", "+6", "191 → 232"]],
          0.6, 5.85, 8.6, col_w=[2.3, 0.9, 0.9, 0.9, 0.9, 0.9, 1.8], size=13)
    text(s, "Same net order with DR3 switched off in experiments/common.py; rows y = 6…11 shown.",
         9.4, 5.85, 3.3, 0.8, size=12, colour=MUTED, italic=True)


def s_report4(d, notes=None):
    s = d.slide("Report 4: A* labels only 23 % of the points Lee labels", notes=notes)
    rows = [l for l in read("experiments/results/report_bus.md").split("## 4.")[1].splitlines() if l.startswith("| N")]
    cats, lee, ast = [], [], []
    for r in rows:
        c = [x.strip() for x in r.strip("|").split("|")]
        cats.append(f"{c[0]}.{c[1]}")
        lee.append(int(c[2]))
        ast.append(int(c[3]))
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cats, [("Lee (run.py)", lee), ("A*", ast)],
          0.5, 1.3, 8.4, 5.4, [LEE, ASTAR], title="bus.txt: grid points labelled per branch (net.branch)",
          y_title="points labelled", x_title="branch, in routing order", gap=40)
    stat(s, 9.2, 1.5, 3.5, "6,923", "points labelled by Lee, all 16 branches", colour=LEE)
    stat(s, 9.2, 3.0, 3.5, "1,569", "by A* on the same branches", colour=ASTAR)
    text(s, ["Same cost on every branch", "A* helps most when the pin is near the tree (N1.1: 498 → 29)",
             "It helps least when a detour is needed (N5.1: 413 → 226)"],
         9.2, 4.6, 3.6, 2.2, size=14, bullets=True)


def hidden_rows():
    """(name, nets, grid, via cost, WL, vias, cost, reference, time, rip-ups) from results/hidden/summary.txt."""
    out = []
    for line in read("results/hidden/summary.txt").splitlines():
        p = line.split()
        ref = line.split("'ref_cost': ")[1].split("}")[0]
        out.append((p[0], p[4], p[2], p[7], p[9], p[11], p[13], ref, line.split("time ")[1].split()[0],
                    line.split("rip-ups: ")[1].split()[0]))
    return out


def s_results(d, notes=None):
    s = d.slide("All eight cases pass, the hidden ones too; the grader scores 50 / 50", notes=notes)
    rows = [["case", "what it checks", "our cost", "reference", "bound", "rip-ups", "time"]]
    times = {}
    for line in read("results/summary.txt").splitlines():
        p = line.split()
        times[p[0]] = (p[2], p[3], line.split("rip-ups:")[1].split()[0])
    ref = {"open": ("14", "exact"), "block": ("15", "exact"), "tree": ("20", "exact"), "multi": ("130", "149.5"), "bus": ("232", "266.8")}
    what = {"open": "core: one open net", "block": "core: blocks force M3", "tree": "core: 4-pin tree",
            "multi": "full: 6 nets, rip-up", "bus": "full: 9 nets, DR3"}
    for n in ("open", "block", "tree", "multi", "bus"):
        rows.append([n + ".txt", what[n], times[n][0], ref[n][0], ref[n][1], times[n][2], times[n][1] + " s"])
    for n, nets, grid, v, wl, vias, cost, r, t, rip in hidden_rows():
        rows.append([n + ".txt", f"hidden: {nets} nets, {grid.replace('x', ' × ')}", cost, r,
                     f"{1.15 * int(r):.2f}".rstrip("0").rstrip("."), rip, t + " s"])
    table(s, rows, 0.6, 1.35, 8.3, col_w=[1.2, 2.3, 1.0, 1.1, 0.9, 0.9, 0.9], size=13, row_h=0.42,
          highlight=lambda r, row: row[1].startswith("hidden"))
    text(s, "Core cases must match the expected points exactly; full cases must be legal and within 1.15 × the reference. "
            "Hidden cases: the tests released on December 6, run with grade.py.",
         0.6, 5.3, 8.3, 0.8, size=12, colour=MUTED, italic=True)
    text(s, "Run times on " + MACHINE + ".", 0.6, 6.15, 8.3, 0.5, size=12, colour=MUTED, italic=True)
    box(s, 9.2, 1.35, 3.55, 2.6, fill=NAVY)
    text(s, "50 / 50", 9.4, 1.55, 3.2, 0.9, size=44, bold=True, colour=COPPER, font=HEAD)
    text(s, "grade.py maze with the hidden tests: 10 / 10 checks pass", 9.4, 2.55, 3.2, 1.2, size=14, colour=WHITE)
    card(s, 9.2, 4.2, 3.55, 2.55, "Reference cost, exactly",
         "All five full cases (multi, bus, wall, dense, channel) land on the reference cost: none of the 15 % slack is used.", size=14)


def s_unroutable(d, notes=None):
    s = d.slide("What fails: 12 generated inputs, all provably unroutable", notes=notes)
    table(s, [["inputs (experiments/cases)", "routed by run.py", "failed", "proven unroutable"],
              ["block_0-9  (12 × 9, like hidden 1)", "9", "1", "1"],
              ["many_0-9  (20 × 14, 13 nets, like hidden 2)", "3", "7", "7"],
              ["wall_0-9  (22 × 12, wall, like hidden 3)", "7", "3", "3"],
              ["scale_10…60  (15 inputs)", "14", "1", "1"]],
          0.6, 1.4, 7.6, col_w=[3.8, 1.4, 1.0, 1.4], size=13, row_h=0.45)
    card(s, 0.6, 3.95, 7.6, 2.8, "The proof (prove_unroutable.py)",
         ["Pins sit on M1, which runs east-west only, so each group of pins must leave its row through a via on its own stretch of M1",
          "Different nets cannot share M1 wire, and their vias must be 2 apart (DR3)",
          "A search over every choice of via spots finds none that works: no router can route it"], size=13)
    picture(s, "unroutable_example.png", 8.5, 1.4, 4.25, 3.3) if os.path.exists(os.path.join(FIG, "unroutable_example.png")) else None
    card(s, 8.5, 4.85, 4.25, 1.9, "Example: many_8",
         "N11's pin (3, 12) and N12's pin (4, 12) are boxed in on M1, so both need a via on the pin: too close.", size=13)


def s_reading(d, part, notes=None):
    if part == 1:
        s = d.slide("Reading (1/2): Lee's wave vs Hadlock's detour search", notes=notes)
        picture(s, "lee_vs_hadlock.png", 0.4, 1.2, 12.5, 4.25)
        text(s, [[("Lee [1]  ", {"bold": True, "colour": LEE}),
                  ("Label every cell with its distance from S, wave by wave, then trace back down the labels from T. "
                   "Always finds a shortest path, but labels almost every reachable cell: 85 here.", {})]],
             0.6, 5.55, 5.9, 1.3, size=13)
        text(s, [[("Hadlock [2, 9]  ", {"bold": True, "colour": ASTAR}),
                  ("Count only detours, moves away from T: length = Manhattan(S, T) + 2 × detours. "
                   "Expanding the lowest detour first gives the same 16-step length with 47 cells. "
                   "Sen [9] spreads such a path over 5 layers by direction, like our M1 / M2 / M3.", {})]],
             6.8, 5.55, 5.95, 1.3, size=13)
    else:
        s = d.slide("Reading (2/2): line probes, A* and negotiated congestion", notes=notes)
        picture(s, "line_probe.png", 0.4, 1.2, 5.6, 4.0)
        text(s, [[("Line probe [4, 5, 11]  ", {"bold": True, "colour": NAVY}),
                  ("Shoot straight lines from S and T to the first obstacle. From every point on a line, shoot a "
                   "perpendicular line (next level). Stop when an S line meets a T line. Little memory and fast, but "
                   "not always shortest; Hightower's version can even miss a path. Goncalves et al. [11]: hundreds of "
                   "times faster than interval labelling, still not optimal.", {})]],
             0.6, 5.25, 5.4, 1.6, size=12)
        card(s, 6.3, 1.25, 6.45, 2.6, "[3] A* (Hart, Nilsson, Raphael 1968)",
             ["Order the heap by cost so far + h, an estimate of the cost still needed",
              "If h never overestimates, the first time T leaves the heap its cost is the minimum",
              "Same idea as Hadlock, for any costs. Built in experiments/"], size=15, head_colour=ASTAR)
        card(s, 6.3, 4.05, 6.45, 2.75, "[6, 10] PathFinder (McMurchie, Ebeling 1995)",
             ["For many nets: they may share points, but sharing gets more expensive every round",
              "Every round every net is ripped up and re-routed; stop when nothing is shared",
              "Zapletina et al. [10]: skipping nets with no congestion made it 1.3–2.6× faster. Built in experiments/"],
             size=15, head_colour=PF)


def s_methods(d, notes=None):
    s = d.slide("The methods at a glance, and which ones I built", notes=notes)
    table(s, [["method", "how it searches", "shortest path?", "work and memory", "in this project"],
              ["Lee [1]", "wave in every direction from the source", "yes", "labels the whole reachable grid", "run.py (with vias it is Dijkstra [7])"],
              ["Hadlock [2, 9]", "lowest detour number first", "yes, with unit costs", "fewer cells; worst case O(n × m)", "read"],
              ["A* [3]", "label + estimate of the cost left", "yes, if the estimate never overestimates", "fewest cells when the way is clear", "built in experiments/"],
              ["Line probe [4, 5, 11]", "straight lines from both ends, then perpendicular ones", "no", "very little memory, very fast", "read"],
              ["PathFinder [6, 10]", "all nets at once; sharing gets more expensive each round", "not guaranteed, often cheaper", "re-routes every net every round", "built in experiments/"]],
          0.6, 1.4, 12.1, col_w=[1.9, 3.3, 2.3, 2.5, 2.1], size=13, row_h=0.62,
          highlight=lambda r, row: row[0].startswith("Lee"))
    box(s, 0.6, 5.75, 12.1, 1.0, fill=NAVY)
    text(s, [[("Lee is the handout's method, so it is in run.py. ", {"colour": WHITE}),
              ("A* tests a faster search; PathFinder tests a different way to handle many nets.", {"colour": COPPER, "bold": True})]],
         0.85, 5.8, 11.6, 0.9, size=16, anchor=MSO_ANCHOR.MIDDLE)


def s_alt_astar(d, notes=None):
    s = d.slide("Alternative 1: A* labels a fraction of the grid for the same cost", notes=notes)
    picture(s, "lee_vs_astar_N1.png", 0.4, 1.3, 8.2, 4.3)
    text(s, "bus.txt, net N1, branch 1 (from the tree ■ to the pin ★): colour = label; red = branch",
         0.6, 5.6, 8, 0.4, size=12, colour=MUTED, italic=True)
    card(s, 8.85, 1.3, 3.9, 2.85, "What I built",
         ["common.search(directed=True)",
          "Heap ordered by label + h",
          "h = |dx| + |dy| + (layer − 1) × VIA_COST",
          "Stops when the target leaves the heap"], size=13)
    text(s, "Run: python report_bus.py HANDOUT (bus, per branch) and python compare.py HANDOUT (all inputs), in experiments/",
         0.6, 6.0, 8, 0.6, size=12, colour=MUTED, italic=True)
    card(s, 8.85, 4.3, 3.9, 2.45, "Why the cost is the same",
         ["h never overestimates: every path needs those steps and at least one via per layer above M1",
          "So A* returns a cheapest branch, like Lee"], size=13)


def s_alt_pf(d, notes=None):
    s = d.slide("Alternative 2: PathFinder lets nets negotiate", notes=notes)
    box(s, 0.6, 1.4, 7.4, 1.5, fill=NAVY)
    text(s, "price of entering q", 0.8, 1.5, 7, 0.4, size=15, colour="AFC3D9")
    text(s, "(1 + history[q]) × (1 + present × users[q])", 0.8, 1.95, 7.1, 0.8, size=24, bold=True, colour=COPPER, font=HEAD)
    card(s, 0.6, 3.15, 3.6, 3.6, "Each round",
         ["Rip up and re-route every net with today's prices",
          "Shared points: history + 1",
          "present × 1.5",
          "Stop when nothing is shared and DR3 holds"], size=13)
    card(s, 4.4, 3.15, 3.6, 3.6, "Our additions",
         ["A DR3 conflict is priced like a shared point, with its own history",
          "Blocks and other pins stay hard rules",
          "Fractional prices: branch built from parent pointers"], size=13)
    stat(s, 8.5, 1.4, 4.2, "198", "bus.txt cost after 3 rounds (Lee + rip-up: 232)", colour=PF)
    stat(s, 8.5, 3.0, 4.2, "124", "multi.txt cost after 7 rounds (Lee + rip-up: 130)", colour=PF)
    text(s, ["Nets that have other options move away from fought-over points",
             "No net is stuck with the leftovers because of its place in the order"],
         8.5, 4.7, 4.25, 1.6, size=14, bullets=True)
    text(s, "Run: experiments/pathfinder.py, called by python compare.py HANDOUT; checked with grade.py",
         8.5, 6.3, 4.25, 0.5, size=11, colour=MUTED, italic=True)


def s_compare(d, notes=None):
    s = d.slide("Comparison: A* is fastest, PathFinder is cheapest", notes=notes)
    rows = [["inputs", "routed (all 3)", "Lee + rip-up", "A* + rip-up", "PathFinder"]]
    by = {}
    for inp, method, routed, sec, cost in summary_rows():
        by.setdefault(inp, {})[method] = (routed, sec, cost.split()[0])
    for inp in ("public", "block", "many", "wall", "scale 20", "scale 40", "scale 60"):
        m = by[inp]
        rows.append([inp, m["Lee + rip-up"][0]] + [f"{m[k][2]}  ({m[k][1]} s)" for k in ("Lee + rip-up", "A* + rip-up", "PathFinder")])
    table(s, rows, 0.6, 1.45, 8.3, col_w=[1.3, 1.5, 1.85, 1.85, 1.8], size=14, row_h=0.5)
    text(s, "Total cost on the inputs all three routed (total run time). python compare.py HANDOUT; 20 s per input; " + MACHINE,
         0.6, 5.55, 8.3, 0.7, size=12, colour=MUTED, italic=True)
    stat(s, 9.3, 1.45, 3.4, "= cost", "A* always matches Lee: both find a cheapest branch", colour=ASTAR)
    stat(s, 9.3, 3.15, 3.4, "−15 %", "PathFinder on bus.txt (198 vs 232); −6 % on wall", colour=PF)
    stat(s, 9.3, 4.85, 3.4, "12", "inputs fail for all three methods; all 12 are proven unroutable", colour=NAVY)


def s_scaling(d, notes=None):
    s = d.slide("As grids grow, A* stays fast while Lee and PathFinder slow down", notes=notes)
    sc = scaling()
    cats = [f"{n}×{n}" for n in sc]
    chart(s, XL_CHART_TYPE.LINE_MARKERS, cats,
          [("Lee + rip-up", [sc[n]["Lee + rip-up"][1] for n in sc]),
           ("A* + rip-up", [sc[n]["A* + rip-up"][1] for n in sc]),
           ("PathFinder", [sc[n]["PathFinder"][1] for n in sc])],
          0.6, 1.4, 6.0, 4.6, [LEE, ASTAR, PF], title="Run time", y_title="seconds per input", x_title="grid size (N × N, N/2 nets)",
          number_format="0.0")
    chart(s, XL_CHART_TYPE.LINE_MARKERS, cats,
          [("Lee + rip-up", [sc[n]["Lee + rip-up"][0] / 1000 for n in sc]), ("A* + rip-up", [sc[n]["A* + rip-up"][0] / 1000 for n in sc])],
          6.75, 1.4, 6.0, 4.6, [LEE, ASTAR], title="Grid points labelled", y_title="thousands of points per input",
          x_title="grid size (N × N, N/2 nets)", number_format="0")
    text(s, "scale_N inputs from gen_cases.py, averages over the 3 inputs of each size that were routed. "
            "At 60 × 60, A* labels 12× fewer points and runs ~15× faster than Lee; PathFinder re-routes every net every round.",
         0.6, 6.15, 12.1, 0.8, size=13, colour=MUTED, italic=True)


def s_why_wins(d, notes=None):
    s = d.slide("Why each method wins, and where it loses", notes=notes)
    cols = [("Lee + rip-up (run.py)", LEE,
             ["Wins: simple, exact, matches the handout's labels and trace-back point for point",
              "Loses: labels the whole grid for every branch; the order of nets fixes who gets the good tracks"]),
            ("A* + rip-up", ASTAR,
             ["Wins: same cost, far less work; grows with the path length, not the grid",
              "Loses: no gain when a detour is needed; the same order problem as Lee; not allowed in run.py (non-goal)"]),
            ("PathFinder", PF,
             ["Wins: cost on crowded inputs, since nets negotiate for points instead of first come, first served",
              "Loses: every round re-routes every net, so it is slowest on big grids (8.6 s vs 0.3 s at 60 × 60); sometimes slightly worse (scale 40: +0.5 %)"])]
    for i, (h, col, body) in enumerate(cols):
        x = 0.6 + i * 4.1
        box(s, x, 1.4, 3.9, 0.75, fill=col)
        text(s, h, x + 0.2, 1.45, 3.6, 0.65, size=18, bold=True, colour=WHITE, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        box(s, x, 2.25, 3.9, 3.4, fill=LIGHT)
        text(s, body, x + 0.2, 2.45, 3.55, 3.2, size=16, bullets=True, space=12)
    box(s, 0.6, 5.85, 12.15, 0.95, fill=NAVY)
    text(s, "No method routes the 12 failing generated inputs: they are provably unroutable, so the failures are the inputs, not the routers.",
         0.85, 5.9, 11.7, 0.85, size=15, colour=WHITE, anchor=MSO_ANCHOR.MIDDLE)


def s_limits(d, notes=None):
    s = d.slide("What does not work yet, and what I would do next", notes=notes)
    card(s, 0.6, 1.4, 5.9, 4.15, "Limits of run.py",
         ["Speed: Lee labels most of the grid for every branch. On 60 × 60 grids A* gives the same cost about 15× faster",
          "Cost: rip-up by net order is greedy. PathFinder finds cheaper routings (bus 198 vs 232); ours is within the bound but not the cheapest",
          "Rip-up throws away every net, not only the ones in the way",
          "If every order it tries fails, it stops after 100 s with nets unrouted"], size=16)
    card(s, 6.8, 1.4, 5.9, 4.15, "Next steps",
         ["Join pins in minimum-spanning-tree order, and try the shortest nets first (both suggested in the handout)",
          "Rip up only the nets that block the failed one",
          "Use negotiation (PathFinder) on crowded inputs, and A* where speed matters (both outside run.py's scope)",
          "Run the unroutable check first, to stop early on inputs no router can finish"], size=16, head_colour=TEAL)
    box(s, 0.6, 5.8, 12.1, 0.95, fill=NAVY)
    text(s, [[("Every input I tested is routed, except the 12 no router can route. ", {"colour": WHITE}),
              ("What is left is speed and cost.", {"colour": COPPER, "bold": True})]],
         0.85, 5.85, 11.6, 0.85, size=18, anchor=MSO_ANCHOR.MIDDLE)


def s_conclusions(d, notes=None):
    s = d.slide("Conclusions and lessons learned", notes=notes)
    card(s, 0.6, 1.4, 5.9, 4.0, "What I built",
         ["run.py: Lee search with vias and DR1-DR3 inside the moves, multi-pin trees, move-to-front rip-up",
          "Exact on the core cases; reference cost on multi and bus; 50 / 50 from the grader",
          "experiments/: A*, PathFinder, a generator for hidden-style cases, a proof of unroutable inputs, and a step-by-step viewer"], size=16)
    card(s, 6.8, 1.4, 5.9, 4.0, "Lessons",
         ["Putting the rules into the move generator is simpler and safer than checking afterwards",
          "Net order matters more than the search: the same search gives 191 or 232 depending on rules and order",
          "A* is a free speed-up when only the cost matters",
          "Negotiation (PathFinder) beats a fixed order when nets fight over the same tracks",
          "Before blaming the router, check that the input can be routed at all"], size=16)
    box(s, 0.6, 5.65, 12.1, 1.1, fill=NAVY)
    text(s, [[("Every input that can be routed is routed, ", {"colour": WHITE}),
              ("and both full public cases land exactly on the reference cost.", {"colour": COPPER, "bold": True})]],
         0.85, 5.7, 11.6, 1.0, size=18, anchor=MSO_ANCHOR.MIDDLE)


def s_references(d, notes=None):
    s = d.slide("References", notes=notes)
    refs = [
        "C. Y. Lee, \"An algorithm for path connections and its applications,\" IRE Transactions on Electronic Computers, vol. EC-10, no. 3, pp. 346–365, 1961.",
        "F. O. Hadlock, \"A shortest path algorithm for grid graphs,\" Networks, vol. 7, no. 4, pp. 323–334, 1977.",
        "P. E. Hart, N. J. Nilsson and B. Raphael, \"A formal basis for the heuristic determination of minimum cost paths,\" IEEE Transactions on Systems Science and Cybernetics, vol. 4, no. 2, pp. 100–107, 1968.",
        "K. Mikami and K. Tabuchi, \"A computer program for optimal routing of printed circuit conductors,\" Proc. IFIP Congress, pp. 1475–1478, 1968.",
        "D. W. Hightower, \"A solution to line-routing problems on the continuous plane,\" Proc. 6th Design Automation Workshop, pp. 1–24, 1969.",
        "L. McMurchie and C. Ebeling, \"PathFinder: a negotiation-based performance-driven router for FPGAs,\" Proc. ACM Int. Symp. on FPGAs, pp. 111–117, 1995.",
        "E. W. Dijkstra, \"A note on two problems in connexion with graphs,\" Numerische Mathematik, vol. 1, pp. 269–271, 1959.",
        "CSCE 3304 Project 2 handout, Option 4: Maze router, Fall 2026.",
        "S. Sen, \"VLSI routing in multiple layers using grid based routing algorithms,\" International Journal of Computer Applications, vol. 93, no. 16, pp. 41–45, May 2014.",
        "M. A. Zapletina, D. A. Zheleznikov and S. V. Gavrilov, \"Improving Pathfinder algorithm performance for FPGA routing,\" Proc. IEEE ElConRus, 2021, doi: 10.1109/ElConRus51938.2021.9396608.",
        "S. M. M. Goncalves, L. S. da Rosa and F. S. Marques, \"A new general purpose line probe routing algorithm,\" Proc. IEEE ICECS, 2014, doi: 10.1109/ICECS.2014.7050071.",
    ]
    text(s, [[(f"[{i + 1}]  ", {"bold": True, "colour": COPPER}), (r, {})] for i, r in enumerate(refs)],
         0.6, 1.3, 12.1, 5.6, size=12, space=5)


# ---------------------------------------------------------------------------
# Presentation-only slides
# ---------------------------------------------------------------------------

def p_problem(d, notes=None):
    s = d.slide("The problem: route every net on a 3-layer grid, legally", notes=notes)
    picture(s, "design_rules.png", 0.5, 1.3, 8.0, 2.45)
    card(s, 0.6, 4.0, 7.9, 2.75, "The model",
         ["M1 and M3 run east-west, M2 north-south; a via changes layer, so every turn needs a via",
          "Pins are on M1; blocks and other nets' points are walls",
          "Cost = WL + VIA_COST × vias, summed over all nets"], size=17)
    box(s, 8.8, 1.3, 3.95, 2.45, fill=NAVY)
    text(s, "Goal", 9.0, 1.4, 3.6, 0.45, size=18, bold=True, colour=COPPER, font=HEAD)
    text(s, ["Route every net with DR1–DR3", "Within 1.15 × the reference cost", "Core cases: exact points"],
         9.0, 1.9, 3.6, 1.8, size=15, colour=WHITE, bullets=True, space=6)
    box(s, 8.8, 4.0, 3.95, 2.75, fill=LIGHT)
    box(s, 8.8, 4.0, 0.1, 2.75, fill=COPPER, shape=MSO_SHAPE.RECTANGLE)
    text(s, "Why it matters", 9.05, 4.1, 3.6, 0.45, size=18, bold=True, colour=COPPER, font=HEAD)
    text(s, ["Every net must become real metal, or the chip can't be made",
             "Shorter wires and fewer vias: less delay, power and defects",
             "The rules come from manufacturing"], 9.05, 4.6, 3.6, 2.1, size=14, bullets=True, space=6)


def p_demo_run(d, notes=None):
    s = d.slide("Demo: bus.txt hits the reference cost after one rip-up", notes=notes)
    code(s, "> python run.py route bus.txt > bus.out\n"
            "rip-ups: 1 order: N7 N1 N2 N3 N4 N5 N6 N8 N9\n\n"
            "> type bus.out\n"
            "NET N1\nBRANCH\n5 8 1\n5 8 2\n5 9 2\n…\nEND\nWL 12 VIAS 3\n…", 0.6, 1.4, 6.2, 5.35, size=14)
    stat(s, 7.2, 1.4, 2.7, "232", "our total cost", colour=COPPER, size=54)
    stat(s, 10.0, 1.4, 2.7, "266.8", "bound (1.15 × 232)", colour=MUTED, size=54)
    table(s, [["", "bus.txt"], ["WL", "150"], ["vias", "41  (× 2)"], ["rip-ups", "1"], ["run time", "0.13 s"], ["grader", "PASS"]],
          7.2, 3.25, 5.5, col_w=[2.2, 3.3], size=15, row_h=0.47)
    text(s, "Run on " + MACHINE, 7.2, 6.2, 5.5, 0.5, size=11, colour=MUTED, italic=True)


def p_alternatives(d, notes=None):
    s = d.slide("A* does 77 % less search; PathFinder is 15 % cheaper", notes=notes)
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, ["PathFinder", "A* + rip-up", "Lee + rip-up (run.py)"],
          [("cost", (198, 232, 232))], 0.6, 1.4, 6.0, 2.6, [NAVY], title="bus.txt total cost", y_title="WL + 2 × vias", labels=True, legend=False)
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, ["A* + rip-up", "Lee + rip-up (run.py)"],
          [("points", (1569, 6923))], 0.6, 4.1, 6.0, 2.6, [NAVY], title="bus.txt grid points labelled (all branches)", y_title="points labelled",
          labels=True, legend=False, number_format="#,##0")
    for y, num, col, head, body in ((1.4, "−77 %", ASTAR, "A*: same cost, less search",
                                     ["Heap ordered by label + distance to the pin", "At 60 × 60: 12× fewer labels, ~15× faster"]),
                                    (4.15, "−15 %", PF, "PathFinder: nets negotiate",
                                     ["Sharing allowed but priced, more each round", "Cheapest on crowded inputs; slowest on big grids"])):
        box(s, 6.9, y, 5.85, 2.55, fill=LIGHT)
        box(s, 6.9, y, 0.12, 2.55, fill=col)
        text(s, num, 7.25, y + 0.2, 2.2, 0.9, size=36, bold=True, colour=col, font=HEAD)
        text(s, "points labelled" if num == "−77 %" else "total cost", 7.25, y + 1.05, 2.2, 0.4, size=12, colour=MUTED)
        text(s, head, 9.4, y + 0.25, 3.2, 0.5, size=17, bold=True, colour=NAVY, font=HEAD)
        text(s, body, 9.4, y + 0.8, 3.2, 1.7, size=15, bullets=True)


def s_agenda(d, items, title="Four parts: the problem, my solution, the alternatives, the results", notes=None):
    """items: (section name, one-line description, slides)."""
    s = d.slide(title, notes=notes)
    w = (12.15 - 0.3 * (len(items) - 1)) / len(items)
    for i, (name, desc, where) in enumerate(items):
        x = 0.6 + i * (w + 0.3)
        box(s, x, 1.6, w, 4.9, fill=LIGHT)
        text(s, str(i + 1), x + 0.3, 1.8, 1.5, 1.2, size=60, bold=True, colour=COPPER, font=HEAD)
        text(s, name, x + 0.3, 3.1, w - 0.6, 0.6, size=22, bold=True, colour=NAVY, font=HEAD)
        text(s, desc, x + 0.3, 3.8, w - 0.6, 2.0, size=15)
        text(s, where, x + 0.3, 5.9, w - 0.6, 0.4, size=12, colour=MUTED)


# ---------------------------------------------------------------------------

def full_deck():
    d = Deck(f"{AUTHOR}  ·  CSCE 3304 Project 2, Option 4: maze router")
    d.sections = ["Problem", "Solution", "Alternatives", "Results"]
    s_title(d, "Lee search with vias, design rules, multi-pin trees and rip-up and re-route")
    s_agenda(d, [("The problem", "What is routed, the inputs, outputs and design rules, and why it matters", "slides 3 – 6"),
                 ("My solution", "Lee search with the rules in the moves, multi-pin trees, rip-up and re-route", "slides 7 – 12"),
                 ("Alternatives", "Five published methods; A* and PathFinder built and compared on the same inputs", "slides 13 – 20"),
                 ("Results", "The four bus.txt report items, every public case, and what does not work", "slides 21 – 27")])
    d.section = "Problem"
    s_why(d); s_model(d); s_rules(d); s_formats(d)
    d.section = "Solution"
    s_lee(d); s_search(d); s_trace(d); s_multipin(d); s_ripup(d); s_complexity(d)
    d.section = "Alternatives"
    s_reading(d, 1); s_reading(d, 2); s_methods(d); s_alt_astar(d); s_alt_pf(d); s_compare(d); s_scaling(d); s_why_wins(d)
    d.section = "Results"
    s_report1(d); s_report2(d); s_report3(d); s_report4(d); s_results(d); s_unroutable(d); s_limits(d)
    d.section = None
    s_conclusions(d); s_references(d); p_end(d)
    d.save("slides.pptx")


def p_lee(d, notes=None):
    s = d.slide("One branch: Lee's wave is Dijkstra's algorithm on (x, y, layer)", notes=notes)
    picture(s, "block.png", 0.4, 1.4, 7.8, 4.6)
    text(s, "block.txt: blocks on M1 and M2, so the cheapest route climbs to M3 (cost 15)",
         0.6, 6.15, 7.6, 0.5, size=13, colour=MUTED, italic=True)
    for i, (head, body) in enumerate((("Dijkstra wave", "a heap always finishes the cheapest point first; wire step 1, via VIA_COST"),
                                      ("Labels", "every reachable point gets its cheapest cost from the tree"),
                                      ("Trace back", "from the pin, follow the labels down in the order N, E, S, W, Up, Down"))):
        y = 1.45 + i * 1.75
        box(s, 8.55, y, 0.75, 0.75, fill=COPPER, shape=MSO_SHAPE.OVAL)
        text(s, str(i + 1), 8.55, y, 0.75, 0.75, size=24, bold=True, colour=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE, font=HEAD)
        text(s, head, 9.5, y - 0.05, 3.3, 0.5, size=20, bold=True, colour=NAVY, font=HEAD)
        text(s, body, 9.5, y + 0.45, 3.3, 1.2, size=16)


def p_rules(d, notes=None):
    s = d.slide("The design rules live inside the moves, so every route is legal", notes=notes)
    rows = (("DR1", "one net per point", "other nets' points and pins are in the blocked set"),
            ("DR2", "preferred direction", "a layer only offers steps in its own direction"),
            ("DR3", "via spacing", "no via in the 3 × 3 square around another net's via"))
    for i, (tag, name, how) in enumerate(rows):
        y = 1.5 + i * 1.45
        box(s, 0.6, y, 12.1, 1.2, fill=LIGHT)
        box(s, 0.6, y, 1.6, 1.2, fill=NAVY)
        text(s, tag, 0.6, y, 1.6, 1.2, size=28, bold=True, colour=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, font=HEAD)
        text(s, name, 2.5, y, 3.3, 1.2, size=20, bold=True, colour=NAVY, anchor=MSO_ANCHOR.MIDDLE, font=HEAD)
        text(s, how, 5.9, y, 6.6, 1.2, size=18, anchor=MSO_ANCHOR.MIDDLE)
    text(s, [[("legal_moves(p)", {"font": MONO, "bold": True, "colour": COPPER}),
              ("  only ever offers legal steps, so a rule can never be broken and nothing is checked afterwards.", {})]],
         0.6, 6.0, 12.1, 0.7, size=18)


def p_nets(d, notes=None):
    s = d.slide("Many nets: grow each net as a tree, and rip up when one gets stuck", notes=notes)
    picture(s, "tree.png", 0.4, 1.45, 6.4, 3.6)
    text(s, "Multi-pin net (tree.txt): every tree point starts at label 0, so a new branch can split off anywhere",
         0.6, 5.15, 6.1, 0.9, size=15)
    steps = (("Route nets in order", TEAL), ("A net fails: no path left", RED),
             ("Rip up all; failed net goes first", COPPER), ("Order seen before? Shuffle (fixed seed)", NAVY))
    for i, (t, col) in enumerate(steps):
        y = 1.45 + i * 1.2
        box(s, 7.3, y, 5.45, 0.9, fill=col)
        text(s, t, 7.5, y, 5.1, 0.9, size=18, bold=True, colour=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        if i < 3:
            arrow(s, 10.0, y + 0.92, 10.0, y + 1.18)
    text(s, "Stops when every net is routed, or after 100 s. bus.txt needs 1 rip-up, multi.txt 6.",
         7.3, 6.3, 5.45, 0.6, size=14, colour=MUTED, italic=True)


def p_end(d):
    s = d.slide(dark=True)
    picture(s, "thank_you.png", 0.5, 0.55, 12.33, 3.9)
    text(s, [[("Routed by run.py: ", {"colour": COPPER, "bold": True}),
              ("the letters are blocks on all three layers, and 9 nets go around them. "
               "Dashed = M3, squares = vias. 0 rip-ups, WL 420, 31 vias, every design rule kept.", {"colour": "AFC3D9"})]],
         0.8, 4.65, 11.7, 0.8, size=15, italic=True)
    text(s, "Questions?", 0.8, 5.45, 6, 0.9, size=40, bold=True, font=HEAD, colour=WHITE)
    text(s, [AUTHOR, REPO], 7.2, 5.6, 5.3, 0.9, size=16, colour="AFC3D9", align=PP_ALIGN.RIGHT)


def p_hidden(d, notes=None):
    s = d.slide("Hidden cases: all three routed at exactly the reference cost", notes=notes)
    picture(s, "hidden_dense.png", 0.4, 1.2, 12.5, 3.5)
    rows = [["hidden case", "nets", "our cost", "reference", "bound", "rip-ups", "time"]]
    for n, nets, grid, v, wl, vias, cost, r, t, rip in hidden_rows():
        rows.append([f"{n}.txt  ({grid.replace('x', ' × ')})", nets, cost, r, f"{1.15 * int(r):.2f}".rstrip("0").rstrip("."), rip, t + " s"])
    table(s, rows, 0.6, 4.85, 7.9, col_w=[2.3, 0.8, 1.0, 1.1, 1.0, 0.9, 0.8], size=13, row_h=0.4)
    box(s, 8.8, 4.85, 3.95, 1.95, fill=NAVY)
    text(s, "Live demo", 9.0, 4.92, 3.6, 0.4, size=15, bold=True, colour=COPPER, font=HEAD)
    text(s, ["git checkout final_submission", "git log -1", "run.py route dense.txt", "run.py draw  -> dense.svg"], 9.0, 5.3, 3.65, 1.5,
         size=12, colour=WHITE, font=MONO)


def p_reports(d, notes=None):
    s = d.slide("The four bus.txt reports on one page", notes=notes)

    def badge(n, x, y):
        box(s, x, y, 0.45, 0.45, fill=COPPER, shape=MSO_SHAPE.OVAL)
        text(s, str(n), x, y, 0.45, 0.45, size=14, bold=True, colour=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, font=HEAD)

    badge(1, 0.5, 1.2)
    text(s, "Cost 232 = WL 150 + 2 × 41 vias; N7 first, 1 rip-up", 1.05, 1.2, 5.4, 0.45, size=14, bold=True, colour=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    picture(s, "bus.png", 0.5, 1.7, 6.0, 2.35)
    badge(2, 6.85, 1.2)
    text(s, "Via cost: every via is a needed turn", 7.4, 1.2, 5.4, 0.45, size=14, bold=True, colour=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    table(s, [["VIA_COST", "WL", "vias", "cost"], ["1", "133", "35", "168"], ["2", "150", "41", "232"], ["5", "150", "41", "355"]],
          6.85, 1.75, 5.9, col_w=[1.6, 1.4, 1.4, 1.5], size=13, row_h=0.4, highlight=lambda r, row: row[0] == "2")
    text(s, "2 and 5 give the same routes: a higher via cost only raises the bill", 6.85, 3.45, 5.9, 0.5, size=12, colour=MUTED, italic=True)
    badge(3, 0.5, 4.25)
    text(s, "DR3 forces N9 around N1's via: +6 for N9, +41 in total", 1.05, 4.25, 5.4, 0.45, size=14, bold=True, colour=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    text(s, "DR3 off: rejected", 0.5, 4.8, 1.0, 0.95, size=11, bold=True, colour=RED, anchor=MSO_ANCHOR.MIDDLE)
    picture(s, "bus_dr3_off_crop.png", 1.5, 4.8, 5.0, 0.95)
    text(s, "DR3 on: run.py", 0.5, 5.8, 1.0, 0.95, size=11, bold=True, colour=GREEN, anchor=MSO_ANCHOR.MIDDLE)
    picture(s, "bus_dr3_on_crop.png", 1.5, 5.8, 5.0, 0.95)
    badge(4, 6.85, 4.25)
    text(s, "Points labelled per branch: A* needs 23 % of Lee's", 7.4, 4.25, 5.4, 0.45, size=14, bold=True, colour=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    stat(s, 6.85, 4.85, 2.9, "6,923", "Lee (run.py), 16 branches", colour=LEE)
    stat(s, 9.85, 4.85, 2.9, "1,569", "A*, same cost on every branch", colour=ASTAR)


def presentation():
    d = Deck(f"{AUTHOR}  ·  maze router")
    d.sections = ["Problem", "Approach", "Results", "Alternatives"]
    s_title(d, "Lee search, design rules and rip-up and re-route",
            notes="(0:00) I built a maze router for a three-layer grid: the problem, my approach, the results and reports, and two alternatives.")
    d.section = "Problem"
    p_problem(d, notes="(0:15) Every connection on a chip must become real metal. Pins are on M1; M1 and M3 run east-west, M2 north-south, so every turn needs a via. "
                       "Three rules: one net per point, no wrong-way steps, vias of different nets at least 2 apart. Cost is wirelength plus via cost times vias.")
    d.section = "Approach"
    p_lee(d, notes="(0:50) One branch is Lee's algorithm; with via costs it is Dijkstra on (x, y, layer). "
                   "The wave gives every point its cheapest cost; the trace-back follows the labels in the order N, E, S, W, Up, Down.")
    p_rules(d, notes="(1:35) The rules live in the move generator, so every route is legal by construction.")
    p_nets(d, notes="(2:05) Multi-pin nets grow as a tree. If a net fails, I rip everything up and move it to the front; if an order repeats, I shuffle with a fixed seed.")
    d.section = "Results"
    s_results(d, notes="(2:40) All eight cases pass, including the three hidden ones, and every full case lands exactly on the reference cost. 50 out of 50.")
    p_hidden(d, notes="(3:10) Dense, the biggest hidden case: 13 nets, via cost 3, 517 equals the reference, bound 594.55, 1.3 seconds. "
                      "[Live demo, 1 minute: git checkout final_submission, git log -1, python run.py route on dense.]")
    d.section = "Alternatives"
    p_alternatives(d, notes="(3:50) A* gives the same cost with 77 percent fewer labels. PathFinder lets nets negotiate and reaches 198 on bus, 15 percent cheaper.")
    s_why_wins(d, notes="(4:25) Lee is simple and exact; A* is the fastest; PathFinder is the cheapest on crowded inputs but the slowest on big grids. Thank you.")
    p_end(d)
    d.save("presentation.pptx")


if __name__ == "__main__":
    full_deck()
    presentation()

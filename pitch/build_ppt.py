"""
pitch/build_ppt.py - fills the CODERED'26 template for GrammaForge (Team Chaos Cartel).

    python pitch/build_ppt.py <template.pptx> <screenshot dir> <out.pptx>

Keeps every template element (orbs, logos, footer, slide order) and adds the
project content in the template's own font (Arial) and red (ED2024).
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

RED = RGBColor(0xED, 0x20, 0x24)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0xB8, 0xB8, 0xC2)
CARD = "141418"
LINE = "34343C"
FONT = "Arial"

TEAM = "Chaos Cartel"
LEADER = ("Mihir Govind", "1BY24CB025")
MEMBERS = [("Jayanth M", "1TD24CS102"), ("Nandi R", "1BY24CB031"), ("Taaruni", "26UG1BYCS0146-T")]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def by_text(slide, starts: str):
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip().startswith(starts):
            return sh
    raise KeyError(starts)


def set_runs(shape, runs, size=None):
    """Replace the shape's first paragraph with styled runs, keeping its paragraph properties."""
    tf = shape.text_frame
    p = tf.paragraphs[0]
    proto = copy.deepcopy(p.runs[0]._r.find(qn("a:rPr"))) if p.runs else None
    for r in list(p.runs):
        p._p.remove(r._r)
    for extra in tf.paragraphs[1:]:
        tf._txBody.remove(extra._p)
    for text, bold, color in runs:
        r = p.add_run()
        r.text = text
        if proto is not None:
            r._r.insert(0, copy.deepcopy(proto))
        f = r.font
        f.bold = bold
        if color is not None:
            f.color.rgb = color
        if size:
            f.size = Pt(size)


def alpha_fill(shape, hex_color: str, alpha: int = 100):
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(hex_color)
    if alpha < 100:
        clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
        a = etree.SubElement(clr, qn("a:alpha"))
        a.set("val", str(alpha * 1000))


def card(slide, x, y, w, h, fill=CARD, alpha=90, line=LINE, name="Card", radius=0.05):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = radius
    alpha_fill(s, fill, alpha)
    if line:
        s.line.color.rgb = RGBColor.from_string(line)
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    s.name = name
    s.text_frame.text = ""
    return s


def text(slide, x, y, w, h, paras, name="Text", anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, space_after=6):
    """paras: list of paragraphs; each is a list of (text, size, bold, color) runs, or a dict with 'bullet'."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    first = True
    for para in paras:
        bullet = False
        if isinstance(para, dict):
            bullet, para = para.get("bullet", False), para["runs"]
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.space_after = Pt(space_after)
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(0.32))))
            pPr.set("indent", str(-int(Inches(0.32))))
            bclr = etree.SubElement(pPr, qn("a:buClr"))
            etree.SubElement(bclr, qn("a:srgbClr")).set("val", "ED2024")
            bu = etree.SubElement(pPr, qn("a:buFont")); bu.set("typeface", FONT)
            bc = etree.SubElement(pPr, qn("a:buChar")); bc.set("char", "•")
        for t, size, bold, color in para:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(size)
            f.bold = bold
            f.color.rgb = color
    return tb


def badge(slide, x, y, d, label, name="Badge"):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    alpha_fill(c, "ED2024")
    c.line.fill.background()
    c.shadow.inherit = False
    c.name = name
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.name = FONT; r.font.size = Pt(d * 34); r.font.bold = True; r.font.color.rgb = WHITE
    return c


def arrow(slide, x1, y1, x2, y2, color="ED2024", width=2.5, dashed=False, head=True, name="Arrow"):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = RGBColor.from_string(color)
    ln.line.width = Pt(width)
    ln.name = name
    lnx = ln.line._get_or_add_ln()
    if dashed:
        d = etree.SubElement(lnx, qn("a:prstDash")); d.set("val", "dash")
    if head:
        t = etree.SubElement(lnx, qn("a:tailEnd")); t.set("type", "triangle"); t.set("w", "med"); t.set("len", "med")
    return ln


def picture(slide, path, x, y, w, crop=None, alt="", name="Screenshot"):
    img = Image.open(path)
    if crop:
        img = img.crop(crop)
        path = Path(path).with_name(Path(path).stem + "_crop.png")
        img.save(path)
    h = w * img.height / img.width
    frame = card(slide, x - 0.06, y - 0.06, w + 0.12, h + 0.12, fill="2A2A30", alpha=100, line=None, name=name + " frame", radius=0.02)
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    pic.name = name
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic, h


def section_prompt(slide, prompt_start, label):
    """The template's grey prompt sentence becomes the slide's section heading under the title."""
    by_text(slide, "IDEA/APPROACH").width = Inches(16.0)   # keep the template title on one line
    sh = by_text(slide, prompt_start)
    sh.left, sh.top, sh.width, sh.height = Inches(0.43), Inches(1.5), Inches(15.0), Inches(0.6)
    set_runs(sh, [(label, True, RED)], size=30)
    sh.name = "Section heading"


# ---------------------------------------------------------------------------
# slides
# ---------------------------------------------------------------------------

def slide1(s):
    title = by_text(s, "Solution Outline")
    set_runs(title, [("GrammaForge", False, WHITE)])
    text(s, 1.54, 6.05, 14.0, 1.4, [
        [("Solution outline: ", 30, True, RED),
         ("grammar-guided synthetic training data for proprietary languages. Every program parser-verified, every instruction grounded in its code.", 30, False, WHITE)],
    ], name="Objective")
    for start, value, w in [("Track Name", "Unisys / PS 04: GrammaForge", 14.0), ("Team Name", TEAM, 10.0),
                            ("Team Leader", LEADER[0], 10.0)]:
        sh = by_text(s, start)
        label = sh.text_frame.text.strip()
        sh.width = Inches(w)
        set_runs(sh, [(label + " ", True, WHITE), (value, False, WHITE)])


def slide2(s, shots):
    section_prompt(s, "Describe your idea", "Idea, Solution, Prototype & Use Cases")
    card(s, 0.43, 2.3, 9.1, 2.3, name="Idea card")
    text(s, 0.75, 2.5, 8.5, 2.0, [
        [("The idea", 26, True, RED)],
        [("Give GrammaForge a language's formal grammar, a semantic spec and 5 to 20 seed programs. It generates "
          "varied instruction-response pairs for fine-tuning. Every program passes the reference parser; every "
          "instruction is built from the program's own parse tree.", 20, False, WHITE)],
    ], name="Idea")
    card(s, 0.43, 4.8, 9.1, 3.05, name="Prototype card")
    text(s, 0.75, 5.0, 8.5, 2.8, [
        [("Working prototype", 26, True, RED)],
        {"bullet": True, "runs": [("Python engine, CLI and 79 automated tests", 20, False, WHITE)]},
        {"bullet": True, "runs": [("Live web console: run offline or with a local Ollama LLM, export in one click", 20, False, WHITE)]},
        {"bullet": True, "runs": [("Demonstrated on COBOL, SQL and two proprietary-style DSLs", 20, False, WHITE)]},
        {"bullet": True, "runs": [("1,994 verified pairs with 100% instruction precision", 20, True, WHITE)]},
    ], name="Prototype", space_after=8)
    picture(s, shots / "site_hero.png", 9.95, 2.36, 9.55,
            alt="GrammaForge dashboard: the real COBOL grammar shown as an interactive 3D rule graph", name="Dashboard screenshot")
    text(s, 0.43, 8.02, 8.0, 0.4, [[("USE CASES", 18, True, RED)]], name="Use cases label")
    cases = [("Code completion", "Finish partial programs"),
             ("Code explanation", "Explain legacy code to new staff"),
             ("Bug fixing & migration", "Repair code from compiler errors"),
             ("Test data & fuzzing", "Valid and invalid compiler inputs")]
    w = (19.5 - 0.43 - 3 * 0.3) / 4
    for i, (h, d) in enumerate(cases):
        x = 0.43 + i * (w + 0.3)
        card(s, x, 8.42, w, 1.05, name=f"Use case {i + 1}")
        text(s, x + 0.25, 8.55, w - 0.4, 0.85, [[(h, 20, True, WHITE)], [(d, 16, False, MUTED)]],
             name=f"Use case {i + 1} text", space_after=2)


def slide3(s):
    section_prompt(s, "Describe your Technology", "Technology Stack, Dependencies & Show Stoppers")
    text(s, 0.43, 2.25, 9.0, 0.5, [[("TECHNOLOGY STACK", 20, True, RED)]], name="Stack label")
    rows = [("Core engine", "Python 3.13, Lark (EBNF grammars, Earley parser), PyYAML"),
            ("Generation", "Seed-learned probabilistic grammar, AST-grounded instructions, bug injection"),
            ("LLM (optional, local)", "Ollama with qwen2.5-coder; OpenAI-compatible API only by explicit opt-in"),
            ("Interfaces", "Web dashboard (HTML, CSS, JavaScript, Canvas 3D), Streamlit app, CLI"),
            ("Quality & output", "pytest (79 tests); OpenAI chat and Alpaca JSONL, leak-free train/val split")]
    y = 2.8
    for k, (layer, items) in enumerate(rows):
        card(s, 0.43, y, 9.1, 1.18, name=f"Stack row {k + 1}")
        text(s, 0.72, y + 0.16, 8.6, 0.95, [[(layer, 20, True, WHITE)], [(items, 17, False, MUTED)]],
             name=f"Stack row {k + 1} text", space_after=2)
        y += 1.32
    text(s, 10.0, 2.25, 9.4, 0.5, [[("DEPENDENCIES", 20, True, RED)]], name="Dependencies label")
    card(s, 10.0, 2.8, 9.5, 2.25, name="Dependencies card")
    text(s, 10.3, 3.05, 9.0, 2.0, [
        {"bullet": True, "runs": [("A formal grammar of the language (Lark EBNF)", 20, False, WHITE)]},
        {"bullet": True, "runs": [("A semantic spec (YAML rules) and 5 to 20 valid seed programs", 20, False, WHITE)]},
        {"bullet": True, "runs": [("Runs on a laptop CPU: no GPU, no internet, no production code", 20, False, WHITE)]},
    ], name="Dependencies", space_after=8)
    text(s, 10.0, 5.35, 9.4, 0.5, [[("SHOW STOPPERS AND HOW WE HANDLE THEM", 20, True, RED)]], name="Risks label")
    risks = [("Sampling cannot see types", "The semantic verifier rejects invalid candidates; an LLM repair loop raises the yield"),
             ("Small local LLMs break syntax", "Every rewrite is verified; a failed one falls back to the verified original"),
             ("Realism is bounded by the spec", "New rules (types, declarations, patterns) are a few lines of YAML")]
    y = 5.9
    for k, (r, m) in enumerate(risks):
        card(s, 10.0, y, 9.5, 1.08, name=f"Risk {k + 1}")
        text(s, 10.3, y + 0.14, 9.0, 0.9, [[(r, 19, True, WHITE)], [(m, 16, False, MUTED)]], name=f"Risk {k + 1} text", space_after=2)
        y += 1.18


def slide4(s):
    section_prompt(s, "Novelty", "Novelty, Market Analysis & Revenue Model")
    cols = [
        ("N", "Novelty", None, [
            "Instructions are rendered from the parse tree: 100% of names exist in the response",
            "Coverage measured on shipped data, every construct at least 3 times",
            "Probabilistic grammar learned from the seeds, so code matches their idiom",
            "Bug-fix pairs whose bugs the real validator confirms",
            "Language-agnostic and fully offline",
        ]),
        ("M", "Market", ("775-850 billion", "lines of COBOL in active use (Micro Focus / Vanson Bourne survey, 2022)"), [
            "Banks, insurers, governments and mainframe vendors with proprietary languages",
            "They need code assistants without exposing confidential code",
        ]),
        ("R", "Revenue model", None, [
            "On-premise enterprise licence, priced per language",
            "Ready-made language packs (grammar + spec) for common dialects",
            "Managed dataset generation and fine-tuning service",
            "Usage-based tier for vendors building their own assistants",
        ]),
    ]
    w, gap, top, h = 6.0, 0.37, 2.3, 6.75
    for i, (b, head, stat, bullets) in enumerate(cols):
        x = 0.43 + i * (w + gap)
        card(s, x, top, w, h, name=f"{head} card")
        badge(s, x + 0.35, top + 0.35, 0.75, b, name=f"{head} badge")
        text(s, x + 1.3, top + 0.42, w - 1.6, 0.7, [[(head, 28, True, WHITE)]], name=f"{head} heading")
        y = top + 1.4
        paras = []
        if stat:
            text(s, x + 0.35, y, w - 0.7, 0.9, [[(stat[0], 40, True, RED)]], name="Market stat")
            text(s, x + 0.35, y + 0.85, w - 0.7, 0.9, [[(stat[1], 17, False, MUTED)]], name="Market stat source")
            y += 2.0
        paras = [{"bullet": True, "runs": [(t, 21, False, WHITE)]} for t in bullets]
        text(s, x + 0.35, y, w - 0.7, top + h - y - 0.2, paras, name=f"{head} points", space_after=16)


def slide5(s):
    section_prompt(s, "Add a process flow", "Process Flow of the Prototype")
    stages = [("Inputs", "grammar.lark, spec.yaml, 5 to 20 seeds"),
              ("Learn", "probabilistic grammar, naming and layout from seeds"),
              ("Sample", "new programs, boosting under-covered constructs"),
              ("Verify", "reference parser, semantic rules, round-trip, dedup"),
              ("Expand", "generate, explain, bug-fix and complete pairs"),
              ("Export", "chat + Alpaca JSONL, leak-free split, dataset card")]
    w, gap, top, h = 2.75, 0.45, 3.35, 2.25
    xs = [0.6 + i * (w + gap) for i in range(len(stages))]
    for i, (head, body) in enumerate(stages):
        x = xs[i]
        hot = head == "Verify"
        card(s, x, top, w, h, fill="3A0C0E" if hot else CARD, alpha=100 if hot else 92,
             line="ED2024" if hot else LINE, name=f"Stage {i + 1} {head}")
        badge(s, x + 0.22, top + 0.22, 0.55, str(i + 1), name=f"Stage {i + 1} number")
        text(s, x + 0.9, top + 0.27, w - 1.0, 0.5, [[(head, 22, True, WHITE)]], name=f"Stage {i + 1} title")
        text(s, x + 0.22, top + 0.95, w - 0.4, h - 1.05, [[(body, 16, False, MUTED)]], name=f"Stage {i + 1} text")
        if i < len(stages) - 1:
            arrow(s, x + w + 0.05, top + h / 2, xs[i + 1] - 0.05, top + h / 2, name=f"Flow {i + 1}")
    # optional local LLM feeding Sample -> Verify
    llm_x, llm_w = xs[2] + 0.4, (xs[3] + w - 0.4) - (xs[2] + 0.4)
    card(s, llm_x, 2.3, llm_w, 0.72, fill="1E1631", alpha=100, line="6D5BD0", name="LLM box")
    text(s, llm_x + 0.2, 2.3, llm_w - 0.4, 0.72, [[("Local LLM (optional): rewrites for realism, re-verified", 16, True, WHITE)]],
         name="LLM text", anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
    arrow(s, xs[2] + w / 2 + 0.6, 3.02, xs[2] + w / 2 + 0.6, top - 0.02, color="6D5BD0", width=2, dashed=True, name="LLM arrow")
    # coverage feedback loop: Verify -> back to Sample
    yb = top + h + 0.55
    vx, sx = xs[3] + w / 2, xs[2] + w / 2
    arrow(s, vx, top + h + 0.03, vx, yb, head=False, name="Loop down")
    arrow(s, vx, yb, sx, yb, head=False, name="Loop across")
    arrow(s, sx, yb, sx, top + h + 0.05, name="Loop up")
    text(s, xs[3] + w / 2 + 0.25, yb - 0.38, 9.0, 0.5,
         [[("Repeat until every grammar construct has at least 3 accepted examples", 16, True, RED)]], name="Loop label")
    # measured results
    stats = [("1,994", "verified instruction-response pairs"), ("100%", "instruction entity precision"),
             ("98.5-100%", "grammar construct coverage"), ("0", "lines of proprietary production code used")]
    sw = (15.3 - 0.43 - 3 * 0.35) / 4
    for i, (n, label) in enumerate(stats):
        x = 0.43 + i * (sw + 0.35)
        card(s, x, 7.55, sw, 1.85, name=f"Result {i + 1}")
        text(s, x + 0.3, 7.7, sw - 0.5, 1.6, [[(n, 40, True, RED)], [(label, 16, False, MUTED)]],
             name=f"Result {i + 1} text", space_after=2)


def slide6(s):
    text(s, 2.44, 4.62, 12.0, 0.55, [[("Team ", 28, True, WHITE), (TEAM, 28, True, RED)]], name="Team name")
    rows = [("Team Leader Name:", LEADER)] + [(f"Member {i + 1} Name:", m) for i, m in enumerate(MEMBERS)]
    for label, (name, usn) in rows:
        sh = by_text(s, label)
        sh.width = Inches(13.0)
        set_runs(sh, [(label + " ", True, WHITE), (name, False, WHITE), (f"   USN {usn}", False, MUTED)])
    # spread the member rows a little so the longer lines breathe
    for k, label in enumerate(["Team Leader Name:", "Member 1 Name:", "Member 2 Name:", "Member 3 Name:"]):
        by_text(s, label).top = Inches(5.35 + k * 0.62)
    by_text(s, "Email D").text_frame.paragraphs[0].runs[0].text = "Email ID:"


def main() -> None:
    tpl, shots, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    prs = Presentation(str(tpl))
    s = prs.slides
    slide1(s[0]); slide2(s[1], shots); slide3(s[2]); slide4(s[3]); slide5(s[4]); slide6(s[5])
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

"""
pitch/build_round2.py - builds the CODERED'26 Round 2 deck from scratch on the
official template's look (black slides, glowing triangles, BMSIT header).

    python pitch/build_round2.py <template.pptx> <out.pptx>

<template.pptx> is any copy of the official 8-slide Round 2 template. Only its
decoration (triangle groups, header logos, background) is kept; every text box
and picture is removed and the content below is laid out fresh.
Screenshots come from pitch/assets/r2_*.png (captured from the running app).
"""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

import json

# Team contact details stay out of the public repo: put them in pitch/team_contact.json (git-ignored),
# e.g. {"phone": "...", "email": "..."}. Without it the deck shows placeholders.
_CONTACT_FILE = Path(__file__).with_name("team_contact.json")
CONTACT = json.loads(_CONTACT_FILE.read_text(encoding="utf-8")) if _CONTACT_FILE.exists() else {}
PHONE = CONTACT.get("phone", "[phone]")
EMAIL = CONTACT.get("email", "[email]")

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"

WHITE = RGBColor(0xF6, 0xF7, 0xFA)
MUTED = RGBColor(0xB4, 0xBC, 0xCA)
DIM = RGBColor(0x8A, 0x92, 0xA3)
RED = RGBColor(0xED, 0x20, 0x24)      # template brand red
LABEL = RGBColor(0xFF, 0x62, 0x6A)
GREEN = RGBColor(0x9F, 0xE2, 0x8B)
CARD = RGBColor(0x10, 0x11, 0x17)
CARD2 = RGBColor(0x17, 0x19, 0x21)
EDGE = RGBColor(0x2E, 0x33, 0x40)
FONT = "Arial"
MONO = "Consolas"


# ---------------------------------------------------------------- helpers
def clear(slide, keep_header: bool = False) -> None:
    """Remove all text boxes and pictures; keep decorative groups/freeforms."""
    for sh in list(slide.shapes):
        decorative = sh.shape_type in (MSO_SHAPE_TYPE.GROUP, MSO_SHAPE_TYPE.FREEFORM)
        if not decorative:
            sh._element.getparent().remove(sh._element)


def box(slide, x, y, w, h, fill=CARD, edge=EDGE, accent=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if edge is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = edge; s.line.width = Pt(1)
    s.shadow.inherit = False
    if accent is not None:
        a = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.07), Inches(h))
        a.fill.solid(); a.fill.fore_color.rgb = accent; a.line.fill.background(); a.shadow.inherit = False
    return s


def text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, space=6, line=None):
    """paras: list of paragraphs; a paragraph is a list of runs (text, size, bold, color[, font])."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        if line:
            p.line_spacing = line
        for r in runs:
            t, size, bold, color = r[:4]
            font = r[4] if len(r) > 4 else FONT
            run = p.add_run(); run.text = t
            f = run.font; f.name = font; f.size = Pt(size); f.bold = bold; f.color.rgb = color
    return tb


def label(slide, x, y, t, w=8.0, color=LABEL, size=15):
    return text(slide, x, y, w, 0.32, [[(t, size, True, color)]])


def picture(slide, name, x, y, w):
    pic = slide.shapes.add_picture(str(ASSETS / name), Inches(x), Inches(y), width=Inches(w))
    pic.line.color.rgb = EDGE; pic.line.width = Pt(1.25)
    return pic


def arrow(slide, x, y, w=0.5, h=0.42):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = RED; a.line.fill.background(); a.shadow.inherit = False
    return a


def chrome(slide, n, section, title, subtitle, title_size=50):
    """Shared header/footer for content slides."""
    label(slide, 0.85, 0.5, f"{n:02d}  /  {section}", w=12)
    text(slide, 0.85, 0.85, 18.3, 1.0, [[(title, title_size, True, WHITE)]], anchor=MSO_ANCHOR.MIDDLE)
    if subtitle:
        text(slide, 0.85, 1.95, 18.3, 0.5, [[(subtitle, 22, False, MUTED)]])
    text(slide, 0.85, 10.55, 3.0, 0.35, [[(f"{n:02d} / 08", 14, True, DIM)]])
    text(slide, 0.85 + 3.0, 10.55, 9.0, 0.35, [[("TEAM CHAOS CARTEL  /  UNISYS PS 04", 14, True, DIM)]])
    text(slide, 15.9, 10.45, 3.25, 0.5, [[("CODERED’26", 24, True, RED)]], align=PP_ALIGN.RIGHT)


def bullets(items, size=17, color=WHITE, mark="•", mark_color=LABEL):
    return [[(f"{mark}  ", size, True, mark_color), (t, size, False, color)] for t in items]


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


# ---------------------------------------------------------------- slides
def s1_overview(s):
    text(s, 1.0, 1.95, 8, 0.75, [[("CODERED’26  ·  ROUND 2", 26, True, RED)]])
    text(s, 1.0, 2.65, 11.2, 1.55, [[("GrammaForge", 92, True, WHITE)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 1.0, 4.3, 10.8, 1.1, [[("Verified training data for languages the internet never saw.", 30, True, WHITE)]], line=1.0)
    text(s, 1.0, 5.55, 10.6, 0.95, [[("Give it a grammar, a semantic spec and 5–20 example programs. It generates, "
                                       "verifies and exports fine-tuning data, fully on-premise.", 19, False, MUTED)]])
    label(s, 1.0, 6.75, "TARGET USERS")
    text(s, 1.0, 7.1, 10.6, 0.8, [[("Enterprise language teams and AI model developers at banks, insurers and "
                                     "mainframe vendors running COBOL or in-house languages.", 19, False, WHITE)]])
    box(s, 1.0, 8.3, 10.6, 1.55, fill=CARD, accent=RED)
    label(s, 1.3, 8.48, "TEAM CHAOS CARTEL  /  UNISYS PROBLEM STATEMENT 04", w=10)
    text(s, 1.3, 8.9, 10.1, 0.8, [[("Mihir Govind ", 21, True, WHITE), ("(Lead)", 17, False, MUTED),
                                    ("   ·   Jayanth M   ·   Nandi R   ·   Taaruni", 21, True, WHITE)]])
    # right: real product view + headline numbers
    picture(s, "r2_city.png", 12.5, 1.8, 6.3).line.fill.background()
    text(s, 12.35, 6.85, 6.85, 0.6, [[("COBOL COVERAGE SKYLINE FROM OUR WORKING APP", 12, True, LABEL)],
                                     [("one tower per grammar construct, height = verified examples", 12, False, MUTED)]], space=2)
    stats = [("1,994", "verified training pairs"), ("401 / 401", "programs pass re-validation"),
             ("4", "languages, zero code changes"), ("0", "lines of proprietary code used")]
    for i, (num, lab) in enumerate(stats):
        x = 12.35 + (i % 2) * 3.5
        y = 7.45 + (i // 2) * 1.25
        text(s, x, y, 3.35, 0.65, [[(num, 34, True, RED if i == 1 else WHITE)]])
        text(s, x, y + 0.66, 3.35, 0.4, [[(lab, 14, False, MUTED)]])
    notes(s, "~45 s. Each member introduces themselves and their real contribution first. "
             "Then: GrammaForge turns a grammar, a semantic spec and a few seed programs into verified training "
             "data for proprietary languages. Users: enterprise language teams and model developers.")


def s2_problem(s):
    chrome(s, 2, "PROBLEM & PROPOSED SOLUTION", "Problem & Proposed Solution",
           "How do you train an AI model on a language whose code can’t be shared?")
    box(s, 0.85, 2.9, 7.2, 5.65, fill=CARD)
    label(s, 1.15, 3.12, "THE PROBLEM")
    items = [("01", "No public data", "Proprietary languages have almost no code online, so AI models never learn them."),
             ("02", "Code can’t leave", "Production code is confidential and can’t be sent to a cloud AI tool."),
             ("03", "Plausible ≠ valid", "General models write code that looks right but breaks syntax or business rules.")]
    for i, (n, h, b) in enumerate(items):
        y = 3.6 + i * 1.62
        text(s, 1.15, y, 0.7, 0.5, [[(n, 22, True, RED)]])
        text(s, 1.85, y, 5.95, 1.5, [[(h, 22, True, WHITE)], [(b, 16, False, MUTED)]], space=4)
    # solution flow
    label(s, 8.5, 2.9, "OUR SOLUTION")
    ins = [("grammar.lark", "what can be written"), ("spec.yaml", "what makes it valid"), ("5–20 seeds", "what it looks like")]
    for i, (h, b) in enumerate(ins):
        y = 3.35 + i * 1.12
        box(s, 8.5, y, 3.05, 0.98, fill=CARD2)
        text(s, 8.7, y + 0.1, 2.75, 0.8, [[(h, 17, True, WHITE, MONO)], [(b, 13, False, MUTED)]], space=2)
    arrow(s, 11.68, 4.55)
    box(s, 12.3, 3.35, 3.35, 3.22, fill=CARD2, edge=RED)
    text(s, 12.5, 3.5, 3.0, 3.0, [[("GrammaForge", 22, True, WHITE)],
                                  [("learn style from seeds", 16, False, MUTED)],
                                  [("generate new programs", 16, False, MUTED)],
                                  [("verify every candidate", 16, True, LABEL)],
                                  [("build tasks from parse trees", 16, False, MUTED)]], space=9)
    arrow(s, 15.78, 4.55)
    box(s, 16.4, 3.35, 2.75, 3.22, fill=CARD2)
    text(s, 16.6, 3.5, 2.4, 3.0, [[("Verified dataset", 19, True, WHITE)],
                                  [("generate", 14, False, MUTED)], [("explain", 14, False, MUTED)],
                                  [("complete", 14, False, MUTED)], [("fix the bug", 14, False, MUTED)],
                                  [("JSONL · train / val", 13, True, GREEN)]], space=5)
    text(s, 8.5, 6.95, 10.65, 1.6, [[("Only programs that pass the reference parser and the semantic rules are exported. "
                                      "Everything runs offline, on-premise: no customer code ever leaves the machine.",
                                      18, False, WHITE)]], line=1.1)
    box(s, 0.85, 8.95, 18.3, 1.15, fill=CARD, accent=RED)
    text(s, 1.2, 9.05, 17.8, 0.95, [[("ONE ENGINE, ANY LANGUAGE   ", 15, True, LABEL),
                                     ("COBOL, SQL and two custom DSLs share one engine. A new language needs a spec, not new code.", 18, True, WHITE)]],
         anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "~75 s. Three problems: no data, confidentiality, plausible-but-wrong code (e.g. COBOL moving text into a "
             "numeric field). Solution: three safe inputs in, verified instruction-code pairs out, all on-premise.")


def s3_prototype(s):
    chrome(s, 3, "WORKING PROTOTYPE", "Working Prototype",
           "A working web console: run the engine, inspect every example, export the dataset.")
    steps = [("01", "Choose a language", "Bundled COBOL, SQL, two DSLs, or paste a brand-new one."),
             ("02", "Run and verify live", "Offline engine or a local Ollama LLM. Every candidate is checked."),
             ("03", "Inspect the data", "Real instruction–code pairs with their validation checks."),
             ("04", "Export in one click", "ZIP: OpenAI chat + Alpaca JSONL, train / val split, run report.")]
    for i, (n, h, b) in enumerate(steps):
        y = 2.95 + i * 1.42
        text(s, 0.85, y, 0.7, 0.5, [[(n, 22, True, RED)]])
        text(s, 1.6, y, 5.9, 1.35, [[(h, 22, True, WHITE)], [(b, 16, False, MUTED)]], space=3)
    box(s, 0.85, 8.85, 6.7, 1.2, fill=CARD, accent=RED)
    text(s, 1.15, 8.95, 6.3, 1.0, [[("RUN IT  ", 13, True, LABEL), ("python -m grammaforge.web", 15, True, WHITE, MONO)],
                                   [("opens the console at 127.0.0.1:8765, local only", 14, False, MUTED)]],
         anchor=MSO_ANCHOR.MIDDLE, space=3)
    picture(s, "r2_run.png", 8.05, 3.54, 11.1)
    text(s, 8.05, 8.67, 11.1, 0.8, [[("LIVE COBOL RUN  ", 14, True, LABEL),
                                     ("200 requested · 1,256 checked · 1,063 rejected · 193 accepted · 100% coverage · 22 s", 16, False, WHITE)]])
    notes(s, "~45 s. Walk the four steps; the screenshot is a real COBOL run from today. Say we will show it live at the end.")


def s4_tech(s):
    chrome(s, 4, "DEVELOPMENT PROGRESS & TECHNICAL IMPLEMENTATION", "Development Progress & Technical Implementation",
           "Five-stage pipeline: nothing reaches the dataset without passing verification.", title_size=44)
    stages = [("INGEST", "Read grammar, YAML spec and seeds; learn the seed style."),
              ("SAMPLE", "Target the grammar constructs that still have too few examples."),
              ("GENERATE", "Offline engine, or a local LLM rewrite for realism."),
              ("VERIFY", "Parser, semantic rules, round-trip and duplicate checks."),
              ("EXPORT", "Tasks built from parse trees; JSONL with a run report.")]
    w, gap = 3.38, 0.35
    for i, (h, b) in enumerate(stages):
        x = 0.85 + i * (w + gap)
        hot = h == "VERIFY"
        box(s, x, 2.9, w, 2.05, fill=CARD2 if hot else CARD, edge=RED if hot else EDGE)
        label(s, x + 0.22, 3.08, f"0{i + 1}  {h}", w=w - 0.3)
        text(s, x + 0.22, 3.55, w - 0.4, 1.35, [[(b, 16, False, WHITE)]])
        if i < 4:
            arrow(s, x + w + 0.03, 3.75, w=0.29, h=0.32)
    cols = [("TECHNOLOGY STACK", [("Python 3.13", "core engine"), ("Lark (Earley)", "grammar parsing"),
                                  ("YAML specs", "semantic rules, no code"), ("pytest", "79 automated tests"),
                                  ("HTML / JS console", "stdlib web server"), ("Ollama", "optional local LLM")], None),
            ("COMPLETED", ["Verified generation engine", "4 languages including COBOL",
                           "4 task types incl. verified bug-fix", "Live web console + one-click export",
                           "LLM mode with re-verification and fallback"], GREEN),
            ("IN PROGRESS / NEXT", ["Profile large runs (10k+ programs)", "Pilot on an enterprise dialect",
                                    "Fine-tune a model and benchmark it", "Hosted read-only showcase"], LABEL)]
    for i, (h, items, mk) in enumerate(cols):
        x = 0.85 + i * 6.2
        box(s, x, 5.3, 5.9, 4.8, fill=CARD)
        label(s, x + 0.3, 5.5, h, w=5.4)
        if mk is None:
            paras = [[(a, 20, True, WHITE), (f"   {b}", 16, False, MUTED)] for a, b in items]
        else:
            paras = bullets(items, size=19, mark="✓" if mk is GREEN else "→", mark_color=mk)
        text(s, x + 0.3, 6.05, 5.35, 4.0, paras, space=14)
    notes(s, "~70 s. Explain the five stages; stress VERIFY. Then the stack, what is done, what is next. "
             "If you added specific features since Round 1, say them here.")


def s5_results(s):
    chrome(s, 5, "TESTING, VALIDATION & RESULTS", "Testing, Validation & Results",
           "Seeded offline benchmark across 4 languages (seed 42). Fine-tuned model gains are not yet measured.")
    stats = [("401 / 401", "shipped programs pass re-validation", RED), ("1,994", "verified training pairs exported", WHITE),
             ("529", "invalid candidates rejected", WHITE), ("79", "automated tests passing", WHITE)]
    for i, (n, l, c) in enumerate(stats):
        x = 0.85 + i * 4.62
        text(s, x, 2.75, 4.4, 0.8, [[(n, 44, True, c)]])
        text(s, x, 3.55, 4.4, 0.4, [[(l, 15, False, MUTED)]])
    rows = [("Language", "Pairs", "Constructs hit 1+", "Constructs hit 3+"),
            ("COBOL", "315", "98.5%", "92.3%"), ("SQL", "500", "100%", "96.6%"),
            ("WorkflowDSL", "605", "100%", "97.4%"), ("QueryDSL", "574", "100%", "100%")]
    tbl = s.shapes.add_table(5, 4, Inches(0.85), Inches(4.3), Inches(10.4), Inches(3.9)).table
    widths = [3.2, 1.9, 2.65, 2.65]
    for j, wd in enumerate(widths):
        tbl.columns[j].width = Inches(wd)
    for i, r in enumerate(rows):
        tbl.rows[i].height = Inches(0.78)
        for j, v in enumerate(r):
            c = tbl.cell(i, j)
            c.fill.solid(); c.fill.fore_color.rgb = CARD2 if i == 0 else CARD
            c.margin_left = c.margin_right = Inches(0.2)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]; p.text = ""
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            run = p.add_run(); run.text = v
            f = run.font; f.name = FONT; f.size = Pt(16 if i == 0 else 19)
            f.bold = i == 0 or j == 0; f.color.rgb = LABEL if i == 0 else WHITE
    box(s, 11.6, 4.3, 7.55, 3.9, fill=CARD)
    label(s, 11.9, 4.5, "TESTS CONDUCTED")
    text(s, 11.9, 4.95, 7.05, 3.2, bullets([
        "Replay: every shipped program re-checked by both validators",
        "Bug-fix tasks: each injected bug confirmed by the validator",
        "Faithfulness: every name in an instruction exists in its code",
        "Leak check: no program in both train and validation",
        "79 pytest unit and end-to-end tests"], size=17), space=11)
    box(s, 0.85, 8.5, 18.3, 1.6, fill=CARD, accent=RED)
    label(s, 1.2, 8.66, "KEY LEARNING  /  REAL REJECTION FROM THE EXPORT LOG", w=12)
    text(s, 1.2, 9.08, 9.0, 0.6, [[('01 HOURS-WORKED PIC 9(4) VALUE "ALICE" .', 21, True, WHITE, MONO)]])
    text(s, 10.3, 9.02, 8.7, 0.95, [[("PARSER  PASS", 15, True, GREEN), ("   ·   ", 15, False, DIM),
                                     ("SEMANTIC CHECK  REJECT", 15, True, LABEL)],
                                    [("A parser alone is not enough: a numeric field can’t hold text.", 16, False, WHITE)]],
         space=3)
    notes(s, "~60 s. Read the four numbers, then the coverage table, then how we tested. End with the COBOL example: "
             "syntax passes, meaning fails, so it never reaches training data. Be clear model gains are not measured yet.")


def s6_roadmap(s):
    chrome(s, 6, "FUTURE IMPLEMENTATION ROADMAP", "Future Implementation Roadmap",
           "A six-week pilot on one real enterprise dialect, then scale.")
    line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(3.32), Inches(18.3), Inches(0.05))
    line.fill.solid(); line.fill.fore_color.rgb = EDGE; line.line.fill.background(); line.shadow.inherit = False
    phases = [("WEEKS 1–2", "Onboard the dialect", ["Reference parser + approved grammar", "Approved seed pack",
                                                    "Map semantic rules into YAML"], "repeatable baseline run"),
              ("WEEKS 3–4", "Scale and measure", ["Runs of 10k+ programs", "Track validity, coverage, diversity, speed",
                                                  "Close coverage gaps"], "measurable quality report"),
              ("WEEKS 5–6", "Prove model value", ["Fine-tune a code model on the data", "Compare to baseline on held-out tasks",
                                                  "Pilot user review"], "evidence for a go / no-go")]
    for i, (wk, h, items, dl) in enumerate(phases):
        x = 0.85 + i * 6.2
        dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(3.14), Inches(0.42), Inches(0.42))
        dot.fill.solid(); dot.fill.fore_color.rgb = RED; dot.line.fill.background(); dot.shadow.inherit = False
        box(s, x, 3.85, 5.9, 3.85, fill=CARD)
        label(s, x + 0.3, 4.05, wk, w=5.3)
        text(s, x + 0.3, 4.45, 5.3, 0.6, [[(h, 24, True, WHITE)]])
        text(s, x + 0.3, 5.15, 5.35, 1.8, bullets(items, size=18), space=9)
        text(s, x + 0.3, 7.08, 5.35, 0.45, [[("Deliver: ", 15, True, LABEL), (dl, 15, True, WHITE)]])
    box(s, 0.85, 8.05, 11.95, 2.05, fill=CARD, accent=RED)
    label(s, 1.2, 8.22, "PLANNED ENHANCEMENTS")
    text(s, 1.2, 8.62, 11.4, 1.45, bullets([
        "Dialect packs for more legacy languages (PL/I, JCL, RPG)",
        "CI hook: regenerate data automatically when the grammar changes",
        "Richer semantic checks taken from the reference compiler"], size=17), space=5)
    box(s, 13.05, 8.05, 6.1, 2.05, fill=CARD)
    label(s, 13.35, 8.22, "PILOT NEEDS")
    text(s, 13.35, 8.62, 5.6, 1.45, bullets(["A language expert", "Reference parser, grammar + seeds",
                                             "One local workstation"], size=17), space=5)
    notes(s, "~45 s. Three two-week phases with a concrete deliverable each, then enhancements and what a pilot needs.")


def s7_feasibility(s):
    chrome(s, 7, "FEASIBILITY, SCALABILITY & TEAM READINESS", "Feasibility, Scalability & Team Readiness",
           "Runs on a laptop today; scales by adding language specs, not code.", title_size=46)
    cols = [("FEASIBLE TODAY", ["Offline on one laptop: no GPU, no cloud", "20 COBOL programs verified in 5 s",
                                "Working prototype with 79 tests"]),
            ("SCALES BY DESIGN", ["New language = grammar + YAML + seeds", "4 languages on the same code",
                                  "Parallel verification workers"]),
            ("ADOPTION", ["Banks, insurers, mainframe vendors", "On-premise: customer code never leaves",
                          "Standard JSONL for any fine-tuning stack"])]
    for i, (h, items) in enumerate(cols):
        x = 0.85 + i * 6.2
        box(s, x, 2.85, 5.9, 2.85, fill=CARD)
        label(s, x + 0.3, 3.05, h, w=5.3)
        text(s, x + 0.3, 3.5, 5.35, 2.2, bullets(items, size=18), space=12)
    label(s, 0.85, 6.15, "RISK")
    label(s, 5.0, 6.15, "MITIGATION")
    risks = [("Incomplete semantic spec", "Pair with a language expert; every rejection is logged to add rules."),
             ("Low yield on strict languages", "Coverage-targeted sampling; failed candidates never reach training files."),
             ("Unproven at very large scale", "Profile parser cost and memory in the pilot before adding workers.")]
    for i, (r, m) in enumerate(risks):
        y = 6.6 + i * 1.12
        ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(y - 0.08), Inches(11.75), Inches(0.02))
        ln.fill.solid(); ln.fill.fore_color.rgb = EDGE; ln.line.fill.background(); ln.shadow.inherit = False
        text(s, 0.85, y, 4.0, 0.75, [[(r, 18, True, WHITE)]])
        text(s, 5.0, y, 7.6, 0.8, [[(m, 17, False, MUTED)]])
    box(s, 12.9, 6.1, 6.25, 4.0, fill=CARD, accent=RED)
    label(s, 13.2, 6.3, "TEAM READINESS")
    text(s, 13.2, 6.75, 5.75, 3.3, [[("Built the full working prototype.", 18, True, WHITE)],
                                    *bullets(["Language spec and semantic rules", "Verification and testing",
                                              "Web console and on-prem deployment"], size=17),
                                    [("Ready to start a six-week pilot.", 18, True, LABEL)]], space=10)
    notes(s, "~45 s. Feasible now, scales by spec, who adopts it. Name the risks honestly with mitigations, then team readiness.")


def s8_team(s):
    text(s, 2.0, 1.55, 14, 1.6, [[("TEAM DETAILS", 88, False, WHITE)]], anchor=MSO_ANCHOR.MIDDLE)
    rows = [("Team Leader Name:", "Mihir Govind"), ("Member 1 Name:", "Jayanth M"),
            ("Member 2 Name:", "Nandi R"), ("Member 3 Name:", "Taaruni")]
    text(s, 2.0, 3.85, 9.5, 2.6, [[(a + "  ", 26, True, MUTED), (b, 26, True, WHITE)] for a, b in rows], space=10)
    text(s, 2.0, 6.9, 9.5, 1.2, [[("Phone Number:  ", 26, True, MUTED), (PHONE, 26, True, WHITE)],
                                 [("Email ID:  ", 26, True, MUTED), (EMAIL, 26, True, WHITE)]], space=10)
    box(s, 12.2, 3.85, 6.95, 4.25, fill=CARD, edge=RED)
    label(s, 12.55, 4.1, "NEXT: LIVE DEMO")
    text(s, 12.55, 4.6, 6.3, 3.4, [[("Watch it work.", 30, True, WHITE)],
                                   *bullets(["Run COBOL live and watch it verify", "Open a real bug-fix pair",
                                             "Export the dataset in one click",
                                             "Paste a new language, zero code"], size=20)], space=12)
    text(s, 15.9, 10.45, 3.25, 0.5, [[("CODERED’26", 24, True, RED)]], align=PP_ALIGN.RIGHT)
    notes(s, "~10 s. Read the team details, then stop presenting and switch to the running app at 127.0.0.1:8765.")


def main() -> None:
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    builders = [s1_overview, s2_problem, s3_prototype, s4_tech, s5_results, s6_roadmap, s7_feasibility, s8_team]
    assert len(prs.slides) == 8, "expected the 8-slide Round 2 template"
    for slide, build in zip(prs.slides, builders):
        clear(slide)
        build(slide)
    prs.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()

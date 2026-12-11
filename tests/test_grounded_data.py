"""
tests/test_grounded_data.py - the guarantees GrammaForge claims against the brief:

* every node of every seed maps back to a grammar alternative (coverage is exact)
* instructions only name identifiers / literals that exist in the response
* bugfix inputs really fail the reference parser / validator, outputs pass
* seed-learned layout never changes the token stream
* end-to-end: every shipped program is verified, no seed is copied verbatim,
  coverage is computed on accepted data
"""
import json
from pathlib import Path

import pytest
from lark.exceptions import LarkError

from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.validators import SemanticValidator
from grammaforge.core.altmatch import AltMatcher, construct_features
from grammaforge.core.describe import Describer, generate_instruction, GENERATE_STYLES
from grammaforge.core.lexicon import LayoutModel, SeedLexicon, iter_tokens
from grammaforge.core.tasks import TaskBuilder
from grammaforge.core import quality
from grammaforge.pipeline import Pipeline, PipelineConfig

DSLS = ["workflow_dsl", "query_dsl", "cobol_dsl", "sql_dsl"]


def _load(dsl):
    root = Path("examples") / dsl
    g = GrammarLoader(root / "grammar.lark")
    v = SemanticValidator(root / "spec.yaml")
    seeds = [f.read_text(encoding="utf-8").strip() for f in sorted((root / "seeds").glob("*"))]
    trees = [g.parser().parse(s) for s in seeds]
    return g, v, seeds, trees


@pytest.mark.parametrize("dsl", DSLS)
def test_all_seeds_parse_and_validate(dsl):
    g, v, seeds, trees = _load(dsl)
    for src, tree in zip(seeds, trees):
        assert v.validate(tree, src) == [], src


@pytest.mark.parametrize("dsl", DSLS)
def test_alt_matcher_recognises_every_node(dsl):
    g, v, seeds, trees = _load(dsl)
    m = AltMatcher(g)
    for tree in trees:
        for node in tree.iter_subtrees():
            if str(node.data) in g.rule_map():
                assert m.match_node(node), f"unmatched {node.data}"


@pytest.mark.parametrize("dsl", DSLS)
def test_construct_features_cover_every_alternative(dsl):
    g, *_ = _load(dsl)
    feats = construct_features(g)
    assert set(feats) == set(g.alternatives())
    assert all(fs and fs[0] == k.split(":")[0] for k, fs in feats.items())


@pytest.mark.parametrize("dsl", DSLS)
def test_grounded_instructions_only_name_real_entities(dsl):
    g, v, seeds, trees = _load(dsl)
    d = Describer(v.spec, g.terminal_literals())
    for src, tree in zip(seeds, trees):
        desc = d.describe(tree)
        for style in GENERATE_STYLES:
            instr = generate_instruction(desc, d.display_name, d.artifact, style)
            prec, _ = quality.faithfulness(instr, src, desc.entities)
            assert prec == 1.0, (style, instr)


@pytest.mark.parametrize("dsl", DSLS)
def test_layout_preserves_tokens(dsl):
    g, v, seeds, trees = _load(dsl)
    layout = LayoutModel(seeds, trees, g.terminal_literals())
    for tree in trees:
        flat = " ".join(str(t) for t, _ in iter_tokens(tree))
        out = layout.format(flat, g.parser().parse(flat))
        again = g.parser().parse(out)
        assert [str(t) for t, _ in iter_tokens(again)] == [str(t) for t, _ in iter_tokens(tree)]


@pytest.mark.parametrize("dsl", DSLS)
def test_bugfix_pairs_are_real_defects(dsl):
    g, v, seeds, trees = _load(dsl)
    lit = g.terminal_literals()
    tb = TaskBuilder(Describer(v.spec, lit), v, g.parser(),
                     LayoutModel(seeds, trees, lit), lit)
    made = 0
    for src, tree in zip(seeds, trees):
        bug = tb.make_bug(src, tree)
        if not bug:
            continue
        buggy, kind, err = bug
        made += 1
        try:
            t = g.parser().parse(buggy)
            assert v.validate(t, buggy), f"{kind} produced a valid program"
        except LarkError:
            pass
    assert made > 0


def test_value_range_checks_only_own_value(tmp_path):
    g, v, *_ = _load("cobol_dsl")
    src = ('IDENTIFICATION DIVISION. PROGRAM-ID. X. DATA DIVISION. WORKING-STORAGE SECTION. '
           '01 A PIC 9(3) VALUE 0 . PROCEDURE DIVISION. PERFORM 5 TIMES MOVE 750 TO A . '
           'END-PERFORM. STOP RUN.')
    assert v.validate(g.parser().parse(src), src) == []


def test_forbid_pattern_catches_type_mismatch():
    g, v, *_ = _load("cobol_dsl")
    src = ('IDENTIFICATION DIVISION. PROGRAM-ID. X. DATA DIVISION. WORKING-STORAGE SECTION. '
           '01 A PIC 9(3) VALUE "ALICE" . PROCEDURE DIVISION. DISPLAY A . STOP RUN.')
    errs = v.validate(g.parser().parse(src), src)
    assert any("forbid_pattern" in e for e in errs)


def test_seed_lexicon_learns_naming_convention():
    g, v, seeds, trees = _load("cobol_dsl")
    lex = SeedLexicon(trees, g.terminal_literals())
    name = lex.synthesize("NAME")
    assert name and name == name.upper() and "-" in name


@pytest.mark.parametrize("dsl", ["cobol_dsl", "sql_dsl"])
def test_pipeline_ships_only_verified_novel_programs(tmp_path, dsl):
    cfg = PipelineConfig(dsl_path=Path("examples") / dsl, n_samples=15, backend="mock",
                         max_depth=10, max_retries=1, run_id=f"t_{dsl}", n_eval=3,
                         k_shot=2, max_rounds=4, seed=3)
    p = Pipeline(cfg)
    p._run_dir = tmp_path / dsl
    p._run_dir.mkdir(parents=True)
    res = p.run_sync()
    assert res.success, res.error
    g, v, seeds, _ = _load(dsl)
    norm_seeds = {" ".join(s.split()) for s in seeds}
    report = json.loads((p._run_dir / "report.json").read_text())
    assert report["coverage_basis"].startswith("accepted")
    assert report["quality"]["instruction_precision_pct"] == 100.0
    tasks = set()
    for line in (p._run_dir / "dataset_alpaca.jsonl").read_text().splitlines():
        rec = json.loads(line)
        meta = rec["metadata"]
        tasks.add(meta["task_type"])
        program = meta.get("program", rec["output"])
        tree = g.parser().parse(program)
        assert v.validate(tree, program) == []
        assert " ".join(program.split()) not in norm_seeds
        if meta["task_type"] in ("generate", "bugfix", "complete"):
            assert rec["output"] == program
    assert {"generate", "explain"} <= tasks
    assert (p._run_dir / "DATASET_CARD.md").exists()

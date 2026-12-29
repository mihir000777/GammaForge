"""
tests/test_sampler.py — Tests for CoverageSampler
"""
from pathlib import Path
import random

import pytest
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.sampler import CoverageSampler
from grammaforge.core.coverage import CoverageTracker
from grammaforge.core.validators import SemanticValidator

WF = Path("examples/workflow_dsl/grammar.lark")


@pytest.fixture
def loader():
    return GrammarLoader(WF)


@pytest.fixture
def tracker(loader):
    return CoverageTracker(loader.alternatives())


def test_sample_returns_nonempty_string(loader):
    s = CoverageSampler(loader)
    result = s.sample()
    assert isinstance(result, str)
    assert len(result) > 0, "sample() must never return empty string"


def test_sample_batch_length(loader):
    s = CoverageSampler(loader)
    batch = s.sample_batch(10)
    assert len(batch) == 10


def test_samples_vary(loader):
    """Derivation must be non-deterministic (not all identical)."""
    s = CoverageSampler(loader)
    batch = s.sample_batch(20)
    assert len(set(batch)) > 1


def test_coverage_increases_with_sampling(loader, tracker):
    """Coverage % must increase as more samples are drawn."""
    s = CoverageSampler(loader, coverage_tracker=tracker)
    s.sample_batch(5)
    pct_a = tracker.coverage_pct()
    s.sample_batch(50)
    pct_b = tracker.coverage_pct()
    assert pct_b >= pct_a


def test_no_placeholder_artifacts_in_literal_positions(loader):
    """
    Amendment #1: literal terminals must emit actual text, not __PLACEHOLDER__
    tokens in positions where the grammar has keywords.
    """
    s = CoverageSampler(loader)
    # Sample many to maximise chance of hitting keyword positions
    samples = s.sample_batch(30)
    # At least some samples should contain 'workflow' (a literal keyword)
    keyword_found = any("workflow" in prog for prog in samples)
    assert keyword_found, "Keyword 'workflow' never appeared — literal emission broken"


def test_depth_limit_does_not_produce_empty(loader):
    """Amendment #2: at max depth the sampler must still produce a non-empty string."""
    s = CoverageSampler(loader, max_depth=2)
    for _ in range(10):
        result = s.sample()
        assert len(result.strip()) > 0, "Empty output at max depth"


def _hinted(loader, validator, **kw):
    return CoverageSampler(
        loader,
        spec_declare_rules=validator.spec_declare_rules(),
        spec_use_rules=validator.spec_use_rules(),
        spec_unique_rules=validator.spec_unique_rules(),
        spec_required_children=validator.spec_required_children(),
        spec_reference_rules=validator.spec_reference_rules(),
        **kw,
    )


def test_references_point_at_defined_names(loader):
    """Triggers only run steps the program defines, even when the step comes later."""
    random.seed(0)
    v = SemanticValidator(WF.parent / "spec.yaml")
    refs = 0
    for prog in _hinted(loader, v).sample_batch(150):
        tree = loader.parser().parse(prog)
        steps = {str(t.children[1]) for t in tree.find_data("step_block")}
        used = [str(t.children[1]) for t in tree.find_data("step_ref")]
        refs += len(used)
        assert not steps or set(used) <= steps, prog
    assert refs > 50


def test_forbidden_patterns_are_avoided(loader):
    """Also near the depth limit, where the cheapest expression is always a constant."""
    random.seed(0)
    v = SemanticValidator(WF.parent / "spec.yaml")
    s = _hinted(loader, v, spec_forbidden_patterns=v.spec_forbidden_patterns())
    conditions = 0
    for prog in s.sample_batch(150):
        tree = loader.parser().parse(prog)
        conditions += len(list(tree.find_data("condition")))
        assert not [e for e in v.validate(tree, prog) if "forbid_pattern" in e], prog
    assert conditions > 50


def test_unavoidable_pattern_still_terminates(loader):
    tracker = CoverageTracker(loader.alternatives())
    s = CoverageSampler(loader, attempt_tracker=tracker, spec_forbidden_patterns={"workflow": ["."]})
    assert "workflow" in s.sample()
    # discarded tries are not counted as attempts: one hit per workflow in the output
    assert tracker.hit_count("start:0") + tracker.hit_count("start:1") <= 1


def test_every_name_of_a_reference_node_is_defined(tmp_path):
    (tmp_path / "grammar.lark").write_text(
        'start: transfer account account\n'
        'account: "account" NAME ";"\n'
        'transfer: "transfer" "from" NAME "to" NAME ";"\n'
        'NAME: /[a-z_][a-z0-9_]*/\n'
        '%ignore /\\s+/\n', encoding="utf-8")
    loader = GrammarLoader(tmp_path / "grammar.lark")
    sampler = CoverageSampler(loader, spec_reference_rules={"transfer": "account"})
    for src in sampler.sample_batch(20):
        words = src.split()   # transfer from A to B ; account C ; account D ;
        assert {words[2], words[4]} <= {words[7], words[10]}, src

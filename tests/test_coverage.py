"""
tests/test_coverage.py — Tests for CoverageTracker
"""
from pathlib import Path
import pytest
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.coverage import CoverageTracker

WF = Path("examples/workflow_dsl/grammar.lark")


@pytest.fixture
def alts():
    return GrammarLoader(WF).alternatives()


def test_initial_coverage_is_zero(alts):
    t = CoverageTracker(alts)
    assert t.coverage_pct() == 0.0


def test_record_hit_increments(alts):
    t = CoverageTracker(alts)
    key = alts[0]
    t.record_hit(key)
    assert t.hit_count(key) == 1


def test_coverage_pct_reaches_100(alts):
    t = CoverageTracker(alts)
    for a in alts:
        t.record_hit(a)
    assert t.coverage_pct() == 100.0


def test_unknown_key_ignored(alts):
    t = CoverageTracker(alts)
    t.record_hit("__UNKNOWN__:99")  # must not raise
    assert t.hit_count("__UNKNOWN__:99") == 0


def test_heatmap_data_length(alts):
    t = CoverageTracker(alts)
    keys, counts = t.heatmap_data()
    assert len(keys) == len(alts)
    assert len(counts) == len(alts)


def test_serialise_roundtrip(alts, tmp_path):
    t = CoverageTracker(alts)
    t.record_hit(alts[0])
    p = tmp_path / "cov.json"
    t.save(p)
    t2 = CoverageTracker.load(p)
    assert t2.hit_count(alts[0]) == 1
    assert t2.coverage_pct() == t.coverage_pct()

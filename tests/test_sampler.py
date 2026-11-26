"""
tests/test_sampler.py — Tests for CoverageSampler
"""
from pathlib import Path
import pytest
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.sampler import CoverageSampler
from grammaforge.core.coverage import CoverageTracker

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

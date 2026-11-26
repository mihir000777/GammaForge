"""
tests/test_roundtrip.py — Tests for RoundTrip
"""
from pathlib import Path
import pytest
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.roundtrip import RoundTrip

WF = Path("examples/workflow_dsl/grammar.lark")


@pytest.fixture
def rt():
    loader = GrammarLoader(WF)
    return RoundTrip(loader.parser())


VALID = """\
workflow rt_test {
  step run_step {
    action process_logs ( ) ;
  }
}
"""

INVALID = "this is not valid DSL at all !!!"


def test_valid_program_passes(rt):
    ok, err = rt.check(VALID)
    assert ok, f"Round-trip failed on valid program: {err}"


def test_invalid_program_fails(rt):
    ok, _ = rt.check(INVALID)
    assert not ok


def test_seed_01_passes(rt):
    seed = Path("examples/workflow_dsl/seeds/seed_01.wf").read_text()
    ok, err = rt.check(seed)
    assert ok, f"seed_01 failed round-trip: {err}"

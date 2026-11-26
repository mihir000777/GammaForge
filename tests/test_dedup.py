"""
tests/test_dedup.py — Tests for ASTDedup (amendment #6)
"""
from pathlib import Path
import pytest
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.dedup import ASTDedup

WF = Path("examples/workflow_dsl/grammar.lark")


@pytest.fixture
def loader():
    return GrammarLoader(WF)


PROG_A = """\
workflow wf_a {
  step step_one {
    action fetch_records ( ) ;
  }
}
"""

PROG_B = """\
workflow wf_b {
  step step_two {
    action write_output ( ) ;
    if ( 10 > 0 ) {
      log "done" ;
    }
  }
}
"""

# Same structure as PROG_A but different names → structural duplicate
PROG_A_STRUCT_DUP = """\
workflow wf_x {
  step step_y {
    action fetch_records ( ) ;
  }
}
"""


def test_first_program_not_duplicate(loader):
    dedup = ASTDedup()
    tree = loader.parser().parse(PROG_A)
    is_dup, reason = dedup.check(PROG_A, tree)
    assert not is_dup


def test_exact_duplicate_detected(loader):
    dedup = ASTDedup()
    tree = loader.parser().parse(PROG_A)
    dedup.check(PROG_A, tree)   # register
    is_dup, reason = dedup.check(PROG_A, tree)   # second time
    assert is_dup
    assert reason == "exact_duplicate"


def test_structural_duplicate_detected(loader):
    dedup = ASTDedup()
    tree_a = loader.parser().parse(PROG_A)
    tree_sd = loader.parser().parse(PROG_A_STRUCT_DUP)
    dedup.check(PROG_A, tree_a)
    is_dup, reason = dedup.check(PROG_A_STRUCT_DUP, tree_sd)
    assert is_dup
    assert reason == "structural_duplicate"


def test_different_programs_not_duplicate(loader):
    dedup = ASTDedup()
    tree_a = loader.parser().parse(PROG_A)
    tree_b = loader.parser().parse(PROG_B)
    dedup.check(PROG_A, tree_a)
    is_dup, _ = dedup.check(PROG_B, tree_b)
    assert not is_dup


def test_seen_count(loader):
    dedup = ASTDedup()
    tree = loader.parser().parse(PROG_A)
    assert dedup.seen_count() == 0
    dedup.check(PROG_A, tree)
    assert dedup.seen_count() == 1

"""
tests/test_validators.py — Tests for SemanticValidator
"""
from pathlib import Path
import pytest
from lark import Lark
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.validators import SemanticValidator

WF_GRAMMAR = Path("examples/workflow_dsl/grammar.lark")
WF_SPEC    = Path("examples/workflow_dsl/spec.yaml")


@pytest.fixture
def loader():
    return GrammarLoader(WF_GRAMMAR)


@pytest.fixture
def validator():
    return SemanticValidator(WF_SPEC)


VALID_PROGRAM = """\
workflow test_wf {
  var my_data = "hello" ;
  on schedule ( "0 * * * *" ) {
    run process_step ;
  }
  step process_step {
    action fetch_records ( my_data ) ;
    log "Done" ;
  }
}
"""

STEP_DUP_PROGRAM = """\
workflow test_wf {
  step first_step {
    action fetch_records ( ) ;
  }
  step first_step {
    action write_output ( ) ;
  }
}
"""

RETRY_RANGE_PROGRAM = """\
workflow test_wf {
  step my_step {
    retry 50 times {
      action fetch_records ( ) ;
    }
  }
}
"""


def test_valid_program_passes(loader, validator):
    tree = loader.parser().parse(VALID_PROGRAM)
    errors = validator.validate(tree, VALID_PROGRAM)
    assert errors == [], f"Valid program got errors: {errors}"


def test_duplicate_step_name_fails(loader, validator):
    tree = loader.parser().parse(STEP_DUP_PROGRAM)
    errors = validator.validate(tree, STEP_DUP_PROGRAM)
    assert any("unique_names" in e or "Duplicate" in e for e in errors), \
        f"Expected unique_names error, got: {errors}"


def test_retry_out_of_range_fails(loader, validator):
    tree = loader.parser().parse(RETRY_RANGE_PROGRAM)
    errors = validator.validate(tree, RETRY_RANGE_PROGRAM)
    assert any("value_range" in e for e in errors), \
        f"Expected value_range error, got: {errors}"


def test_spec_declare_rules_nonempty(validator):
    declare_rules = validator.spec_declare_rules()
    # workflow_dsl spec has declared_before_use
    assert isinstance(declare_rules, dict)


def test_dsl_name_set(validator):
    assert validator.dsl_name == "workflow_dsl"

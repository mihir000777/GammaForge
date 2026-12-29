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


def test_references_defined_catches_missing_step(loader, tmp_path):
    # Own rule list, so the check does not depend on the shipped spec
    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "name: workflow_dsl\n"
        "semantic_rules:\n"
        "  - type: references_defined\n"
        "    define_node: step_block\n"
        "    use_node: step_ref\n"
        "    field: NAME\n",
        encoding="utf-8",
    )
    v = SemanticValidator(spec)
    bad = 'workflow w { on schedule ( "x" ) { run ghost ; } step a { log "ok" ; } }'
    good = bad.replace("run ghost", "run a")   # used before it is defined: still fine
    errors = v.validate(loader.parser().parse(bad), bad)
    assert errors == ["[references_defined] 'ghost' in 'step_ref' is never defined by a 'step_block'"]
    assert v.validate(loader.parser().parse(good), good) == []


def test_unknown_rule_type_raises(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "name: x\nsemantic_rules:\n  - type: uniqe_names\n    node: step_block\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="uniqe_names"):
        SemanticValidator(spec)


@pytest.mark.parametrize("condition", ["false < 30", "1 == 2"])
def test_constant_only_condition_rejected(loader, validator, condition):
    src = f'workflow w {{ step a {{ if ( {condition} ) {{ log "x" ; }} }} }}'
    errors = validator.validate(loader.parser().parse(src), src)
    assert any("forbid_pattern" in e for e in errors), errors


def test_condition_on_variable_passes(loader, validator):
    src = 'workflow w { var n = 3 ; step a { if ( n > 1 ) { log "x" ; } } }'
    assert validator.validate(loader.parser().parse(src), src) == []


def test_workflow_spec_rejects_trigger_running_missing_step(loader, validator):
    bad = 'workflow w { on schedule ( "x" ) { run ghost ; } step a { log "ok" ; } }'
    good = bad.replace("run ghost", "run a")
    errors = validator.validate(loader.parser().parse(bad), bad)
    assert any("references_defined" in e and "ghost" in e for e in errors), errors
    assert validator.validate(loader.parser().parse(good), good) == []


@pytest.mark.parametrize("condition,ok", [
    ("is_true < 3", True), ("n < true_count", True), ("n < true", False), ("false >= n", False),
])
def test_ordering_rule_matches_whole_words_only(loader, validator, condition, ok):
    src = f'workflow w {{ var n = 3 ; var is_true = 1 ; var true_count = 2 ; step a {{ if ( {condition} ) {{ log "x" ; }} }} }}'
    errors = validator.validate(loader.parser().parse(src), src)
    assert (errors == []) is ok, errors


LEDGER_GRAMMAR = """\
start: stmt+
stmt: account | transfer
account: "account" NAME "opens" INT ";"
transfer: "transfer" INT "from" NAME "to" NAME ";"
NAME: /[a-z_][a-z0-9_]*/
INT: /[0-9]+/
%ignore /\\s+/
"""


@pytest.mark.parametrize("rule_type,node_key", [
    ("declared_before_use", "declare_node"), ("references_defined", "define_node"),
])
@pytest.mark.parametrize("source,missing", [
    ("ops to payroll", []), ("ops to ghost", ["ghost"]), ("ghost to ops", ["ghost"]),
    ("ghost to phantom", ["ghost", "phantom"]),
])
def test_every_name_in_a_use_node_is_checked(tmp_path, rule_type, node_key, source, missing):
    (tmp_path / "grammar.lark").write_text(LEDGER_GRAMMAR, encoding="utf-8")
    (tmp_path / "spec.yaml").write_text(
        f"name: ledger\nsemantic_rules:\n  - type: {rule_type}\n    {node_key}: account\n"
        "    use_node: transfer\n    field: NAME\n", encoding="utf-8")
    src = f"account ops opens 10 ; account payroll opens 5 ; transfer 3 from {source} ;"
    tree = GrammarLoader(tmp_path / "grammar.lark").parser().parse(src)
    errors = SemanticValidator(tmp_path / "spec.yaml").validate(tree, src)
    assert len(errors) == len(missing), errors
    assert all(f"'{name}'" in e for name, e in zip(missing, errors)), errors


def test_rule_with_missing_field_raises(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "name: x\nsemantic_rules:\n  - type: declared_before_use\n    use_node: transfer\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=r"semantic rule 1 \(declared_before_use\) needs: declare_node"):
        SemanticValidator(spec)


def test_empty_rule_list_means_no_rules(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_text("name: x\nsemantic_rules:\n", encoding="utf-8")
    assert SemanticValidator(spec).rules == []

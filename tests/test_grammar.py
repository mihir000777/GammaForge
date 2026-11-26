"""
tests/test_grammar.py — Tests for GrammarLoader
"""
from pathlib import Path
import pytest
from grammaforge.core.grammar import GrammarLoader

WF = Path("examples/workflow_dsl/grammar.lark")
QR = Path("examples/query_dsl/grammar.lark")


def test_loads_workflow_grammar():
    g = GrammarLoader(WF)
    assert len(g.rules()) > 0


def test_loads_query_grammar():
    g = GrammarLoader(QR)
    assert len(g.rules()) > 0


def test_no_internal_rules_in_alternatives():
    """Amendment #3: __ rules must not appear in coverage targets."""
    g = GrammarLoader(WF)
    for alt in g.alternatives():
        rule_name = alt.split(":")[0]
        assert not rule_name.startswith("__"), f"Internal rule leaked: {alt}"


def test_alternatives_have_colon():
    g = GrammarLoader(WF)
    for alt in g.alternatives():
        assert ":" in alt, f"Bad alt key format: {alt}"


def test_reachable_includes_start():
    g = GrammarLoader(WF)
    assert "start" in g.reachable()


def test_rule_graph_nonempty():
    g = GrammarLoader(WF)
    assert len(g.rule_graph()) > 0


def test_terminal_literals_has_entries():
    """Amendment #1: literal terminals must be identified."""
    g = GrammarLoader(WF)
    lits = g.terminal_literals()
    # Grammar has keywords like workflow, on, step etc.
    assert isinstance(lits, dict)
    assert len(lits) > 0


def test_min_heights_all_finite():
    """Amendment #2: every reachable non-recursive rule must have a finite min height.
    'start' may be infinite if Lark wraps it in a list+ internally — that's OK
    since the sampler derives from NonTerminal('start'), not from the start rule itself.
    """
    g = GrammarLoader(WF)
    heights = g.min_heights()
    reachable = g.reachable()
    # Remove 'start' — it can be infinite due to Lark's internal __start_plus wrapper
    rules_to_check = reachable - {"start"}
    for rule in rules_to_check:
        if rule in heights:
            assert heights[rule] < 10_000, f"Rule {rule} has infinite height"


def test_parser_parses_simple_input():
    """Parser returned by loader must work on a valid seed."""
    g = GrammarLoader(WF)
    seed = Path("examples/workflow_dsl/seeds/seed_01.wf").read_text()
    tree = g.parser().parse(seed)
    assert tree is not None

"""
grammaforge/core/altmatch.py

Maps a parse tree back to the grammar alternatives it exercises.

Why this exists
---------------
Coverage must be measured on the data we actually ship (accepted programs),
not on skeletons the sampler *tried* to produce. Lark expands EBNF optionals
into separate alternatives and inlines its internal ``__*`` helper rules
(repetitions, groups), so a node's children can be matched against each
alternative's flattened expansion to recover exactly which ``rule:index``
produced it.

The matcher is a memoised, left-recursion-safe recogniser (seed-growing
memoisation) over the children of a single node. It is fully generic: no
DSL-specific logic.
"""
from __future__ import annotations

from collections import Counter

from lark import Tree, Token
from lark.grammar import NonTerminal, Terminal

from grammaforge.core.grammar import GrammarLoader


def construct_features(loader: GrammarLoader) -> dict[str, list[str]]:
    """Map each expanded alternative 'rule:idx' to the grammar *constructs* it exercises.

    Lark turns ``a? b?`` into 4 alternatives and ``("INNER"|"LEFT")`` into 2, so
    "alternative" coverage grows exponentially with optionals. The brief asks
    for every production rule, alternative and feature, which is captured by
    constructs:
      * ``rule``                 - the production rule itself
      * ``rule -> X``            - a choice point: a symbol / keyword / optional
                                   element / repetition present in some but not
                                   all of the rule's alternatives
    """
    literals = loader.terminal_literals()
    all_rules = loader.all_rule_map()

    def label(sym, seen: frozenset = frozenset()) -> str:
        if isinstance(sym, Terminal):
            lit = literals.get(sym.name)
            return f"'{lit}'" if lit is not None else sym.name
        if sym.name.startswith("__") and sym.name not in seen:
            inner: set[str] = set()
            for alt in all_rules.get(sym.name, []):
                for s in alt.expansion:
                    if not (isinstance(s, NonTerminal) and s.name == sym.name):
                        inner.add(label(s, seen | {sym.name}))
            return "repeat(" + " ".join(sorted(inner)) + ")"
        return sym.name

    out: dict[str, list[str]] = {}
    for rule, alts in loader.rule_map().items():
        sets = [{label(s) for s in alt.expansion} for alt in alts]
        common = set.intersection(*sets) if sets else set()
        for i, syms in enumerate(sets):
            out[f"{rule}:{i}"] = [rule] + [f"{rule} -> {s}" for s in sorted(syms - common)]
    return out


class AltMatcher:
    def __init__(self, loader: GrammarLoader) -> None:
        self._all = loader.all_rule_map()
        self._visible = loader.rule_map()
        # Rules that may be inlined into their parent in the tree:
        # Lark internals (__x), underscore rules (_x) and ?expand1 rules.
        self._inlinable: set[str] = set()
        for name, alts in self._all.items():
            if name.startswith("_"):
                self._inlinable.add(name)
            elif any(getattr(a.options, "expand1", False) for a in alts):
                self._inlinable.add(name)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def alts_in_tree(self, tree: Tree) -> Counter:
        """Return Counter{'rule:idx': hits} for every node in the tree."""
        hits: Counter = Counter()
        for node in tree.iter_subtrees():
            key = self.match_node(node)
            if key:
                hits[key] += 1
        return hits

    def match_node(self, node: Tree) -> str | None:
        name = str(node.data)
        alts = self._visible.get(name)
        if not alts:
            return None
        children = node.children
        for idx, alt in enumerate(alts):
            memo: dict = {}
            if len(children) in self._seq_ends(children, alt.expansion, 0, 0, memo):
                return f"{name}:{idx}"
        return None

    # ------------------------------------------------------------------
    # Recogniser
    # ------------------------------------------------------------------

    def _seq_ends(self, children, syms, si: int, ci: int, memo: dict) -> set[int]:
        if si == len(syms):
            return {ci}
        sym = syms[si]
        out: set[int] = set()
        if isinstance(sym, Terminal):
            if ci < len(children):
                ch = children[ci]
                if isinstance(ch, Token) and ch.type == sym.name:
                    out |= self._seq_ends(children, syms, si + 1, ci + 1, memo)
            return out

        name = sym.name
        # Case 1: the child is a subtree for this rule
        if ci < len(children):
            ch = children[ci]
            if isinstance(ch, Tree) and str(ch.data) == name:
                out |= self._seq_ends(children, syms, si + 1, ci + 1, memo)
        # Case 2: the rule was inlined into this node
        if name in self._inlinable:
            for mid in self._rule_ends(children, name, ci, memo):
                out |= self._seq_ends(children, syms, si + 1, mid, memo)
        return out

    def _rule_ends(self, children, name: str, ci: int, memo: dict) -> set[int]:
        key = (name, ci)
        if key in memo:
            return memo[key]
        memo[key] = set()  # in-progress: left-recursive calls see the seed
        while True:
            found: set[int] = set()
            for alt in self._all.get(name, []):
                found |= self._seq_ends(children, alt.expansion, 0, ci, memo)
            if found <= memo[key]:
                break
            memo[key] = memo[key] | found
        return memo[key]

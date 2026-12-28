"""
grammaforge/core/grammar.py

Loads a Lark grammar file, builds a rule graph, enumerates all rules
and alternatives (excluding Lark-internal __ rules) as coverage targets,
and exposes the reference parser.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import lark
from lark import Lark
from lark.grammar import NonTerminal, Terminal, Rule


class AltKey(NamedTuple):
    rule: str
    index: int

    def __str__(self) -> str:
        return f"{self.rule}:{self.index}"


class GrammarLoader:
    """
    Wraps a .lark file and provides:
      - reference parser (Earley, ambiguity=resolve)
      - list of user-visible rules (no __ internals)
      - list of AltKeys (rule:alt_index) as coverage targets
      - rule dependency graph
      - reachability set from start symbol
      - terminal literal map (name -> literal string or None for regex)
    """

    def __init__(self, lark_path: Path) -> None:
        self._path = lark_path
        self._text = lark_path.read_text(encoding="utf-8")
        # Use LALR where possible; fall back to Earley for ambiguous grammars.
        # keep_all_tokens=False so whitespace terminals collapse naturally.
        self._lark = Lark(
            self._text,
            parser="earley",
            ambiguity="resolve",
            propagate_positions=False,
            keep_all_tokens=True,   # needed for roundtrip reconstruction
        )

        # Build _all_rule_map (including __ internals for derivation/min_heights)
        # and _rule_map (user-visible rules only, no __ prefixes)
        self._all_rule_map: dict[str, list[Rule]] = {}
        self._rule_map: dict[str, list[Rule]] = {}
        for rule in self._lark.rules:
            name = rule.origin.name
            self._all_rule_map.setdefault(name, []).append(rule)
            if not name.startswith("__"):
                self._rule_map.setdefault(name, []).append(rule)

        # Terminal literal map: terminal_name -> str literal (or None = regex)
        self._terminal_literals: dict[str, str | None] = {}
        for tdef in self._lark.terminals:
            # PatternStr means it's a fixed string literal
            pat = tdef.pattern
            if hasattr(pat, "value") and type(pat).__name__ == "PatternStr":
                self._terminal_literals[tdef.name] = pat.value
            else:
                self._terminal_literals[tdef.name] = None  # regex

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parser(self) -> Lark:
        return self._lark

    def rules(self) -> list[str]:
        """All user-visible rule names (no __ prefixes)."""
        return list(self._rule_map.keys())

    def alternatives(self) -> list[str]:
        """
        All coverage targets as 'rule_name:alt_index' strings.
        Lark-internal rules (starting with __) are excluded.
        """
        result: list[str] = []
        for rule_name, alts in self._rule_map.items():
            for i in range(len(alts)):
                result.append(f"{rule_name}:{i}")
        return result

    def rule_map(self) -> dict[str, list[Rule]]:
        return self._rule_map

    def all_rule_map(self) -> dict[str, list[Rule]]:
        """All rules including Lark-internal __ rules (for derivation)."""
        return self._all_rule_map

    def rule_graph(self) -> dict[str, list[str]]:
        """rule_name -> list of directly referenced user-visible non-terminal names (resolving through __ internals)."""
        def _collect_refs(rule_name: str, seen: set[str]) -> set[str]:
            refs: set[str] = set()
            for alt in self._all_rule_map.get(rule_name, []):
                for sym in alt.expansion:
                    if isinstance(sym, NonTerminal):
                        if sym.name.startswith("__"):
                            if sym.name not in seen:
                                seen.add(sym.name)
                                refs.update(_collect_refs(sym.name, seen))
                        else:
                            refs.add(sym.name)
            return refs

        graph: dict[str, list[str]] = {}
        for rule_name in self._rule_map:
            graph[rule_name] = list(_collect_refs(rule_name, {rule_name}))
        return graph

    def reachable(self, start: str = "start") -> set[str]:
        """BFS from start symbol; returns reachable rule names."""
        visited: set[str] = set()
        queue = [start]
        graph = self.rule_graph()
        while queue:
            node = queue.pop()
            if node in visited:
                continue
            visited.add(node)
            queue.extend(graph.get(node, []))
        return visited

    def terminal_literals(self) -> dict[str, str | None]:
        """
        Maps terminal name -> fixed string literal, or None if regex-based.
        Used by sampler to emit real text vs placeholders.
        """
        return self._terminal_literals

    def terminal_patterns(self) -> dict[str, str]:
        """Maps every terminal name to a regex that matches its text."""
        return {t.name: t.pattern.to_regexp() for t in self._lark.terminals}

    def min_heights(self) -> dict[str, int]:
        """
        Precompute minimum derivation height for each rule.
        Height(terminal) = 0.
        Height(rule) = 1 + min over alternatives of (max over symbols of height(sym)).
        Used by sampler to pick the cheapest alternative at depth limit.
        """
        heights: dict[str, int] = {}
        changed = True
        # Initialize unknowns to infinity (include __ internals so start/quantifiers resolve)
        for name in self._all_rule_map:
            heights[name] = 10_000

        while changed:
            changed = False
            for rule_name, alts in self._all_rule_map.items():
                best = 10_000
                for alt in alts:
                    alt_cost = 0
                    for sym in alt.expansion:
                        if isinstance(sym, Terminal):
                            cost = 0
                        elif isinstance(sym, NonTerminal):
                            cost = heights.get(sym.name, 10_000)
                        else:
                            cost = 0
                        alt_cost = max(alt_cost, cost)
                    best = min(best, 1 + alt_cost)
                if best < heights[rule_name]:
                    heights[rule_name] = best
                    changed = True

        return heights

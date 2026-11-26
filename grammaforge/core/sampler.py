"""
grammaforge/core/sampler.py

Coverage-guided, depth-bounded random derivation sampler.

Key design decisions (per approved plan):
1. Emit literal text for string-pattern terminals; placeholders only for regex terminals.
2. Precompute min-derivation height per rule; at max_depth pick the cheapest alternative.
3. Never return empty string for a required symbol.
4. Symbol-table awareness: spec.yaml declare/use nodes reuse declared names so that
   declared_before_use validators pass without LLM enrichment step.
5. Tokens are joined with spaces. Grammars must include %ignore WS.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Any

from lark.grammar import NonTerminal, Terminal, Rule

from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.coverage import CoverageTracker


# ---------------------------------------------------------------------------
# Name banks for realistic placeholder identifiers
# ---------------------------------------------------------------------------

_IDENT_BANK = [
    "user_data", "process_logs", "send_alert", "fetch_records",
    "validate_input", "transform_payload", "retry_policy", "audit_trail",
    "cache_result", "notify_team", "schedule_job", "parse_response",
    "enrich_data", "filter_rows", "aggregate_counts", "compute_hash",
    "load_config", "write_output", "emit_event", "sync_state",
    "batch_process", "stream_input", "compress_data", "encrypt_payload",
    "decode_token", "resolve_path", "merge_records", "split_partition",
    "rank_results", "deduplicate",
]

_STR_BANK = [
    '"production"', '"staging"', '"error"', '"warning"', '"success"',
    '"pending"', '"completed"', '"retry"', '"timeout"', '"invalid"',
    '"/api/v1/data"', '"webhook_trigger"', '"daily_job"', '"monthly_report"',
    '"user_service"', '"order_pipeline"', '"payment_gateway"',
]

_INT_BANK = ["1", "2", "3", "5", "10", "30", "60", "100", "500", "1000"]

_CRON_BANK = [
    '"0 * * * *"', '"0 0 * * *"', '"*/5 * * * *"', '"0 0 1 * *"',
]


@dataclass
class SymbolTable:
    """
    Tracks declared identifiers per category so the sampler can reuse them
    for 'use' nodes. This makes declared_before_use validation pass without
    needing the LLM enrichment step.
    """
    declared: dict[str, list[str]] = field(default_factory=dict)
    _counters: dict[str, int] = field(default_factory=dict)

    def declare(self, category: str) -> str:
        """Declare a fresh name and register it."""
        idx = self._counters.get(category, 0)
        self._counters[category] = idx + 1
        name = f"{_pick_ident(idx)}"
        self.declared.setdefault(category, []).append(name)
        return name

    def use(self, category: str) -> str:
        """Return a previously declared name, or declare one if none exist."""
        names = self.declared.get(category, [])
        if names:
            return random.choice(names)
        return self.declare(category)

    def reset(self) -> None:
        self.declared.clear()
        self._counters.clear()


def _pick_ident(idx: int) -> str:
    return _IDENT_BANK[idx % len(_IDENT_BANK)]


class CoverageSampler:
    """
    Generates syntactically valid skeleton programs by random derivation,
    weighted to prefer uncovered alternatives.

    Parameters
    ----------
    loader : GrammarLoader
        Loaded grammar with terminal literal map and rule map.
    max_depth : int
        Maximum derivation depth. At this depth, the cheapest (min-height)
        alternative is chosen to guarantee termination.
    coverage_tracker : CoverageTracker | None
        If provided, records hits and boosts weights for uncovered alts.
    spec_declare_rules : dict[str, str]
        Maps rule_name -> category for 'declare' nodes from spec.yaml.
    spec_use_rules : dict[str, str]
        Maps rule_name -> category for 'use' nodes from spec.yaml.
    """

    def __init__(
        self,
        loader: GrammarLoader,
        max_depth: int = 12,
        coverage_tracker: CoverageTracker | None = None,
        spec_declare_rules: dict[str, str] | None = None,
        spec_use_rules: dict[str, str] | None = None,
        spec_value_ranges: dict[str, tuple[float, float]] | None = None,
    ) -> None:
        self._loader = loader
        self._max_depth = max_depth
        self._tracker = coverage_tracker
        self._rule_map = loader.all_rule_map()
        self._literals = loader.terminal_literals()
        self._min_heights = loader.min_heights()
        self._declare_rules = spec_declare_rules or {}
        self._use_rules = spec_use_rules or {}
        self._value_ranges = spec_value_ranges or {}
        self._sym_table = SymbolTable()
        self._counter = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def sample(self) -> str:
        """Derive a single program string from the start symbol."""
        self._sym_table.reset()
        self._counter = 0
        tokens = self._derive(NonTerminal("start"), depth=0)
        return " ".join(t for t in tokens if t)

    def sample_batch(self, n: int) -> list[str]:
        return [self.sample() for _ in range(n)]

    # ------------------------------------------------------------------
    # Internal derivation
    # ------------------------------------------------------------------

    def _weights(self, rule_name: str, depth: int) -> list[float]:
        alts = self._rule_map.get(rule_name, [])
        if depth >= self._max_depth:
            # At depth limit: weight by minimum height; lowest height gets highest weight
            heights = []
            for alt in alts:
                h = self._alt_height(alt)
                heights.append(h)
            if not heights:
                return [1.0]
            min_h = min(heights)
            # Give weight 10 to min-height alts, 0.01 to others
            return [10.0 if h == min_h else 0.01 for h in heights]
        # Normal depth: boost uncovered alternatives
        weights = []
        for i in range(len(alts)):
            key = f"{rule_name}:{i}"
            if self._tracker and self._tracker.hit_count(key) == 0:
                weights.append(3.0)
            else:
                weights.append(1.0)
        return weights

    def _alt_height(self, alt: Rule) -> int:
        """Cost of one alternative = max height of its non-terminal symbols."""
        cost = 0
        for sym in alt.expansion:
            if isinstance(sym, NonTerminal):
                cost = max(cost, self._min_heights.get(sym.name, 10_000))
        return cost

    def _derive(self, symbol: NonTerminal | Terminal, depth: int) -> list[str]:
        """
        Returns a list of token strings. Caller joins with spaces.
        Never returns an empty list for a required symbol.
        """
        if isinstance(symbol, Terminal):
            return [self._terminal_text(symbol.name)]

        if isinstance(symbol, NonTerminal):
            alts = self._rule_map.get(symbol.name, [])
            if not alts:
                # Unknown rule — emit placeholder
                return [f"__MISSING_{symbol.name}__"]

            weights = self._weights(symbol.name, depth)
            chosen_idx = random.choices(range(len(alts)), weights=weights, k=1)[0]
            chosen = alts[chosen_idx]

            # Record coverage hit only for user-visible rules (not __ internals)
            if self._tracker and not symbol.name.startswith("__"):
                self._tracker.record_hit(f"{symbol.name}:{chosen_idx}")

            # Symbol-table awareness
            tokens = self._derive_expansion(symbol.name, chosen, depth)
            if symbol.name.startswith("__"):
                return tokens  # __ star/opt rules may legitimately derive empty
            return tokens if tokens else [f"__EMPTY_{symbol.name}__"]

        return []

    def _derive_expansion(
        self, rule_name: str, rule: Rule, depth: int
    ) -> list[str]:
        """
        Derive all symbols in a rule expansion, handling declare/use semantics.
        """
        tokens: list[str] = []

        for sym in rule.expansion:
            if isinstance(sym, Terminal):
                # Check if this terminal is a name/identifier for a declare/use rule
                val = self._terminal_text_for_rule(rule_name, sym.name)
                tokens.append(val)
            elif isinstance(sym, NonTerminal):
                sub = self._derive(sym, depth + 1)
                tokens.extend(sub)

        return tokens

    def _terminal_text_for_rule(self, rule_name: str, terminal_name: str) -> str:
        """
        If the containing rule is a declare or use node and the terminal
        is an identifier-like terminal, inject symbol table awareness.
        """
        is_ident_terminal = terminal_name in ("CNAME", "NAME", "IDENT", "IDENTIFIER")

        if is_ident_terminal and rule_name in self._declare_rules:
            category = self._declare_rules[rule_name]
            return self._sym_table.declare(category)

        if is_ident_terminal and rule_name in self._use_rules:
            category = self._use_rules[rule_name]
            return self._sym_table.use(category)

        if terminal_name.upper() in ("INT", "INTEGER") and rule_name in self._value_ranges:
            lo, hi = self._value_ranges[rule_name]
            return str(random.randint(int(lo), int(hi)))

        if terminal_name.upper() in ("FLOAT", "NUMBER", "DECIMAL") and rule_name in self._value_ranges:
            lo, hi = self._value_ranges[rule_name]
            return str(round(random.uniform(lo, hi), 2))

        return self._terminal_text(terminal_name)

    def _terminal_text(self, name: str) -> str:
        """
        Return literal text for a terminal.
        - String-pattern terminals (from literal map): emit the literal.
        - Regex terminals: emit a realistic placeholder.
        """
        # Literal terminals (keywords, punctuation)
        lit = self._literals.get(name)
        if lit is not None:
            return lit

        # Regex terminals — realistic placeholders
        name_upper = name.upper()
        if name_upper in ("CNAME", "NAME", "IDENT", "IDENTIFIER"):
            self._counter += 1
            return _pick_ident(self._counter)
        if name_upper == "ESCAPED_STRING":
            return random.choice(_STR_BANK)
        if name_upper in ("INT", "INTEGER"):
            return random.choice(_INT_BANK)
        if name_upper in ("FLOAT", "NUMBER", "DECIMAL"):
            return str(round(random.uniform(0.1, 99.9), 2))
        if name_upper == "SIGNED_INT":
            return str(random.randint(-100, 100))
        if name_upper == "SIGNED_FLOAT":
            return str(round(random.uniform(-99.9, 99.9), 2))
        if "CRON" in name_upper:
            return random.choice(_CRON_BANK)
        if "URL" in name_upper or "URI" in name_upper:
            return '"https://example.com/api"'
        if "COMMENT" in name_upper:
            return ""  # comments are ignorable
        # Fallback: emit a valid CNAME-like placeholder
        self._counter += 1
        return f"placeholder_{self._counter}"

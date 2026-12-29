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
6. references_defined / forbid_pattern hints from spec.yaml: references are pointed at
   names the program really defines, and a node matching a forbidden pattern is re-derived.
7. operand_types hints from spec.yaml: the type of each declared name is remembered, and a
   node whose operands disagree is re-derived the same way.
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


class _NameToken(str):
    """An identifier token that defines, or refers to, a name owned by `node`."""
    node: str
    is_ref: bool

    @classmethod
    def make(cls, text: str, node: str, is_ref: bool) -> "_NameToken":
        tok = cls(text)
        tok.node, tok.is_ref = node, is_ref
        return tok


class _OperandTypes:
    """Sampling-time view of one operand_types rule: which type each declared name has."""

    def __init__(self, rule: dict, patterns: dict[str, str]) -> None:
        self.nodes = set(rule["nodes"])
        self.declare_node: str = rule["declare_node"]
        self.type_node: str = rule["type_node"]
        self._allow: list[str] | None = rule.get("allow")
        self._types = {t: re.compile(rx) for t, rx in rule["types"].items()}
        self._literals = [(re.compile(patterns[term]), t)
                          for term, t in rule.get("literals", {}).items() if term in patterns]
        self.reset()

    def reset(self) -> None:
        self._names: dict[str, str] = {}
        self._last: str | None = None

    def saw_type(self, text: str) -> None:
        self._last = next((t for t, rx in self._types.items() if rx.search(text)), None)

    def declared(self, name: str) -> None:
        if self._last:
            self._names[name] = self._last

    def agrees(self, tokens: list[str]) -> bool:
        kinds = {self._names.get(t) or next((k for rx, k in self._literals if rx.fullmatch(t)), None)
                 for t in tokens} - {None}
        return kinds <= set(self._allow) if self._allow is not None else len(kinds) <= 1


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
        lexicon: Any = None,
        spec_unique_rules: set[str] | None = None,
        spec_required_children: dict[str, list[str]] | None = None,
        record_hits: bool = True,
        min_hits: int = 1,
        alt_prior: dict[str, float] | None = None,
        attempt_tracker: CoverageTracker | None = None,
        boost_fn: Any = None,
        ctx_prior: dict[tuple[str, str], float] | None = None,
        rep_mean: dict[tuple[str, str], float] | None = None,
        spec_reference_rules: dict[str, str] | None = None,
        spec_forbidden_patterns: dict[str, list[str]] | None = None,
        spec_operand_types: list[dict] | None = None,
    ) -> None:
        # spec_reference_rules: use_node -> define_node (references_defined)
        # spec_forbidden_patterns: node -> regexes its text must not match (forbid_pattern)
        self._references = spec_reference_rules or {}
        self._in_retry = False
        self._define_nodes = set(self._references.values())
        self._forbidden = {node: [re.compile(rx) for rx in rxs]
                           for node, rxs in (spec_forbidden_patterns or {}).items()}
        self._typed = [_OperandTypes(r, loader.terminal_patterns()) for r in spec_operand_types or []]
        self._checked_nodes = set(self._forbidden).union(*(t.nodes for t in self._typed))
        # ctx_prior: parent-annotated PCFG ((parent_rule, 'rule:idx') -> prob)
        # rep_mean: mean repetition length per (parent_rule, item_rule), learned from seeds
        self._ctx_prior = ctx_prior or {}
        self._rep_mean = rep_mean or {}
        self._pending_decl: list[tuple[str, str]] = []
        # boost_fn('rule:idx') -> coverage deficit in [0, 1] (construct-level)
        self._boost_fn = boost_fn
        # alt_prior: PCFG weights learned from seeds ('rule:idx' -> prob within rule)
        self._prior = alt_prior or {}
        self._attempts = attempt_tracker
        self.suppressed: set[str] = set()   # alts proven infeasible: no coverage boost
        self._loader = loader
        self._max_depth = max_depth
        self._tracker = coverage_tracker
        self._rule_map = loader.all_rule_map()
        self._literals = loader.terminal_literals()
        self._min_heights = loader.min_heights()
        self._declare_rules = spec_declare_rules or {}
        self._use_rules = spec_use_rules or {}
        self._value_ranges = spec_value_ranges or {}
        self._lexicon = lexicon
        self._unique_rules = spec_unique_rules or set()
        self._required = spec_required_children or {}
        self._record_hits = record_hits
        self._min_hits = max(1, min_hits)
        self._sym_table = SymbolTable()
        self._counter = 0
        self._used_names: set[str] = set()
        self._rule_counts: dict[str, int] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def sample(self) -> str:
        """Derive a single program string from the start symbol."""
        self._sym_table.reset()
        self._counter = 0
        self._used_names = set()
        self._rule_counts = {}
        self._pending_decl = []
        for typed in self._typed:
            typed.reset()
        tokens = self._resolve_references(self._derive(NonTerminal("start"), depth=0))
        return " ".join(t for t in tokens if t)

    def sample_batch(self, n: int) -> list[str]:
        return [self.sample() for _ in range(n)]

    # ------------------------------------------------------------------
    # Internal derivation
    # ------------------------------------------------------------------

    def _weights(self, rule_name: str, depth: int, boost: bool = True,
                 ctx: str | None = None) -> list[float]:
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
        # Normal depth: boost alternatives in proportion to their coverage deficit
        # (hits below min_hits), so every construct appears "enough times".
        weights = []
        n = len(alts)
        for i in range(n):
            key = f"{rule_name}:{i}"
            p = self._ctx_prior.get((ctx, key)) if ctx is not None else None
            if p is None:
                p = self._prior.get(key, 1.0 / n)
            w = p * n   # seed-learned PCFG prior (1.0 = uniform)
            if boost and key not in self.suppressed:
                if self._boost_fn is not None:
                    w *= 1.0 + 4.0 * self._boost_fn(key)
                elif self._tracker:
                    deficit = max(0, self._min_hits - self._tracker.hit_count(key))
                    w *= 1.0 + 4.0 * deficit / self._min_hits
            weights.append(w)
        return weights

    def _repetition_weights(self, name: str, alts: list, ctx: str, weights: list[float]) -> list[float]:
        """For Lark repetition helpers (x* / x+), pick 'continue' vs 'stop' so the
        expected list length matches what the seeds do in this parent context."""
        rec = [i for i, a in enumerate(alts)
               if any(isinstance(s, NonTerminal) and s.name == name for s in a.expansion)]
        if not rec or len(rec) == len(alts):
            return weights
        item = None
        for a in alts:
            for s in a.expansion:
                if isinstance(s, NonTerminal) and not s.name.startswith("__"):
                    item = s.name
                    break
            if item:
                break
        mean = self._rep_mean.get((ctx, item)) if item else None
        if mean is None:
            return weights
        p_cont = min(0.85, max(0.05, 1.0 - 1.0 / max(1.0, mean)))
        return [p_cont / len(rec) if i in rec else (1 - p_cont) / (len(alts) - len(rec))
                for i in range(len(alts))]

    def _alt_height(self, alt: Rule) -> int:
        """Cost of one alternative = max height of its non-terminal symbols."""
        cost = 0
        for sym in alt.expansion:
            if isinstance(sym, NonTerminal):
                cost = max(cost, self._min_heights.get(sym.name, 10_000))
        return cost

    def _resolve_references(self, tokens: list[str]) -> list[str]:
        """Point every reference at a name the finished program defines. Done last, because
        a reference may come before its definition. Names are not repeated until all are used."""
        if not self._references:
            return tokens
        defined: dict[str, list[str]] = {}
        for t in tokens:
            if isinstance(t, _NameToken) and not t.is_ref:
                defined.setdefault(t.node, []).append(str(t))
        pools: dict[str, list[str]] = {}
        out: list[str] = []
        for t in tokens:
            if isinstance(t, _NameToken) and t.is_ref and defined.get(t.node):
                if not pools.get(t.node):
                    pools[t.node] = random.sample(defined[t.node], len(defined[t.node]))
                t = pools[t.node].pop()
            out.append(t)
        return out

    def _allowed(self, node: str, tokens: list[str]) -> bool:
        text = " ".join(t for t in tokens if t)
        return (not any(rx.search(text) for rx in self._forbidden.get(node, []))
                and all(t.agrees(tokens) for t in self._typed if node in t.nodes))

    def _derive_allowed(self, symbol: NonTerminal, depth: int, ctx: str | None,
                        counter: dict | None) -> list[str]:
        """Derive a node that has forbid_pattern or operand_types rules, retrying a few times
        while it breaks one. A discarded try leaves no trace in the symbol table or the counters.

        Near the depth limit only the cheapest alternatives are picked, so every try would
        fail the same way: retries get just enough depth back to choose freely. That is
        not done again inside such a retry, so derivation still terminates."""
        attempts = 1 if self._in_retry else 8
        retry_depth = min(depth, max(0, self._max_depth - 1 - self._min_heights.get(symbol.name, 0)))
        for attempt in range(attempts):
            declared = {k: list(v) for k, v in self._sym_table.declared.items()}
            used, counts = set(self._used_names), dict(self._rule_counts)
            pending = list(self._pending_decl)
            trackers = [t for t in (self._attempts, self._tracker if self._record_hits else None) if t]
            hits = [t.snapshot() for t in trackers]
            self._in_retry = self._in_retry or attempt > 0
            try:
                tokens = self._derive(symbol, retry_depth if attempt else depth, ctx, counter, check=False)
            finally:
                self._in_retry = attempts == 1
            if attempt == attempts - 1 or self._allowed(symbol.name, tokens):
                break
            self._sym_table.declared = declared
            self._used_names, self._rule_counts = used, counts
            self._pending_decl = pending
            for t, h in zip(trackers, hits):
                t.restore(h)
        return tokens

    def _derive(self, symbol: NonTerminal | Terminal, depth: int,
                ctx: str | None = None, counter: dict | None = None,
                check: bool = True) -> list[str]:
        """
        Returns a list of token strings. Caller joins with spaces.
        Never returns an empty list for a required symbol.
        """
        if isinstance(symbol, Terminal):
            return [self._terminal_text(symbol.name)]

        if isinstance(symbol, NonTerminal):
            if check and symbol.name in self._checked_nodes:
                return self._derive_allowed(symbol, depth, ctx, counter)
            alts = self._rule_map.get(symbol.name, [])
            if not alts:
                # Unknown rule — emit placeholder
                return [f"__MISSING_{symbol.name}__"]

            weights = self._weights(symbol.name, depth, ctx=ctx)
            if symbol.name.startswith("__") and ctx is not None and depth < self._max_depth:
                weights = self._repetition_weights(symbol.name, alts, ctx, weights)
            self._rule_counts[symbol.name] = self._rule_counts.get(symbol.name, 0) + 1

            # Required-child hint (spec.yaml required_child): re-derive a parent
            # a few times until it actually contains the required child.
            required = self._required.get(symbol.name, [])
            attempts = 8 if required and depth < self._max_depth else 1
            for attempt in range(attempts):
                if attempt:  # retries fall back to the seed prior (no coverage boost)
                    weights = self._weights(symbol.name, depth, boost=False, ctx=ctx)
                if attempt:  # roll back names declared by the discarded attempt
                    self._sym_table.declared = {k: list(v) for k, v in saved_decl.items()}
                    self._used_names = set(saved_used)
                saved_decl = {k: list(v) for k, v in self._sym_table.declared.items()}
                saved_used = set(self._used_names)
                before = {c: self._rule_counts.get(c, 0) for c in required}
                chosen_idx = random.choices(range(len(alts)), weights=weights, k=1)[0]
                chosen = alts[chosen_idx]
                if symbol.name.startswith("__") and ctx is not None:
                    # Lark-internal helper (repetition/group): tokens belong to the visible parent
                    tokens = self._derive_expansion(ctx, chosen, depth, counter)
                else:
                    mark = len(self._pending_decl)
                    tokens = self._derive_expansion(symbol.name, chosen, depth, {})
                    # commit names declared by this node only after its body is derived,
                    # so `var x = x` style self-references cannot occur
                    for typed in self._typed:
                        if symbol.name == typed.type_node:
                            typed.saw_type(" ".join(tokens))
                        if symbol.name == typed.declare_node:
                            for _, nm in self._pending_decl[mark:]:
                                typed.declared(nm)
                    for cat, nm in self._pending_decl[mark:]:
                        self._sym_table.declared.setdefault(cat, []).append(nm)
                    del self._pending_decl[mark:]
                if all(self._rule_counts.get(c, 0) > before[c] for c in required):
                    break

            # Record coverage hit only for user-visible rules (not __ internals)
            if not symbol.name.startswith("__"):
                if self._tracker and self._record_hits:
                    self._tracker.record_hit(f"{symbol.name}:{chosen_idx}")
                if self._attempts is not None:
                    self._attempts.record_hit(f"{symbol.name}:{chosen_idx}")
            if symbol.name.startswith("__"):
                return tokens  # __ star/opt rules may legitimately derive empty
            return tokens if tokens else [f"__EMPTY_{symbol.name}__"]

        return []

    def _derive_expansion(
        self, rule_name: str, rule: Rule, depth: int, counter: dict | None = None
    ) -> list[str]:
        """
        Derive all symbols in a rule expansion, handling declare/use semantics.
        """
        tokens: list[str] = []

        for sym in rule.expansion:
            if isinstance(sym, Terminal):
                # Check if this terminal is a name/identifier for a declare/use rule
                pos = None
                if counter is not None:
                    pos = counter.get(sym.name, 0)
                    counter[sym.name] = pos + 1
                val = self._terminal_text_for_rule(rule_name, sym.name, pos)
                # The validator checks every identifier of a reference, but a definition
                # defines only its first one
                if sym.name in ("CNAME", "NAME", "IDENT", "IDENTIFIER"):
                    if rule_name in self._references:
                        val = _NameToken.make(val, self._references[rule_name], is_ref=True)
                    elif not pos and rule_name in self._define_nodes:
                        val = _NameToken.make(val, rule_name, is_ref=False)
                tokens.append(val)
            elif isinstance(sym, NonTerminal):
                sub = self._derive(sym, depth + 1, rule_name, counter)
                tokens.extend(sub)

        return tokens

    def _terminal_text_for_rule(self, rule_name: str, terminal_name: str, pos: int | None = None) -> str:
        """
        If the containing rule is a declare or use node and the terminal
        is an identifier-like terminal, inject symbol table awareness.
        """
        is_ident_terminal = terminal_name in ("CNAME", "NAME", "IDENT", "IDENTIFIER")

        if is_ident_terminal and rule_name in self._declare_rules:
            category = self._declare_rules[rule_name]
            return self._declare_name(category, rule_name, terminal_name)

        if is_ident_terminal and rule_name in self._use_rules:
            category = self._use_rules[rule_name]
            names = self._sym_table.declared.get(category, [])
            if names:
                return random.choice(names)
            return self._declare_name(category, rule_name, terminal_name)

        if terminal_name.upper() in ("INT", "INTEGER") and rule_name in self._value_ranges:
            lo, hi = self._value_ranges[rule_name]
            seeded = self._lexicon_pick(rule_name, terminal_name)
            if seeded and seeded.isdigit() and lo <= int(seeded) <= hi and random.random() < 0.5:
                return seeded
            return str(random.randint(int(lo), int(hi)))

        if terminal_name.upper() in ("FLOAT", "NUMBER", "DECIMAL") and rule_name in self._value_ranges:
            lo, hi = self._value_ranges[rule_name]
            return str(round(random.uniform(lo, hi), 2))

        if is_ident_terminal and rule_name in self._unique_rules:
            return self._fresh_name(rule_name, terminal_name)

        seeded = self._lexicon_pick(rule_name, terminal_name, pos=pos)
        if seeded is not None:
            return seeded
        return self._terminal_text(terminal_name)

    # ------------------------------------------------------------------
    # Seed-lexicon helpers
    # ------------------------------------------------------------------

    def _lexicon_pick(self, rule_name: str, terminal_name: str, fresh: bool = False,
                      pos: int | None = None) -> str | None:
        if self._lexicon is None:
            return None
        return self._lexicon.pick(rule_name, terminal_name, self._used_names if fresh else None, pos=pos)

    def _fresh_name(self, rule_name: str, terminal_name: str) -> str:
        name = self._lexicon_pick(rule_name, terminal_name, fresh=True)
        if name is None or name in self._used_names:
            self._counter += 1
            name = _pick_ident(self._counter + len(self._used_names))
            while name in self._used_names:
                self._counter += 1
                name = f"{_pick_ident(self._counter)}_{self._counter}"
        self._used_names.add(name)
        return name

    def _declare_name(self, category: str, rule_name: str, terminal_name: str) -> str:
        if self._lexicon is None:
            return self._sym_table.declare(category)
        name = self._fresh_name(rule_name, terminal_name)
        self._pending_decl.append((category, name))
        return name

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

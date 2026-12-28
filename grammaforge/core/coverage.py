"""
grammaforge/core/coverage.py

Tracks which grammar alternatives (rule:alt_index) have been hit
during sampling, computes coverage %, and produces heatmap data.
"""
from __future__ import annotations

import json
from pathlib import Path


class CoverageTracker:
    """
    Records hits per alternative key ("rule_name:alt_index").
    Serialisable to/from JSON for run resumption.
    """

    def __init__(self, all_alternatives: list[str]) -> None:
        # all_alternatives must exclude __ internal rules (filtered by GrammarLoader)
        self._all: list[str] = all_alternatives
        self._hits: dict[str, int] = {k: 0 for k in all_alternatives}

    # ------------------------------------------------------------------
    # Recording
    # ------------------------------------------------------------------

    def record_hit(self, alt_key: str) -> None:
        """Increment hit count; silently ignore unknown keys (Lark internals)."""
        if alt_key in self._hits:
            self._hits[alt_key] += 1

    def hit_count(self, alt_key: str) -> int:
        return self._hits.get(alt_key, 0)

    def snapshot(self) -> dict[str, int]:
        return dict(self._hits)

    def restore(self, hits: dict[str, int]) -> None:
        """Undo every hit recorded since `hits` was taken with snapshot()."""
        self._hits = dict(hits)

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def coverage_pct(self) -> float:
        """Percentage of alternatives hit at least once (0.0–100.0)."""
        if not self._all:
            return 100.0
        covered = sum(1 for k in self._all if self._hits.get(k, 0) > 0)
        return round(covered / len(self._all) * 100, 2)

    def covered_count(self) -> int:
        return sum(1 for k in self._all if self._hits.get(k, 0) > 0)

    def total_count(self) -> int:
        return len(self._all)

    def report(self) -> dict[str, int]:
        """Full alt_key -> hit_count mapping."""
        return dict(self._hits)

    def heatmap_data(self) -> tuple[list[str], list[int]]:
        """
        Returns (keys, counts) sorted by rule name then alt index,
        suitable for a Plotly bar/heatmap chart.
        """
        items = sorted(self._hits.items(), key=lambda x: (x[0].split(":")[0], int(x[0].split(":")[1])))
        keys = [k for k, _ in items]
        counts = [v for _, v in items]
        return keys, counts

    def unreachable(self, reachable_rules: set[str]) -> list[str]:
        """
        Return alt keys whose rule is NOT in the reachable set.
        These are reported but not counted against coverage %.
        """
        return [k for k in self._all if k.split(":")[0] not in reachable_rules]

    def uncovered(self) -> list[str]:
        """Alt keys that have never been hit."""
        return [k for k in self._all if self._hits.get(k, 0) == 0]

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_json(self) -> dict:
        return {"all": self._all, "hits": self._hits}

    @classmethod
    def from_json(cls, data: dict) -> "CoverageTracker":
        tracker = cls(data["all"])
        tracker._hits = data["hits"]
        return tracker

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_json(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "CoverageTracker":
        return cls.from_json(json.loads(path.read_text(encoding="utf-8")))

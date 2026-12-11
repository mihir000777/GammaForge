"""
grammaforge/core/dedup.py

Deduplication via structural hashing (amendment #6).

Two hashes are maintained per program:
  - exact_hash:      SHA-256 of the raw source string (exact duplicate)
  - structural_hash: SHA-256 of a canonical tree repr where token VALUES
                     are replaced by token TYPES (structural duplicate)

Both are reported separately in the run stats.
"""
from __future__ import annotations

import hashlib

import lark
from lark import Tree, Token


class ASTDedup:
    """
    Tracks exact, structural, and near-duplicates for a stream of parsed programs.
    """

    def __init__(self, near_dup_threshold: float = 0.90) -> None:
        self._exact_seen: set[str] = set()
        self._structural_seen: set[str] = set()
        self._shingle_sets: list[frozenset[tuple[str, ...]]] = []
        self._near_dup_threshold = near_dup_threshold
        self._exact_dup_count: int = 0
        self._structural_dup_count: int = 0
        self._near_dup_count: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check(self, source: str, tree: lark.Tree) -> tuple[bool, str]:
        """
        Returns (is_duplicate: bool, reason: str).
        Records hashes if NOT a duplicate.
        reason is "" if not a duplicate.
        """
        eh = self._exact_hash(source)
        sh = self._structural_hash(tree)

        if eh in self._exact_seen:
            self._exact_dup_count += 1
            return True, "exact_duplicate"

        if sh in self._structural_seen:
            self._structural_dup_count += 1
            return True, "structural_duplicate"

        shingles = self._token_shingles(source)
        if len(shingles) >= 4:
            for prev in self._shingle_sets:
                union = len(shingles | prev)
                if union > 0 and (len(shingles & prev) / union) >= self._near_dup_threshold:
                    self._near_dup_count += 1
                    return True, "near_duplicate"

        # Not a duplicate — register hashes & shingles
        self._exact_seen.add(eh)
        self._structural_seen.add(sh)
        if shingles:
            self._shingle_sets.append(shingles)
        return False, ""

    def register(self, source: str, tree: lark.Tree) -> tuple[str, str]:
        """Force-register a program (e.g. seed programs). Returns (exact_hash, structural_hash)."""
        eh = self._exact_hash(source)
        sh = self._structural_hash(tree)
        self._exact_seen.add(eh)
        self._structural_seen.add(sh)
        shingles = self._token_shingles(source)
        if shingles:
            self._shingle_sets.append(shingles)
        return eh, sh

    def seen_count(self) -> int:
        """Number of unique programs registered so far."""
        return len(self._exact_seen)

    def exact_dup_count(self) -> int:
        return self._exact_dup_count

    def structural_dup_count(self) -> int:
        return self._structural_dup_count

    def near_dup_count(self) -> int:
        return self._near_dup_count

    @staticmethod
    def _token_shingles(source: str, k: int = 3) -> frozenset[tuple[str, ...]]:
        tokens = source.split()
        if len(tokens) < k:
            return frozenset()
        return frozenset(tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1))

    # ------------------------------------------------------------------
    # Hashing
    # ------------------------------------------------------------------

    def _exact_hash(self, source: str) -> str:
        """SHA-256 of the normalised source string."""
        normalised = " ".join(source.split())
        return hashlib.sha256(normalised.encode("utf-8")).hexdigest()

    def _structural_hash(self, tree: lark.Tree) -> str:
        """
        SHA-256 of a canonical tree repr where token values are replaced
        by their types. This catches structurally identical programs that
        only differ in variable names or literal values.
        """
        canonical = self._canonicalize(tree)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _canonicalize(self, node: Tree | Token) -> str:
        if isinstance(node, Tree):
            children = "".join(self._canonicalize(c) for c in node.children)
            return f"({node.data} {children})"
        if isinstance(node, Token):
            # Replace value with type name only
            return f"[{node.type}]"
        return str(node)

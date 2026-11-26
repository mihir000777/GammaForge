"""
grammaforge/core/roundtrip.py

Round-trip check: tokenise the source string, join tokens with spaces,
reparse with the reference parser, compare tree structure.
No pretty-printer required (amendment #7).
"""
from __future__ import annotations

import lark
from lark import Lark, Tree, Token
from lark.exceptions import LarkError


class RoundTrip:
    """
    Validates that a source string survives a round-trip through the parser.

    Strategy (amendment #7):
      1. Parse source → tree1
      2. Extract all leaf tokens, join with spaces → reconstructed
      3. Parse reconstructed → tree2
      4. Compare tree1 and tree2 structurally (data labels + token types,
         not token values, since spacing may differ).
    """

    def __init__(self, parser: Lark) -> None:
        self._parser = parser

    def check(self, source: str) -> tuple[bool, str]:
        """
        Returns (passed: bool, error_message: str).
        error_message is empty string on success.
        """
        # Step 1: Parse original
        try:
            tree1 = self._parser.parse(source)
        except LarkError as e:
            return False, f"Initial parse failed: {e}"

        # Step 2: Reconstruct from tokens
        reconstructed = self._reconstruct(tree1)

        # Step 3: Reparse
        try:
            tree2 = self._parser.parse(reconstructed)
        except LarkError as e:
            return False, f"Roundtrip reparse failed: {e}"

        # Step 4: Structural compare
        if not self._trees_structurally_equal(tree1, tree2):
            return False, "Tree structure changed after round-trip"

        return True, ""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _reconstruct(self, tree: Tree) -> str:
        """
        Walk the tree in document order and collect ALL token values
        (including keyword/punctuation tokens that Lark keeps when
        keep_all_tokens=True), then join with spaces.
        """
        tokens: list[str] = []
        self._collect_tokens(tree, tokens)
        return " ".join(t for t in tokens if t.strip())

    def _collect_tokens(self, node: Tree | Token, out: list[str]) -> None:
        """DFS in-order collection of all leaf tokens."""
        if isinstance(node, Token):
            out.append(str(node))
        elif isinstance(node, Tree):
            for child in node.children:
                self._collect_tokens(child, out)

    def _trees_structurally_equal(self, t1: Tree | Token, t2: Tree | Token) -> bool:
        """
        Structural equality: compare rule data names and token TYPES (not values).
        This is robust to spacing normalisation.
        """
        if type(t1) != type(t2):
            return False

        if isinstance(t1, Tree):
            if t1.data != t2.data:
                return False
            # Filter out whitespace/ignore tokens from children
            c1 = [c for c in t1.children if not self._is_ws(c)]
            c2 = [c for c in t2.children if not self._is_ws(c)]
            if len(c1) != len(c2):
                return False
            return all(self._trees_structurally_equal(a, b) for a, b in zip(c1, c2))

        if isinstance(t1, Token):
            # Compare token types, not values
            return t1.type == t2.type

        return t1 == t2

    def _is_ws(self, node: Tree | Token) -> bool:
        return isinstance(node, Token) and node.type in ("WS", "NEWLINE", "NL", "__ANON")

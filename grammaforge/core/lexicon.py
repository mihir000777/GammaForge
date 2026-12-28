"""
grammaforge/core/lexicon.py

Learns *idiom* from the seed programs so generated code resembles them.

SeedLexicon
    Harvests every regex-terminal value (identifiers, strings, numbers) from
    the parsed seeds, indexed by (parent rule, terminal type) and by terminal
    type alone. It also learns the naming convention per terminal type
    (separator ``_`` / ``-`` and letter case) and can synthesise *new*
    identifiers by recombining seed sub-words in that convention, e.g.
    COBOL seeds ``HOURS-WORKED``, ``PAY-RATE`` -> ``PAY-WORKED``, ``HOURS-RATE``.

LayoutModel
    Learns line breaks and indentation from the raw seed text (which chunks
    end a line, which open / close an indented block) and re-lays-out the
    space-joined tokens of a generated program the same way. The result is
    always re-parsed by the caller; layout never changes the token stream.

Both are language-agnostic: nothing here knows about any specific DSL.
"""
from __future__ import annotations

import random
import re
from collections import Counter, defaultdict

from lark import Tree, Token

_IDENT_TYPES = {"NAME", "CNAME", "IDENT", "IDENTIFIER"}
_WORD_SPLIT = re.compile(r"[_\-]+")


def iter_tokens(tree: Tree):
    """Yield (token, parent_tree) in document order."""
    stack = [(tree, iter(tree.children))]
    while stack:
        node, it = stack[-1]
        nxt = next(it, None)
        if nxt is None:
            stack.pop()
            continue
        if isinstance(nxt, Tree):
            stack.append((nxt, iter(nxt.children)))
        elif isinstance(nxt, Token):
            yield nxt, node


class SeedLexicon:
    def __init__(self, trees: list[Tree], literals: dict[str, str | None]) -> None:
        self._by_ctx: dict[tuple[str, str], list[str]] = defaultdict(list)
        self._by_pos: dict[tuple[str, str, int], list[str]] = defaultdict(list)
        self._by_type: dict[str, list[str]] = defaultdict(list)
        self._parts: dict[str, list[str]] = defaultdict(list)
        self._style: dict[str, tuple[str, str]] = {}
        sep_votes: dict[str, Counter] = defaultdict(Counter)
        case_votes: dict[str, Counter] = defaultdict(Counter)

        for tree in trees:
            pos_count: dict[tuple[int, str], int] = defaultdict(int)
            for tok, parent in iter_tokens(tree):
                if literals.get(tok.type) is not None:
                    continue  # keyword / punctuation
                val = str(tok)
                ctx = (str(parent.data), tok.type)
                k = pos_count[(id(parent), tok.type)]
                pos_count[(id(parent), tok.type)] += 1
                pkey = (str(parent.data), tok.type, min(k, 1))  # 0 = first, 1 = later ones
                if val not in self._by_pos[pkey]:
                    self._by_pos[pkey].append(val)
                if val not in self._by_ctx[ctx]:
                    self._by_ctx[ctx].append(val)
                if val not in self._by_type[tok.type]:
                    self._by_type[tok.type].append(val)
                if tok.type in _IDENT_TYPES and "." not in val:
                    for part in _WORD_SPLIT.split(val):
                        if part and part.lower() not in (p.lower() for p in self._parts[tok.type]):
                            self._parts[tok.type].append(part)
                    sep_votes[tok.type]["-" if "-" in val else "_"] += 1
                    letters = [c for c in val if c.isalpha()]
                    if letters:
                        case_votes[tok.type]["upper" if all(c.isupper() for c in letters) else "lower"] += 1

        for ttype in sep_votes:
            sep = sep_votes[ttype].most_common(1)[0][0]
            case = case_votes[ttype].most_common(1)[0][0] if case_votes[ttype] else "lower"
            self._style[ttype] = (sep, case)

    # ------------------------------------------------------------------
    def has(self, ttype: str) -> bool:
        return bool(self._by_type.get(ttype))

    def values(self, ttype: str) -> list[str]:
        return list(self._by_type.get(ttype, []))

    def pick(self, rule: str, ttype: str, exclude: set[str] | None = None,
             pos: int | None = None) -> str | None:
        """Pick a seed-style value for a terminal in a rule context.

        70% exact context pool (position-aware: the 1st NAME of an UPDATE is a
        table, later ones are columns), 15% any value of the type, 15%
        synthesised identifier so data is seed-like *and* novel.
        """
        exclude = exclude or set()
        ctx_pool: list[str] = []
        if pos is not None:
            ctx_pool = [v for v in self._by_pos.get((rule, ttype, min(pos, 1)), []) if v not in exclude]
        if not ctx_pool:
            ctx_pool = [v for v in self._by_ctx.get((rule, ttype), []) if v not in exclude]
        type_pool = [v for v in self._by_type.get(ttype, []) if v not in exclude]
        r = random.random()
        if ttype in _IDENT_TYPES and (r > 0.85 or not (ctx_pool or type_pool)):
            synth = self.synthesize(ttype, exclude)
            if synth:
                return synth
        if ctx_pool and r < 0.70:
            return random.choice(ctx_pool)
        if type_pool:
            return random.choice(type_pool)
        if ctx_pool:
            return random.choice(ctx_pool)
        return None

    def synthesize(self, ttype: str, exclude: set[str] | None = None) -> str | None:
        parts = self._parts.get(ttype, [])
        if len(parts) < 2:
            return None
        sep, case = self._style.get(ttype, ("_", "lower"))
        exclude = exclude or set()
        for _ in range(12):
            a, b = random.sample(parts, 2)
            name = f"{a}{sep}{b}"
            name = name.upper() if case == "upper" else name.lower()
            if name not in exclude and name[0].isalpha():
                return name
        return None


class LayoutModel:
    """Line-break / indent model learned from raw seed text."""

    def __init__(self, seed_texts: list[str], seed_trees: list[Tree] | None = None,
                 literals: dict[str, str | None] | None = None) -> None:
        # Token gluing: which adjacent token pairs the seeds write with no space
        # between them (e.g. COBOL "9(" INT ")" -> "9(3)", NAME "." -> "CALC-PAY.").
        self._lit = literals or {}
        self._keywords = {v for v in self._lit.values() if v}
        self._glue: Counter = Counter()
        self._pairs: Counter = Counter()
        for tree in seed_trees or []:
            toks = [t for t, _ in iter_tokens(tree)]
            for a, b in zip(toks, toks[1:]):
                if a.end_pos is None or b.start_pos is None:
                    continue
                k = (self._gkey(a), self._gkey(b))
                self._pairs[k] += 1
                if a.end_pos == b.start_pos:
                    self._glue[k] += 1
        self._nl_after: Counter = Counter()
        self._opens: Counter = Counter()
        self._closes: Counter = Counter()
        self._seen: Counter = Counter()
        self._line_start: Counter = Counter()
        indent_deltas: list[int] = []
        self._multi_line = False

        for text in seed_texts:
            lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
            if len(lines) > 1:
                self._multi_line = True
            prev_indent = None
            for li, line in enumerate(lines):
                indent = len(line) - len(line.lstrip(" \t"))
                chunks = line.split()
                for ci, ch in enumerate(chunks):
                    k = self._key(ch)
                    self._seen[k] += 1
                    if ci == 0:
                        self._line_start[k] += 1
                        if prev_indent is not None and indent < prev_indent:
                            self._closes[k] += 1
                    if ci == len(chunks) - 1:
                        self._nl_after[k] += 1
                        if li + 1 < len(lines):
                            nxt = lines[li + 1]
                            nind = len(nxt) - len(nxt.lstrip(" \t"))
                            if nind > indent:
                                self._opens[k] += 1
                                indent_deltas.append(nind - indent)
                prev_indent = indent
        self._unit = min(indent_deltas) if indent_deltas else 2

    @staticmethod
    def _key(chunk: str) -> str:
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_\-]*", chunk) and not chunk.isupper():
            return chunk  # keyword-ish lowercase words keep identity
        if chunk.isupper() and len(chunk) > 1:
            return chunk
        if re.fullmatch(r"[^\w\s]+", chunk):
            return chunk  # pure punctuation
        return "<" + (chunk[-1] if not chunk[-1].isalnum() else "w") + ">"

    def _seen_key(self, chunk: str) -> str:
        """Like _key, but a word the seeds only write with a full stop glued on
        ("END-IF.") also teaches the layout of the bare word ("END-IF")."""
        k = self._key(chunk)
        return k + "." if k not in self._seen and k + "." in self._seen else k

    def _is_name(self, chunk: str) -> bool:
        """True for an identifier: where a seed happens to put one says nothing about layout."""
        word = chunk.rstrip(".")
        return (bool(self._keywords) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_\-]*", word) is not None
                and not {word, chunk} & self._keywords)

    def _starts_line(self, k: str) -> bool:
        """True for a word that begins a line every time it appears in the seeds."""
        return k[0].isalpha() and self._p(self._line_start, k) == 1.0

    def _p(self, counter: Counter, k: str) -> float:
        n = self._seen.get(k, 0)
        return counter.get(k, 0) / n if n else 0.0

    def _gkey(self, tok: Token) -> str:
        lit = self._lit.get(tok.type)
        return lit if lit is not None else tok.type

    def _chunks(self, program: str, tree: Tree | None) -> list[str]:
        if tree is None or not self._pairs:
            return program.split()
        toks = [t for t, _ in iter_tokens(tree)]
        chunks: list[str] = []
        prev = None
        for t in toks:
            if prev is not None:
                k = (self._gkey(prev), self._gkey(t))
                n = self._pairs.get(k, 0)
                if n and self._glue.get(k, 0) / n >= 0.5:
                    chunks[-1] += str(t)
                    prev = t
                    continue
            chunks.append(str(t))
            prev = t
        return chunks

    def format(self, program: str, tree: Tree | None = None) -> str:
        chunks = self._chunks(program, tree)
        if not self._multi_line:
            return " ".join(chunks)
        lines: list[tuple[int, list[str]]] = []
        cur: list[str] = []
        depth = 0
        for ch in chunks:
            k = self._seen_key(ch)
            if cur and self._starts_line(k):
                lines.append((depth, cur))
                cur = []
            if not cur and self._p(self._closes, k) >= 0.5:
                depth = max(0, depth - 1)
            cur.append(ch)
            if self._p(self._nl_after, k) >= 0.5 and not self._is_name(ch):
                lines.append((depth, cur))
                cur = []
                if self._p(self._opens, k) >= 0.5:
                    depth += 1
        if cur:
            lines.append((depth, cur))
        pad = " " * self._unit
        return "\n".join(pad * d + " ".join(toks) for d, toks in lines)

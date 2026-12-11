"""
grammaforge/core/describe.py

AST-grounded natural-language descriptions of programs.

The brief requires that "each instruction must accurately describe its
corresponding response". Asking an LLM to describe code can hallucinate, so
GrammaForge derives descriptions *from the parse tree*: every identifier,
literal and construct mentioned comes from the AST, so the description is
faithful by construction. (LLM paraphrases are optional and are only
accepted if they pass the entity-faithfulness check in quality.py.)

Templates live in the semantic spec (spec.yaml ``describe:``), keyed by rule
name. Rules without templates are transparent. Placeholders:

  {NAME} {NAME#2}      n-th token of that terminal type (direct children first)
  {rest:NAME}          all direct tokens of that type after the first, comma-joined
  {rule}               description of the nearest descendant of that rule
  {each:rule}          descriptions of all nearest descendants, "a, b and c"
  {count:rule}         number of nearest descendants of that rule
  {children}           descriptions of nearest templated descendants, "; "-joined
  {children<KW}        ... only those before the direct keyword token KW
  {children>KW}        ... only those after it
  {text} {text:rule}   normalised source text
  {body} {body:rule}   source text without leading keywords / trailing punctuation
  {lower:rule}         lower-cased words of that rule's text
  {kw}                 lower-cased first token of this node
  [ ... ]              optional section, dropped unless every placeholder in it
                       resolved to a non-empty value

Without any templates a generic outline describer is used, so a brand-new
language still gets faithful (if plainer) instructions with zero code.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from lark import Tree, Token

from grammaforge.core.lexicon import iter_tokens

_PLACEHOLDER = re.compile(r"\{([^{}]+)\}")
_OPTIONAL = re.compile(r"\[([^\[\]]*)\]")


def normalise_code(text: str) -> str:
    text = re.sub(r"\s+([,;)\]])", r"\1", text)
    text = re.sub(r"([(\[])\s+", r"\1", text)
    text = re.sub(r"(?<=\w) \. (?=\w)", ".", text)
    text = re.sub(r"\s+\.$", ".", text)
    return text.strip()


def _join_and(items: list[str]) -> str:
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


@dataclass
class Description:
    summary: str                      # one phrase, e.g. "workflow named `x` that ..."
    facts: list[str] = field(default_factory=list)   # top-level clauses for bullets
    entities: set[str] = field(default_factory=set)  # identifiers / literals mentioned
    brief: str = ""                   # short, still-accurate summary (spec `brief:`)

    def __post_init__(self) -> None:
        if not self.brief:
            self.brief = self.summary


class Describer:
    def __init__(self, spec: dict, literals: dict[str, str | None]) -> None:
        self._templates: dict[str, str] = dict(spec.get("describe") or {})
        self._brief: dict[str, str] = dict(spec.get("brief") or {})
        self._literals = literals
        self.display_name: str = spec.get("display_name") or spec.get("name", "DSL")
        self.artifact: str = spec.get("artifact", "program")

    # ------------------------------------------------------------------
    def describe(self, tree: Tree) -> Description:
        if not self._templates:
            return self._generic(tree)
        roots = [tree] if str(tree.data) in self._templates else self._nearest_templated(tree)
        if not roots:
            return self._generic(tree)
        if len(roots) > 1:
            # Several top-level units (e.g. two workflows in one file): describe all
            parts = [self._render(r) for r in roots]
            briefs = [self._render(r, self._brief[str(r.data)]) if str(r.data) in self._brief else p
                      for r, p in zip(roots, parts)]
            return Description(summary=" and a ".join(parts), facts=parts,
                               entities=self._entities(tree), brief=" and a ".join(briefs))
        root = roots[0]
        summary = self._render(root)
        facts = [self._render(n) for n in self._fact_nodes(root)]
        brief = ""
        if str(root.data) in self._brief:
            brief = self._render(root, self._brief[str(root.data)])
        return Description(summary=summary, facts=[f for f in facts if f],
                           entities=self._entities(tree), brief=brief)

    def _fact_nodes(self, root: Tree) -> list[Tree]:
        """Top-level clauses; pass-through templates ("{children}") are flattened."""
        out: list[Tree] = []
        for n in self._nearest_templated(root):
            if self._templates.get(str(n.data), "").strip() == "{children}":
                out.extend(self._nearest_templated(n))
            else:
                out.append(n)
        return out

    # ------------------------------------------------------------------
    # Tree search helpers
    # ------------------------------------------------------------------

    def _first_templated(self, tree: Tree) -> Tree | None:
        for node in tree.iter_subtrees_topdown():
            if str(node.data) in self._templates:
                return node
        return None

    def _nearest(self, node: Tree, rule: str | None) -> list[Tree]:
        """Nearest descendants matching rule (or any templated rule if rule is None),
        never descending into other templated nodes."""
        out: list[Tree] = []
        for ch in node.children:
            if not isinstance(ch, Tree):
                continue
            name = str(ch.data)
            if (rule is None and name in self._templates) or name == rule:
                out.append(ch)
            elif name not in self._templates:
                out.extend(self._nearest(ch, rule))
        return out

    def _nearest_templated(self, node: Tree) -> list[Tree]:
        return self._nearest(node, None)

    def _tokens_of_type(self, node: Tree, ttype: str) -> list[str]:
        direct = [str(c) for c in node.children if isinstance(c, Token) and c.type == ttype]
        if direct:
            return direct
        out: list[str] = []
        for ch in node.children:
            if isinstance(ch, Tree) and str(ch.data) not in self._templates:
                out.extend(self._tokens_of_type(ch, ttype))
        return out

    def _text(self, node: Tree) -> str:
        return normalise_code(" ".join(str(t) for t, _ in iter_tokens(node)))

    def _body(self, node: Tree) -> str:
        toks = [t for t, _ in iter_tokens(node)]
        full = list(toks)
        # drop leading keywords (e.g. "GROUP BY", "PROGRAM-ID.") ...
        while len(toks) > 1 and self._literals.get(toks[0].type) is not None and re.search(r"[A-Za-z]", str(toks[0])):
            toks.pop(0)
        # ... and trailing terminators (".", ";")
        while len(toks) > 1 and self._literals.get(toks[-1].type) is not None and str(toks[-1]) in (".", ";"):
            toks.pop()
        return normalise_code(" ".join(str(t) for t in (toks or full)))

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _render(self, node: Tree, override: str | None = None) -> str:
        tpl = override if override is not None else self._templates.get(str(node.data))
        if tpl is None:
            parts = [self._render(n) for n in self._nearest_templated(node)]
            return "; ".join(p for p in parts if p) or self._text(node)

        def resolve(expr: str) -> str:
            return self._resolve(node, expr.strip())

        def render_section(text: str) -> str:
            ok = True

            def sub(m: re.Match) -> str:
                nonlocal ok
                val = resolve(m.group(1))
                if not val:
                    ok = False
                return val

            out = _PLACEHOLDER.sub(sub, text)
            return out if ok else ""

        rendered = _OPTIONAL.sub(lambda m: render_section(m.group(1)), tpl)
        rendered = _PLACEHOLDER.sub(lambda m: resolve(m.group(1)), rendered)
        return re.sub(r"\s{2,}", " ", rendered).strip()

    def _resolve(self, node: Tree, expr: str) -> str:
        # keyword-split children
        m = re.fullmatch(r"children([<>])(.+)", expr)
        if m:
            kw = m.group(2)
            before, after, seen = [], [], False
            for ch in node.children:
                if isinstance(ch, Token) and str(ch) == kw:
                    seen = True
                    continue
                if isinstance(ch, Tree):
                    target = after if seen else before
                    if str(ch.data) in self._templates:
                        target.append(ch)
                    else:
                        target.extend(self._nearest_templated(ch))
            chosen = before if m.group(1) == "<" else after
            return "; ".join(r for r in (self._render(c) for c in chosen) if r)
        if expr == "children":
            return "; ".join(r for r in (self._render(c) for c in self._nearest_templated(node)) if r)
        if expr == "text":
            return self._text(node)
        if expr == "body":
            return self._body(node)
        if expr == "kw":
            toks = [t for t, _ in iter_tokens(node)]
            return str(toks[0]).lower() if toks else ""
        if ":" in expr:
            op, arg = expr.split(":", 1)
            if op == "rest":
                vals = self._tokens_of_type(node, arg)
                return ", ".join(vals[1:])
            targets = self._nearest(node, arg)
            if op == "each":
                return _join_and([self._render(t) for t in targets])
            if op == "count":
                return str(len(targets)) if targets else ""
            if op == "names":
                names = []
                for t in targets:
                    first = next((str(tok) for tok, _ in iter_tokens(t)
                                  if self._literals.get(tok.type) is None), "")
                    if first:
                        names.append(f"`{first}`")
                return _join_and(names)
            if not targets:
                return ""
            t = targets[0]
            if op == "text":
                return self._text(t)
            if op == "body":
                return self._body(t)
            if op == "lower":
                return " ".join(w.lower() for w in re.findall(r"[A-Za-z_]+", self._text(t)))
            return ""
        # Terminal type, optionally indexed
        m = re.fullmatch(r"([A-Z_][A-Z0-9_]*)(?:#(\d+))?", expr)
        if m:
            vals = self._tokens_of_type(node, m.group(1))
            idx = int(m.group(2) or 1) - 1
            return vals[idx] if 0 <= idx < len(vals) else ""
        # Rule description
        targets = self._nearest(node, expr)
        return self._render(targets[0]) if targets else ""

    # ------------------------------------------------------------------
    # Generic fallback (no templates in spec)
    # ------------------------------------------------------------------

    def _generic(self, tree: Tree) -> Description:
        facts: list[str] = []
        for node in tree.iter_subtrees_topdown():
            vals = [str(c) for c in node.children
                    if isinstance(c, Token) and self._literals.get(c.type) is None]
            if vals:
                human = str(node.data).replace("_", " ")
                facts.append(f"a {human} using " + _join_and([f"`{v}`" for v in vals]))
        summary = f"{self.artifact} containing " + _join_and(facts[:3]) if facts else self.artifact
        return Description(summary=summary, facts=facts, entities=self._entities(tree))

    def _entities(self, tree: Tree) -> set[str]:
        return {str(t) for t, _ in iter_tokens(tree) if self._literals.get(t.type) is None}


# ----------------------------------------------------------------------
# Instruction phrasing
# ----------------------------------------------------------------------

_GENERATE_STYLES: dict[str, list[str]] = {
    "terse": [
        "Write a {lang} {summary}.",
        "Create a {lang} {summary}.",
        "In {lang}, write a {summary}.",
    ],
    "detailed": [
        "Write a {lang} {artifact} that meets the following requirements:\n{bullets}",
        "Implement a {lang} {artifact}. Requirements:\n{bullets}",
        "I need a {lang} {artifact} with this behaviour:\n{bullets}",
    ],
    "beginner": [
        "I'm new to {lang}. Could you show me how to write a {summary}?",
        "As a {lang} beginner, how would I write a {summary}?",
    ],
    "expert": [
        "{lang}: implement a {summary}. Return only the code.",
        "Produce an idiomatic {lang} {summary}. Code only, no commentary.",
    ],
}


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def bullets(facts: list[str]) -> str:
    return "\n".join(f"- {_cap(f)}" for f in facts)


def generate_instruction(desc: Description, lang: str, artifact: str, style: str,
                         rng: random.Random | None = None) -> str:
    rng = rng or random
    facts = desc.facts or [desc.summary]
    tpl = rng.choice(_GENERATE_STYLES[style])
    summary = desc.summary
    if style in ("terse", "beginner") and desc.brief != desc.summary:
        # A brief summary is only used if it still pins down most of the program;
        # otherwise the pair would teach the model to hallucinate unstated code.
        ents = [e for e in desc.entities if e]
        mentioned = sum(1 for e in ents if e in desc.brief)
        if not ents or mentioned / len(ents) >= 0.6:
            summary = desc.brief
    return tpl.format(lang=lang, artifact=artifact, summary=summary, bullets=bullets(facts))


def explanation(desc: Description, lang: str, artifact: str) -> str:
    text = f"This {lang} code is a {desc.summary}."
    if desc.facts and len(desc.facts) > 1:
        text += "\n\nStep by step:\n" + bullets(desc.facts)
    return text


GENERATE_STYLES = list(_GENERATE_STYLES.keys())

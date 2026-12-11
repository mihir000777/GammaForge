"""
grammaforge/core/tasks.py

Turns one verified program into several *different* training tasks, matching
the use-cases in the brief (code completion, explanation, migration/repair):

  generate  instruction (grounded description)      -> program
  explain   program                                 -> grounded explanation
  bugfix    validator-confirmed broken variant      -> corrected program
  complete  first part of the program               -> full program

Bugfix variants are produced by spec-driven mutation operators and are kept
ONLY if the reference parser or the semantic validator actually rejects them,
so every bugfix pair is a real, checkable defect (this doubles as fuzzing
input for compilers / migration tools, as the brief notes).
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

import lark
from lark import Tree, Token
from lark.exceptions import LarkError

from grammaforge.core.describe import (
    Describer, Description, GENERATE_STYLES, generate_instruction, explanation,
)
from grammaforge.core.lexicon import iter_tokens, LayoutModel
from grammaforge.core.validators import SemanticValidator


@dataclass
class TaskSample:
    instruction: str
    response: str
    task_type: str
    style: str
    extra: dict = field(default_factory=dict)


class TaskBuilder:
    def __init__(
        self,
        describer: Describer,
        validator: SemanticValidator,
        parser: lark.Lark,
        layout: LayoutModel,
        literals: dict[str, str | None],
        rng: random.Random | None = None,
        paraphraser=None,
    ) -> None:
        self._d = describer
        self._v = validator
        self._p = parser
        self._layout = layout
        self._lit = literals
        self._rng = rng or random.Random()
        self._paraphraser = paraphraser
        self.lang = describer.display_name
        self.artifact = describer.artifact

    # ------------------------------------------------------------------
    def build(self, program: str, tree: Tree) -> tuple[list[TaskSample], Description]:
        desc = self._d.describe(tree)
        out: list[TaskSample] = []

        # 2 generate tasks in distinct styles
        for style in self._rng.sample(GENERATE_STYLES, 2):
            instr = generate_instruction(desc, self.lang, self.artifact, style, self._rng)
            out.append(TaskSample(instr, program, "generate", style))

        # Optional LLM paraphrase (only kept if faithful — checked by caller)
        if self._paraphraser is not None:
            para = self._paraphraser(desc, program)
            if para:
                out.append(TaskSample(para, program, "generate", "llm_paraphrase"))

        # explain
        out.append(TaskSample(
            self._rng.choice([
                f"Explain what this {self.lang} code does:\n```\n{program}\n```",
                f"Describe the behaviour of the following {self.lang} {self.artifact}.\n```\n{program}\n```",
            ]),
            explanation(desc, self.lang, self.artifact), "explain", "explain",
        ))

        bug = self.make_bug(program, tree)
        if bug:
            buggy, kind, err = bug
            if self._rng.random() < 0.5:
                instr = (f"This {self.lang} {self.artifact} is rejected with the error "
                         f"\"{err}\". Fix it and return the corrected code.\n```\n{buggy}\n```")
            else:
                instr = (f"Find and fix the bug in this {self.lang} {self.artifact}. "
                         f"Return the corrected code.\n```\n{buggy}\n```")
            out.append(TaskSample(instr, program, "bugfix", kind, {"bug_kind": kind, "error": err}))

        prefix = self.make_prefix(program)
        if prefix:
            out.append(TaskSample(
                f"Complete the following {self.lang} {self.artifact} so that it is a "
                f"{desc.summary}.\n```\n{prefix}\n```",
                program, "complete", "complete",
            ))
        return out, desc

    # ------------------------------------------------------------------
    # Completion
    # ------------------------------------------------------------------

    def make_prefix(self, program: str) -> str | None:
        lines = program.splitlines()
        if len(lines) >= 4:
            cut = self._rng.randint(max(1, len(lines) // 3), max(1, (2 * len(lines)) // 3))
            return "\n".join(lines[:cut])
        toks = program.split()
        if len(toks) >= 10:
            cut = self._rng.randint(len(toks) // 3, (2 * len(toks)) // 3)
            return " ".join(toks[:cut])
        return None

    # ------------------------------------------------------------------
    # Bug injection (spec-driven, validator-confirmed)
    # ------------------------------------------------------------------

    def make_bug(self, program: str, tree: Tree) -> tuple[str, str, str] | None:
        pairs = list(iter_tokens(tree))
        toks = [str(t) for t, _ in pairs]
        ops = [self._op_undeclared, self._op_duplicate, self._op_range,
               self._op_drop_punct, self._op_keyword_typo]
        self._rng.shuffle(ops)
        for op in ops:
            res = op(pairs, toks)
            if not res:
                continue
            new_toks, kind = res
            buggy = self._layout.format(" ".join(new_toks))
            try:  # keep seed-style token gluing in the buggy variant when it still parses
                buggy = self._layout.format(buggy, self._p.parse(buggy))
            except LarkError:
                pass
            err = self._failure(buggy)
            if err:
                return buggy, kind, err
        return None

    def _failure(self, src: str) -> str | None:
        try:
            t = self._p.parse(src)
        except LarkError as e:
            first = str(e).strip().splitlines()[0]
            return re.sub(r"\s+", " ", first)[:140]
        errs = self._v.validate(t, src)
        return errs[0][:160] if errs else None

    def _ident_positions(self, pairs, rule: str | None = None) -> list[int]:
        return [i for i, (t, parent) in enumerate(pairs)
                if self._lit.get(t.type) is None and t.type in ("NAME", "CNAME", "IDENT", "IDENTIFIER")
                and (rule is None or str(parent.data) == rule)]

    def _op_undeclared(self, pairs, toks):
        for r in self._v.rules:
            if r.get("type") != "declared_before_use":
                continue
            pos = self._ident_positions(pairs, r["use_node"])
            if pos:
                i = self._rng.choice(pos)
                new = list(toks)
                orig = new[i]
                new[i] = (orig + "_TMP") if orig.isupper() else (orig + "_tmp")
                if "-" in orig:
                    new[i] = orig + "-TMP"
                return new, "undeclared_reference"
        return None

    def _op_duplicate(self, pairs, toks):
        for r in self._v.rules:
            if r.get("type") != "unique_names":
                continue
            pos = self._ident_positions(pairs, r["node"])
            if len(pos) >= 2:
                a, b = self._rng.sample(pos, 2)
                new = list(toks)
                new[b] = new[a]
                return new, "duplicate_name"
        return None

    def _op_range(self, pairs, toks):
        for r in self._v.rules:
            if r.get("type") != "value_range":
                continue
            pos = [i for i, (t, parent) in enumerate(pairs)
                   if str(parent.data) == r["node"] and str(t).isdigit()]
            if pos:
                i = self._rng.choice(pos)
                new = list(toks)
                new[i] = str(int(float(r.get("max", 100))) + self._rng.randint(1, 50))
                return new, "value_out_of_range"
        return None

    def _op_drop_punct(self, pairs, toks):
        pos = [i for i, (t, _) in enumerate(pairs)
               if self._lit.get(t.type) is not None and not re.search(r"\w", str(t))]
        if not pos:
            return None
        i = self._rng.choice(pos)
        return toks[:i] + toks[i + 1:], "missing_token"

    def _op_keyword_typo(self, pairs, toks):
        pos = [i for i, (t, _) in enumerate(pairs)
               if self._lit.get(t.type) is not None and re.fullmatch(r"[A-Za-z][A-Za-z\-]{2,}", str(t))]
        if not pos:
            return None
        i = self._rng.choice(pos)
        kw = toks[i]
        j = self._rng.randrange(1, len(kw))
        new = list(toks)
        new[i] = kw[:j - 1] + kw[j] + kw[j - 1] + kw[j + 1:] if j < len(kw) - 1 else kw[:-1]
        if new[i] == kw:
            new[i] = kw[:-1]
        return new, "keyword_typo"

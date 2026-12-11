"""
grammaforge/llm/enrich.py

Enricher: takes a skeleton program string (output of CoverageSampler),
uses an LLMClient to:
  1. Replace placeholder terminals with realistic identifiers/values.
  2. Generate 5 instruction strings per program (terse, verbose,
     beginner, expert, bugfix).
  3. Optionally mutate seed programs to produce variants.

Retry loop (up to max_retries):
  - If parse or semantic validation fails, feed the exact error back
    to the LLM and retry.
  - Track retries and rejection reasons.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import lark
from lark.exceptions import LarkError

from grammaforge.llm.base import LLMClient
from grammaforge.core.validators import SemanticValidator


INSTRUCTION_STYLES = ["terse", "verbose", "beginner", "expert", "bugfix"]
TASK_TYPES = ["generate", "bugfix", "explain", "translate"]


@dataclass
class EnrichResult:
    program: str
    instructions: list[str] = field(default_factory=list)
    retries: int = 0
    rejection_reason: str | None = None   # None = accepted
    task_type: str = "generate"
    instruction_style: str = "terse"
    is_simulated: bool = False            # True when MockClient was used
    source: str = "llm"                   # "llm" = model rewrite kept, "fallback" = verified original kept
    llm_error: str = ""                   # transport error talking to the LLM, if any


class Enricher:
    """
    Wraps an LLMClient and drives the enrich + validate + retry loop.
    """

    def __init__(
        self,
        client: LLMClient,
        validator: SemanticValidator,
        parser: lark.Lark,
        max_retries: int = 3,
        with_instructions: bool = True,
    ) -> None:
        self._with_instructions = with_instructions
        self._client = client
        self._validator = validator
        self._parser = parser
        self._max_retries = max_retries
        self._is_mock = "mock" in client.name().lower() or "simulated" in client.name().lower()
        self.style_example: str = ""          # a seed program shown to the LLM as a syntax reference
        self.is_copy = None                   # callable(program, tree) -> True if it copies a seed
        self.skip_invalid = False             # skip the LLM for candidates that are already invalid

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def enrich_skeleton(self, skeleton: str, dsl_name: str = "DSL") -> EnrichResult:
        """
        Takes a skeleton (may contain placeholder tokens), asks LLM to
        fill in realistic values, then validates. Retries on failure.
        """
        last_error = ""
        program = skeleton

        if self.skip_invalid and not self._is_mock:
            # Don't spend an LLM call on a candidate that is already invalid: the
            # verifier would reject it unless the model repairs it, which small
            # local models rarely do.
            reason = self._own_failure(self._repair_skeleton(skeleton))
            if reason:
                return EnrichResult(program=skeleton, retries=0, rejection_reason=reason,
                                    is_simulated=self._is_mock, source="fallback")

        # Cap output near the program's own size so a model cannot ramble
        budget = min(384, max(96, len(skeleton) // 2 + 64))
        for attempt in range(self._max_retries + 1):
            prompt = self._build_enrich_prompt(skeleton, dsl_name, attempt, last_error)
            try:
                raw = self._client.generate(prompt, max_tokens=budget)
            except Exception as e:  # noqa: BLE001
                last_error = f"LLMError: {e}"
                continue
            program = self._extract_code(raw, skeleton)

            # Parse check
            try:
                tree = self._parser.parse(program)
            except LarkError as e:
                last_error = f"ParseError: {e}"
                continue

            # Semantic check
            errors = self._validator.validate(tree, program)
            if errors:
                last_error = f"SemanticError: {errors[0]}"
                continue

            # Small models often echo the example program back instead of rewriting
            if self.is_copy is not None and self.is_copy(program, tree):
                last_error = "CopyError: the model returned a copy of an example program"
                continue

            # Passed — generate instructions
            instructions = self.generate_instructions(program, dsl_name) if self._with_instructions else []
            style = INSTRUCTION_STYLES[0]
            task = TASK_TYPES[0]
            if instructions:
                style = INSTRUCTION_STYLES[0]
                task = "generate"

            return EnrichResult(
                program=program,
                instructions=instructions,
                retries=attempt,
                rejection_reason=None,
                task_type=task,
                instruction_style=style,
                is_simulated=self._is_mock,
            )

        # Fallback: if the LLM broke syntax on a valid grammar skeleton,
        # repair any placeholder tokens on the original skeleton and verify it.
        repaired = self._repair_skeleton(skeleton)
        own_reason = ""
        try:
            tree = self._parser.parse(repaired)
            sem = self._validator.validate(tree, repaired)
            if sem:
                own_reason = f"SemanticError: {sem[0]}"
            if not sem:
                instructions = self.generate_instructions(repaired, dsl_name) if self._with_instructions else []
                return EnrichResult(
                    program=repaired,
                    instructions=instructions,
                    retries=self._max_retries,
                    rejection_reason=None,
                    task_type="generate",
                    instruction_style=INSTRUCTION_STYLES[0],
                    is_simulated=self._is_mock,
                    source="fallback",
                    llm_error=last_error if last_error.startswith("LLMError") else "",
                )
        except LarkError as e:
            own_reason = f"ParseError: {e}"

        # Report why the ORIGINAL candidate failed (the LLM's last error is secondary)
        return EnrichResult(
            program=repaired if own_reason else program,
            instructions=[],
            retries=self._max_retries,
            rejection_reason=own_reason or last_error or "max_retries_exceeded",
            task_type="generate",
            instruction_style="terse",
            is_simulated=self._is_mock,
            source="fallback",
            llm_error=last_error if last_error.startswith("LLMError") else "",
        )

    def _own_failure(self, program: str) -> str:
        try:
            tree = self._parser.parse(program)
        except LarkError as e:
            return f"ParseError: {e}"
        sem = self._validator.validate(tree, program)
        return f"SemanticError: {sem[0]}" if sem else ""

    def generate_instructions(self, program: str, dsl_name: str) -> list[str]:
        """
        Returns 5 instruction strings, one per style.
        Batches into a single LLM call for real backends (Ollama/OpenAI) for speed,
        and keeps per-style calls for MockClient.
        """
        if not self._is_mock:
            import json
            batch_prompt = (
                f"Write 5 natural-language instructions for the {dsl_name} program below, "
                f"one for each style: terse, verbose, beginner, expert, bugfix.\n"
                f"Return ONLY a JSON object with keys terse, verbose, beginner, expert, bugfix.\n\n"
                f"PROGRAM:\n{program}"
            )
            try:
                raw = self._client.generate(batch_prompt, max_tokens=384)
                m = re.search(r"\{.*\}", raw, re.DOTALL)
                if m:
                    parsed = json.loads(m.group(0))
                    out = [
                        str(parsed.get(s, "")).strip() or f"[{s}] Write a valid {dsl_name} program."
                        for s in INSTRUCTION_STYLES
                    ]
                    if any(parsed.get(s) for s in INSTRUCTION_STYLES):
                        return out
            except Exception:  # noqa: BLE001
                pass

        instructions: list[str] = []
        for style in INSTRUCTION_STYLES:
            prompt = self._build_instruction_prompt(program, dsl_name, style)
            try:
                instr = self._client.generate(prompt, max_tokens=192).strip()
            except Exception:  # noqa: BLE001
                instr = f"[{style}] Write a valid {dsl_name} program."
            instructions.append(instr or f"[{style}] Write a valid {dsl_name} program.")
        return instructions

    def mutate_seed(self, seed_program: str, dsl_name: str) -> EnrichResult:
        """
        Ask the LLM to produce a variation of a seed program.
        Useful for expanding coverage from seed examples.
        """
        prompt = self._build_mutate_prompt(seed_program, dsl_name)
        last_error = ""

        for attempt in range(self._max_retries + 1):
            if attempt > 0:
                prompt = self._build_enrich_prompt(seed_program, dsl_name, attempt, last_error)
            try:
                raw = self._client.generate(prompt, max_tokens=384)
            except Exception as e:  # noqa: BLE001
                last_error = f"LLMError: {e}"
                continue
            program = self._extract_code(raw, seed_program)

            try:
                tree = self._parser.parse(program)
            except LarkError as e:
                last_error = f"ParseError: {e}"
                continue

            errors = self._validator.validate(tree, program)
            if errors:
                last_error = f"SemanticError: {errors[0]}"
                continue

            instructions = self.generate_instructions(program, dsl_name) if self._with_instructions else []
            return EnrichResult(
                program=program,
                instructions=instructions,
                retries=attempt,
                rejection_reason=None,
                task_type="generate",
                instruction_style="terse",
                is_simulated=self._is_mock,
            )

        return EnrichResult(
            program=seed_program,
            instructions=[],
            retries=self._max_retries,
            rejection_reason=last_error or "mutation_failed",
            task_type="generate",
            instruction_style="terse",
            is_simulated=self._is_mock,
        )

    # ------------------------------------------------------------------
    # Prompt builders
    # ------------------------------------------------------------------

    def _build_enrich_prompt(
        self, skeleton: str, dsl_name: str, attempt: int, last_error: str
    ) -> str:
        if self._is_mock:
            lines = [
                f"You are an expert programmer writing {dsl_name} programs.",
                "",
                "Take the following skeleton program and replace all placeholder tokens",
                "(tokens like placeholder_N or __PLACEHOLDER_*__) with realistic,",
                "meaningful identifiers and values. Keep the overall structure intact.",
                "Return ONLY the completed program with no explanation.",
                "",
            ]
        else:
            lines = [f"You are an expert {dsl_name} programmer."]
            if self.style_example:
                lines += ["", f"This is real, valid {dsl_name} code:", self.style_example]
            lines += [
                "",
                f"Rewrite the {dsl_name} program below so that its names, strings and numbers",
                "are realistic and meaningful for a business application.",
                "Keep EXACTLY the same keywords, punctuation and statement structure.",
                "Do not add, remove or reorder statements, and do not copy the example above.",
                "Return ONLY the code, with no explanation and no markdown fences.",
                "",
            ]
        if attempt > 0 and last_error:
            lines += [
                f"PREVIOUS ATTEMPT FAILED WITH: {last_error}",
                "Fix the error and try again.",
                "",
            ]
        lines += ["SKELETON:", skeleton]
        return "\n".join(lines)

    def _build_instruction_prompt(
        self, program: str, dsl_name: str, style: str
    ) -> str:
        style_desc = {
            "terse":   "one concise sentence",
            "verbose": "2-3 detailed sentences with context",
            "beginner":"friendly, as if explaining to a beginner with no prior DSL knowledge",
            "expert":  "technical, assuming deep expertise in the DSL",
            "bugfix":  "ask the user to find and fix a bug in the program",
        }
        return (
            f"INSTRUCTION_STYLE: {style}\n"
            f"Write a natural-language instruction for the following {dsl_name} program.\n"
            f"Style: {style_desc.get(style, 'neutral')}.\n"
            f"Return ONLY the instruction text.\n\n"
            f"PROGRAM:\n{program}"
        )

    def _build_mutate_prompt(self, seed: str, dsl_name: str) -> str:
        return (
            f"You are an expert {dsl_name} programmer.\n"
            f"Write a NEW {dsl_name} program that is a creative variation of the one below.\n"
            f"Change the structure, identifiers, and logic, but keep it syntactically valid.\n"
            f"Return ONLY the program.\n\n"
            f"ORIGINAL:\n{seed}"
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _repair_skeleton(skeleton: str) -> str:
        """Replace placeholder tokens in a grammar skeleton with clean identifiers."""
        counter = 0

        def _repl(_m: re.Match[str]) -> str:
            nonlocal counter
            counter += 1
            return f"ITEM{counter}"

        return re.sub(r"(__PLACEHOLDER_[A-Z0-9_]+__|placeholder_\d+)", _repl, skeleton)

    def _extract_code(self, raw: str, fallback: str) -> str:
        """
        Strip markdown code fences if present; return cleaned code.
        Falls back to the original skeleton if the response is empty.
        """
        # Remove ```lang ... ``` or ``` ... ```
        m = re.search(r'```[\w]*\n?(.*?)```', raw, re.DOTALL)
        if m:
            return m.group(1).strip()
        stripped = raw.strip()
        return stripped if stripped else fallback

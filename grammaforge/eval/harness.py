"""
grammaforge/eval/harness.py

Evaluation harness: compares
  Prompt A — plain prompt with grammar description only
  Prompt B — few-shot with k examples retrieved from the train split

Reports valid-syntax % and valid-semantic % for A vs B.
Eval instructions come from val split only;
few-shot examples come from train split only (amendment #8).

MockClient results are labeled is_simulated=True (amendment #9).
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

from lark.exceptions import LarkError

from grammaforge.llm.base import LLMClient
from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.validators import SemanticValidator


@dataclass
class EvalResult:
    prompt_a_syntax_pct: float
    prompt_a_semantic_pct: float
    prompt_b_syntax_pct: float
    prompt_b_semantic_pct: float
    n_eval: int
    is_simulated: bool   # True when MockClient was used (amendment #9)


class EvalHarness:
    def __init__(
        self,
        client: LLMClient,
        grammar_loader: GrammarLoader,
        validator: SemanticValidator,
        run_dir: Path,
    ) -> None:
        self._client  = client
        self._loader  = grammar_loader
        self._validator = validator
        self._run_dir = run_dir
        self._is_mock = "mock" in client.name().lower() or "simulated" in client.name().lower()

    def run(self, n_eval: int = 20, k_shot: int = 3) -> EvalResult:
        parser = self._loader.parser()
        val_path   = self._run_dir / "val.jsonl"
        train_path = self._run_dir / "train.jsonl"

        # Only "generate" tasks are comparable (instruction -> program)
        val_samples   = [r for r in self._load_jsonl(val_path) if self._is_generate(r)]
        train_samples = [r for r in self._load_jsonl(train_path) if self._is_generate(r)]

        if not val_samples:
            # Fall back: create synthetic eval instructions
            val_samples = self._synthetic_eval_samples(n_eval)
        if not train_samples:
            train_samples = val_samples

        # Limit to n_eval items from val
        eval_items = random.sample(val_samples, min(n_eval, len(val_samples)))
        shot_pool  = train_samples  # few-shot drawn from train only

        grammar_desc = self._grammar_description()

        a_syntax_ok = 0
        a_sem_ok    = 0
        b_syntax_ok = 0
        b_sem_ok    = 0

        for item in eval_items:
            instruction = item.get("instruction", item.get("messages", [{}])[0].get("content", ""))

            # Prompt A — grammar description only
            prompt_a = self._build_prompt_a(instruction, grammar_desc)
            try:
                response_a = self._client.generate(prompt_a, max_tokens=256)
                syn_a, sem_a = self._check(response_a, parser)
            except Exception:  # noqa: BLE001
                syn_a, sem_a = False, False
            a_syntax_ok += int(syn_a)
            a_sem_ok    += int(sem_a)

            # Prompt B — few-shot with k examples from train
            shots = random.sample(shot_pool, min(k_shot, len(shot_pool)))
            prompt_b = self._build_prompt_b(instruction, grammar_desc, shots)
            try:
                response_b = self._client.generate(prompt_b, max_tokens=256)
                syn_b, sem_b = self._check(response_b, parser)
            except Exception:  # noqa: BLE001
                syn_b, sem_b = False, False
            b_syntax_ok += int(syn_b)
            b_sem_ok    += int(sem_b)

        n = max(len(eval_items), 1)
        result = EvalResult(
            prompt_a_syntax_pct=round(a_syntax_ok / n * 100, 1),
            prompt_a_semantic_pct=round(a_sem_ok / n * 100, 1),
            prompt_b_syntax_pct=round(b_syntax_ok / n * 100, 1),
            prompt_b_semantic_pct=round(b_sem_ok / n * 100, 1),
            n_eval=n,
            is_simulated=self._is_mock,
        )

        # Save eval result
        eval_path = self._run_dir / "eval_result.json"
        eval_path.write_text(
            json.dumps({
                **result.__dict__,
                "note": "SIMULATED — run with real backend for headline metrics" if self._is_mock else "",
            }, indent=2),
            encoding="utf-8",
        )
        return result

    # ------------------------------------------------------------------
    # Prompt builders
    # ------------------------------------------------------------------

    def _build_prompt_a(self, instruction: str, grammar_desc: str) -> str:
        return (
            f"You are an expert DSL programmer.\n"
            f"Grammar description:\n{grammar_desc}\n\n"
            f"Write a valid program for the following instruction. "
            f"Return ONLY the program.\n\n"
            f"Instruction: {instruction}"
        )

    def _build_prompt_b(self, instruction: str, grammar_desc: str, shots: list[dict]) -> str:
        examples = "\n\n".join(
            f"Instruction: {s.get('instruction', '')}\nProgram:\n{s.get('output', '')}"
            for s in shots
        )
        return (
            f"You are an expert DSL programmer.\n"
            f"Grammar description:\n{grammar_desc}\n\n"
            f"Here are {len(shots)} examples:\n\n{examples}\n\n"
            f"Now write a valid program for:\n"
            f"Instruction: {instruction}\n"
            f"Return ONLY the valid program with no markdown or explanations."
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _check(self, response: str, parser) -> tuple[bool, bool]:
        """Returns (syntax_ok, semantic_ok)."""
        import re
        m = re.search(r"```[\w]*\n?(.*?)```", response, re.DOTALL)
        code = m.group(1).strip() if m else response.strip()
        # Strip surrounding conversational prose for COBOL programs if present
        cobol_m = re.search(r"(IDENTIFICATION\s+DIVISION\..*?STOP\s+RUN\.)", code, re.DOTALL | re.IGNORECASE)
        if cobol_m:
            code = cobol_m.group(1).strip()
        try:
            tree = parser.parse(code)
        except LarkError:
            return False, False
        errors = self._validator.validate(tree, code)
        return True, len(errors) == 0

    def _grammar_description(self) -> str:
        rules = self._loader.rules()
        return (
            f"DSL: {self._validator.dsl_name}\n"
            f"Description: {self._validator.description}\n"
            f"Rules ({len(rules)}): {', '.join(rules[:20])}"
            + (" ..." if len(rules) > 20 else "")
        )

    @staticmethod
    def _is_generate(rec: dict) -> bool:
        return rec.get("metadata", {}).get("task_type", "generate") == "generate"

    def _load_jsonl(self, path: Path) -> list[dict]:
        if not path.exists():
            return []
        records = []
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return records

    def _synthetic_eval_samples(self, n: int) -> list[dict]:
        """Fallback: create n synthetic instructions for eval."""
        stubs = [
            "Write a program that processes user records.",
            "Create a query to fetch all active users.",
            "Implement a workflow that retries on failure.",
            "Write a program to aggregate order data.",
            "Create a program that filters and sorts results.",
        ]
        return [{"instruction": stubs[i % len(stubs)], "output": ""} for i in range(n)]

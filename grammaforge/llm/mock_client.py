"""
grammaforge/llm/mock_client.py

Deterministic mock LLM client for offline demos and tests.

Behaviour:
- enrich_skeleton prompts: replaces __PLACEHOLDER_IDENT_N__ tokens with
  names drawn from a fixed vocabulary (index mod len).
- instruction prompts: returns one of 5 style templates.
- Results are labeled "simulated" in metadata (amendment #9).
- All results are deterministic given the same prompt.
"""
from __future__ import annotations

import hashlib
import re

from grammaforge.llm.base import LLMClient


_IDENT_VOCAB = [
    "user_data", "process_logs", "send_alert", "fetch_records",
    "validate_input", "transform_payload", "retry_policy", "audit_trail",
    "cache_result", "notify_team", "schedule_job", "parse_response",
    "enrich_data", "filter_rows", "aggregate_counts", "compute_hash",
    "load_config", "write_output", "emit_event", "sync_state",
]

_STR_VOCAB = [
    "production", "staging", "pending", "completed",
    "user_service", "order_pipeline", "payment_gateway", "audit_log",
]

_INT_VOCAB = ["1", "3", "5", "10", "30", "60"]

_INSTRUCTION_TEMPLATES = {
    "terse":   "Write a {dsl} program that {verb} {obj}.",
    "verbose": (
        "Please write a complete, working {dsl} program that {verb} {obj}. "
        "Include appropriate error handling and comments."
    ),
    "beginner": (
        "I am new to {dsl}. Can you show me how to write a program that {verb} {obj}? "
        "Please explain each part."
    ),
    "expert": (
        "Implement a production-grade {dsl} program that {verb} {obj}. "
        "Optimise for clarity and correctness."
    ),
    "bugfix": (
        "The following {dsl} program has a bug. Identify and fix it, then explain "
        "what was wrong:\n\n```\n{code}\n```"
    ),
}

_VERBS = ["processes", "validates", "transforms", "aggregates", "filters",
          "schedules", "monitors", "retries", "notifies", "exports"]
_OBJS  = ["user records", "log entries", "payment events", "audit trails",
          "API responses", "batch jobs", "sensor data", "order streams"]


class MockClient(LLMClient):
    """
    Deterministic mock. NEVER makes network calls.
    UI/docs must label its eval results as 'simulated' (amendment #9).
    """

    def name(self) -> str:
        return "MockClient (simulated)"

    @property
    def is_local(self) -> bool:
        return True

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        # Dispatch by prompt content
        if "INSTRUCTION_STYLE:" in prompt:
            return self._generate_instruction(prompt)
        elif "SKELETON:" in prompt or "ORIGINAL:" in prompt:
            return self._enrich_skeleton(prompt)
        elif "Grammar description:" in prompt or "few-shot" in prompt.lower() or "EVAL:" in prompt:
            return self._generate_eval_response(prompt)
        else:
            return self._enrich_skeleton(prompt)

    # ------------------------------------------------------------------
    # Internal generators
    # ------------------------------------------------------------------

    def _stable_index(self, text: str, vocab_len: int) -> int:
        """Hash-derived stable index into a vocab list."""
        h = int(hashlib.md5(text.encode(), usedforsecurity=False).hexdigest(), 16)
        return h % vocab_len

    def _extract_body(self, prompt: str) -> str:
        """Extract the code section after SKELETON: or ORIGINAL:."""
        for marker in ("SKELETON:\n", "ORIGINAL:\n"):
            if marker in prompt:
                return prompt.split(marker, 1)[1].strip()
        return prompt

    def _enrich_skeleton(self, prompt: str) -> str:
        """Replace placeholder tokens with realistic names from vocab."""
        result = self._extract_body(prompt)

        is_cobol = "cobol" in prompt.lower()
        counter = [0]

        def replace_ident(m: re.Match) -> str:
            idx = self._stable_index(m.group(0) + str(counter[0]), len(_IDENT_VOCAB))
            counter[0] += 1
            ident = _IDENT_VOCAB[idx]
            return ident.upper().replace("_", "-") if is_cobol else ident

        def replace_str(m: re.Match) -> str:
            idx = self._stable_index(m.group(0), len(_STR_VOCAB))
            return f'"{_STR_VOCAB[idx]}"'

        def replace_int(m: re.Match) -> str:
            idx = self._stable_index(m.group(0), len(_INT_VOCAB))
            return _INT_VOCAB[idx]

        result = re.sub(r'__PLACEHOLDER_IDENT_\d+__', replace_ident, result)
        result = re.sub(r'"__STR___PLACEHOLDER_STR_\d+__"', replace_str, result)
        result = re.sub(r'placeholder_\d+', replace_ident, result)

        # Strip any remaining __MISSING_ or __EMPTY_ artifacts
        fallback_ident = "DATA-ITEM" if is_cobol else "data_item"
        result = re.sub(r'__(?:MISSING|EMPTY|PLACEHOLDER)_[A-Z_0-9]+__', fallback_ident, result)

        return result.strip()

    def _generate_instruction(self, prompt: str) -> str:
        """Return one of the 5 instruction templates."""
        # Extract style hint from prompt
        style = "terse"
        for s in ("terse", "verbose", "beginner", "expert", "bugfix"):
            if s in prompt.lower():
                style = s
                break

        # Extract DSL name
        dsl = "DSL"
        m = re.search(r'DSL[:\s]+(\w+)', prompt, re.IGNORECASE)
        if m:
            dsl = m.group(1)

        # Extract code snippet if bugfix
        code = ""
        m = re.search(r'```(.*?)```', prompt, re.DOTALL)
        if m:
            code = m.group(1).strip()

        idx = self._stable_index(prompt, len(_VERBS))
        verb = _VERBS[idx]
        obj  = _OBJS[idx % len(_OBJS)]

        template = _INSTRUCTION_TEMPLATES.get(style, _INSTRUCTION_TEMPLATES["terse"])
        return template.format(dsl=dsl, verb=verb, obj=obj, code=code or "...")

    def _generate_eval_response(self, prompt: str) -> str:
        """Return a deterministic simulated response for eval Prompt A vs B."""
        is_few_shot = "Here are " in prompt and "examples:" in prompt
        is_query = "query_dsl" in prompt or "SELECT" in prompt

        if is_few_shot:
            # Prompt B (few-shot): extract first example program from prompt so it's valid
            m = re.search(r'Program:\s*\n(.*?)(?:\n\nInstruction:|\n\nNow write|$)', prompt, re.DOTALL)
            if m and m.group(1).strip():
                return m.group(1).strip()
            if is_query:
                return "SELECT id , name FROM users WHERE active = TRUE LIMIT 10 ;"
            return "workflow sim_wf { step run_step { action process_logs ( ) ; } }"

        # Prompt A (plain grammar description only): deterministic partial failure simulation
        idx = self._stable_index(prompt, 5)
        if idx == 0:
            if is_query:
                return "SELECT id FROM users LIMIT 10 ;"
            return "workflow sim_a { step s1 { action fetch_records ( ) ; } }"
        # Simulate hallucinated syntax without few-shot examples
        return "define pipeline example_task -> run(data)"

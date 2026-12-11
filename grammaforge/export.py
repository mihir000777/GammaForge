"""
grammaforge/export.py

Exports accepted samples to:
  - chat-JSONL  (OpenAI messages format)
  - Alpaca-JSONL
  - train split (90% of PROGRAMS, amendment #8)
  - val split   (10% of PROGRAMS)
  - run report JSON

Split is by program, not by sample: all instruction variants of a
given program stay in the same split to prevent data leakage.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Sample:
    instruction: str
    program: str
    rules_covered: list[str]
    ast_depth: int
    token_length: int
    task_type: str
    instruction_style: str
    retries: int
    checks: dict[str, bool]
    is_simulated: bool = False
    response: str = ""          # model target; defaults to `program` (generate tasks)
    extra: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.response:
            self.response = self.program


@dataclass
class ExportResult:
    chat_jsonl_path: Path
    alpaca_jsonl_path: Path
    train_path: Path
    val_path: Path
    n_train: int
    n_val: int
    report_path: Path
    card_path: Path | None = None


class Exporter:
    def __init__(self, run_dir: Path, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self._run_dir = run_dir
        self._run_dir.mkdir(parents=True, exist_ok=True)

    def export(self, samples: list[Sample], metadata: dict) -> ExportResult:
        """
        Export all samples. Train/val split is by PROGRAM (amendment #8).
        Returns ExportResult with paths and counts.
        """
        # Group samples by program
        program_groups: dict[str, list[Sample]] = {}
        for s in samples:
            program_groups.setdefault(s.program, []).append(s)

        # Shuffle programs and split 90/10
        programs = list(program_groups.keys())
        self._rng.shuffle(programs)
        split_idx = max(1, int(len(programs) * 0.9))
        train_programs = set(programs[:split_idx])
        val_programs   = set(programs[split_idx:])

        train_samples = [s for s in samples if s.program in train_programs]
        val_samples   = [s for s in samples if s.program in val_programs]

        # Write all formats
        chat_path   = self._write_chat_jsonl(samples, "dataset_chat.jsonl")
        alpaca_path = self._write_alpaca_jsonl(samples, "dataset_alpaca.jsonl")
        train_path  = self._write_alpaca_jsonl(train_samples, "train.jsonl")
        val_path    = self._write_alpaca_jsonl(val_samples, "val.jsonl")

        # Compute run stats
        report = self._build_report(samples, train_samples, val_samples, metadata)
        report_path = self._run_dir / "report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        card_path = self._write_card(report)

        return ExportResult(
            chat_jsonl_path=chat_path,
            alpaca_jsonl_path=alpaca_path,
            train_path=train_path,
            val_path=val_path,
            n_train=len(train_samples),
            n_val=len(val_samples),
            report_path=report_path,
            card_path=card_path,
        )

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def _write_chat_jsonl(self, samples: list[Sample], name: str) -> Path:
        path = self._run_dir / name
        with path.open("w", encoding="utf-8") as f:
            for s in samples:
                record = {
                    "messages": [
                        {"role": "user",      "content": s.instruction},
                        {"role": "assistant", "content": s.response},
                    ],
                    "metadata": self._meta(s),
                }
                f.write(json.dumps(record) + "\n")
        return path

    def _write_alpaca_jsonl(self, samples: list[Sample], name: str) -> Path:
        path = self._run_dir / name
        with path.open("w", encoding="utf-8") as f:
            for s in samples:
                record = {
                    "instruction": s.instruction,
                    "input": "",
                    "output": s.response,
                    "metadata": self._meta(s),
                }
                f.write(json.dumps(record) + "\n")
        return path

    def _meta(self, s: Sample) -> dict:
        return {
            "task_type":        s.task_type,
            "instruction_style": s.instruction_style,
            "ast_depth":        s.ast_depth,
            "token_length":     s.token_length,
            "retries":          s.retries,
            "checks":           s.checks,
            "is_simulated":     s.is_simulated,
            **({"program": s.program} if s.response != s.program else {}),
            **s.extra,
        }

    def _build_report(
        self,
        all_samples: list[Sample],
        train: list[Sample],
        val: list[Sample],
        metadata: dict,
    ) -> dict:
        depths  = [s.ast_depth for s in all_samples]
        lengths = [s.token_length for s in all_samples]
        styles  = {}
        tasks   = {}
        for s in all_samples:
            styles[s.instruction_style] = styles.get(s.instruction_style, 0) + 1
            tasks[s.task_type] = tasks.get(s.task_type, 0) + 1

        # Unique n-gram ratio (bigrams over instructions)
        ngrams = self._ngram_diversity([s.instruction for s in all_samples], n=2)

        return {
            **metadata,
            "total_samples":   len(all_samples),
            "n_train":         len(train),
            "n_val":           len(val),
            "unique_programs": len({s.program for s in all_samples}),
            "ast_depth_min":   min(depths) if depths else 0,
            "ast_depth_max":   max(depths) if depths else 0,
            "ast_depth_avg":   round(sum(depths) / max(len(depths), 1), 2),
            "token_len_min":   min(lengths) if lengths else 0,
            "token_len_max":   max(lengths) if lengths else 0,
            "token_len_avg":   round(sum(lengths) / max(len(lengths), 1), 2),
            "instruction_style_counts": styles,
            "task_type_counts":         tasks,
            "unique_bigram_ratio":      ngrams,
        }

    def _ngram_diversity(self, texts: list[str], n: int = 2) -> float:
        """Ratio of unique n-grams to total n-grams across all instruction texts."""
        total, unique = 0, set()
        for text in texts:
            tokens = text.lower().split()
            grams = [tuple(tokens[i:i+n]) for i in range(len(tokens) - n + 1)]
            total += len(grams)
            unique.update(grams)
        if total == 0:
            return 1.0
        return round(len(unique) / total, 4)

    # ------------------------------------------------------------------
    # Dataset card
    # ------------------------------------------------------------------

    def _write_card(self, r: dict) -> Path:
        q = r.get("quality", {}) or {}
        lines = [
            f"# Dataset card - {r.get('language', r.get('dsl', 'DSL'))} synthetic fine-tuning set",
            "",
            f"Generated by GrammaForge (run `{r.get('run_id', '')}`, backend `{r.get('backend', '')}`)"
            " from a formal grammar, a semantic spec and seed programs only."
            " No proprietary production code was used.",
            "",
            "## Contents",
            f"- {r.get('total_samples', 0)} instruction-response pairs over {r.get('unique_programs', 0)} unique programs",
            f"- Train / val: {r.get('n_train', 0)} / {r.get('n_val', 0)} (split by program, no leakage)",
            f"- Task mix: {r.get('task_type_counts', {})}",
            "- Files: `dataset_chat.jsonl` (OpenAI messages), `dataset_alpaca.jsonl`, `train.jsonl`, `val.jsonl`",
            "",
            "## Verification (every program)",
            "- Parsed by the reference parser, checked by the semantic validator, token round-trip checked",
            "- Exact, structural and near-duplicates removed; seed programs are never copied verbatim",
            "",
            "## Coverage",
            f"- Grammar alternatives covered by accepted data: {r.get('coverage_pct', 0)}% of {r.get('n_alternatives', '?')}",
            f"- Alternatives with >= {r.get('coverage_min_hits', 1)} distinct examples: {r.get('coverage_sufficient_pct', 0)}%",
            "",
            "## Quality",
            f"- Instruction entity precision (names in instruction exist in response): {q.get('instruction_precision_pct', '?')}%",
            f"- Generate-instruction recall of program identifiers: {q.get('generate_instruction_recall_pct', '?')}%",
            f"- Distinct AST shapes: {q.get('distinct_ast_shapes', '?')}; mean pairwise token Jaccard: {q.get('mean_pairwise_jaccard', '?')}",
            f"- Seed idiom alignment: {r.get('seed_idiom_alignment_pct', '?')}%; seed-vocabulary share: {q.get('seed_vocab_share_pct', '?')}%",
            "",
        ]
        path = self._run_dir / "DATASET_CARD.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

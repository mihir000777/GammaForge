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
from dataclasses import dataclass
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


@dataclass
class ExportResult:
    chat_jsonl_path: Path
    alpaca_jsonl_path: Path
    train_path: Path
    val_path: Path
    n_train: int
    n_val: int
    report_path: Path


class Exporter:
    def __init__(self, run_dir: Path) -> None:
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
        random.shuffle(programs)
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

        return ExportResult(
            chat_jsonl_path=chat_path,
            alpaca_jsonl_path=alpaca_path,
            train_path=train_path,
            val_path=val_path,
            n_train=len(train_samples),
            n_val=len(val_samples),
            report_path=report_path,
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
                        {"role": "assistant", "content": s.program},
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
                    "output": s.program,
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

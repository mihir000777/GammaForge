"""
tests/test_export.py — Tests for Exporter (amendment #8: split by program)
"""
from pathlib import Path
import json
import pytest
from grammaforge.export import Exporter, Sample


def _make_samples(n_programs: int, instructions_per: int = 3) -> list[Sample]:
    samples = []
    for i in range(n_programs):
        prog = f"workflow wf_{i} {{ step s_{i} {{ action act_{i} ( ) ; }} }}"
        for j in range(instructions_per):
            samples.append(Sample(
                instruction=f"Instruction {i}-{j}",
                program=prog,
                rules_covered=["start", "workflow", "step_block"],
                ast_depth=3,
                token_length=10,
                task_type="generate",
                instruction_style=["terse", "verbose", "beginner"][j % 3],
                retries=0,
                checks={"parse": True, "semantic": True, "roundtrip": True, "unique": True},
                is_simulated=True,
            ))
    return samples


def test_export_creates_files(tmp_path):
    exporter = Exporter(tmp_path)
    samples = _make_samples(10)
    result = exporter.export(samples, metadata={"dsl": "test", "run_id": "x"})

    assert result.chat_jsonl_path.exists()
    assert result.alpaca_jsonl_path.exists()
    assert result.train_path.exists()
    assert result.val_path.exists()
    assert result.report_path.exists()


def test_export_chat_jsonl_format(tmp_path):
    exporter = Exporter(tmp_path)
    samples = _make_samples(5, 1)
    result = exporter.export(samples, metadata={"dsl": "test", "run_id": "x"})

    with result.chat_jsonl_path.open() as f:
        lines = [json.loads(l) for l in f if l.strip()]
    assert len(lines) == 5
    assert "messages" in lines[0]
    assert lines[0]["messages"][0]["role"] == "user"
    assert lines[0]["messages"][1]["role"] == "assistant"


def test_export_train_val_split_by_program(tmp_path):
    """Amendment #8: programs must not span both splits."""
    exporter = Exporter(tmp_path)
    samples = _make_samples(20, 3)  # 20 programs, 3 instructions each = 60 samples
    result = exporter.export(samples, metadata={"dsl": "test", "run_id": "x"})

    def programs_in(path: Path) -> set[str]:
        progs = set()
        with path.open() as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    progs.add(r["output"])
        return progs

    train_progs = programs_in(result.train_path)
    val_progs   = programs_in(result.val_path)
    overlap = train_progs & val_progs
    assert len(overlap) == 0, f"Programs leaked across splits: {overlap}"


def test_export_report_has_real_metrics(tmp_path):
    exporter = Exporter(tmp_path)
    samples = _make_samples(10)
    result = exporter.export(samples, metadata={"dsl": "test", "run_id": "x"})
    report = json.loads(result.report_path.read_text())
    assert report["total_samples"] == len(samples)
    assert report["unique_programs"] == 10
    assert "ast_depth_avg" in report
    assert "unique_bigram_ratio" in report

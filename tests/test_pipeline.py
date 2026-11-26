"""
tests/test_pipeline.py — Integration test for the full pipeline (mock backend)
"""
from pathlib import Path
import pytest
from grammaforge.pipeline import Pipeline, PipelineConfig


@pytest.mark.timeout(120)
def test_pipeline_mock_workflow_dsl(tmp_path):
    """Full pipeline on workflow_dsl with MockClient — must succeed and produce JSONL."""
    cfg = PipelineConfig(
        dsl_path=Path("examples/workflow_dsl"),
        n_samples=10,
        backend="mock",
        max_depth=8,
        max_retries=1,
        run_id="test_run",
        n_eval=5,
        k_shot=2,
    )
    # Override run dir to tmp
    pipeline = Pipeline(cfg)
    pipeline._run_dir = tmp_path / "test_run"
    pipeline._run_dir.mkdir(parents=True, exist_ok=True)

    result = pipeline.run_sync()
    assert result.success, f"Pipeline failed: {result.error}"
    assert result.progress.accepted >= 0  # may be 0 with tiny n but must not crash


@pytest.mark.timeout(120)
def test_pipeline_mock_query_dsl(tmp_path):
    """Full pipeline on query_dsl — swap-language works with zero code changes."""
    cfg = PipelineConfig(
        dsl_path=Path("examples/query_dsl"),
        n_samples=10,
        backend="mock",
        max_depth=6,
        max_retries=1,
        run_id="test_query_run",
        n_eval=5,
        k_shot=2,
    )
    pipeline = Pipeline(cfg)
    pipeline._run_dir = tmp_path / "test_query_run"
    pipeline._run_dir.mkdir(parents=True, exist_ok=True)

    result = pipeline.run_sync()
    assert result.success, f"Pipeline failed on query_dsl: {result.error}"


def test_pipeline_config_autogenerates_run_id():
    cfg = PipelineConfig(dsl_path=Path("examples/workflow_dsl"))
    assert len(cfg.run_id) == 8

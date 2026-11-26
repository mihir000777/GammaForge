"""
grammaforge/pipeline.py

Orchestrates all 6 stages end-to-end:
  1. Ingest  — load grammar, spec, seeds; verify seeds parse
  2. Sample  — coverage-guided derivation (N * 2 skeletons for headroom)
  3. Enrich  — LLM fills placeholders + generates instructions; retries on failure
  4. Verify  — parse + semantic + roundtrip + dedup; count rejections by cause
  5. Export  — JSONL files, train/val split (by program, amendment #8)
  6. Eval    — A vs B few-shot comparison using held-out val set

State lives in runs/<run_id>/ so the run is resumable.
Progress events are emitted to an asyncio.Queue for Streamlit polling.
"""
from __future__ import annotations

import asyncio
import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable

import lark
from lark.exceptions import LarkError

from grammaforge.core.grammar import GrammarLoader
from grammaforge.core.sampler import CoverageSampler
from grammaforge.core.coverage import CoverageTracker
from grammaforge.core.validators import SemanticValidator
from grammaforge.core.roundtrip import RoundTrip
from grammaforge.core.dedup import ASTDedup
from grammaforge.llm.base import LLMClient
from grammaforge.llm.enrich import Enricher, EnrichResult, INSTRUCTION_STYLES
from grammaforge.export import Exporter, Sample
from grammaforge.eval.harness import EvalHarness


# ---------------------------------------------------------------------------
# Config & Progress types
# ---------------------------------------------------------------------------

@dataclass
class PipelineConfig:
    dsl_path: Path
    n_samples: int = 200
    backend: str = "mock"              # mock | openai | ollama
    ollama_model: str = "llama3"
    max_depth: int = 12
    max_retries: int = 3
    run_id: str = ""
    n_eval: int = 20                   # number of held-out instructions for eval
    k_shot: int = 3                    # few-shot examples per eval prompt

    def __post_init__(self) -> None:
        if not self.run_id:
            self.run_id = uuid.uuid4().hex[:8]
        self.dsl_path = Path(self.dsl_path)


@dataclass
class PipelineProgress:
    stage: str = "idle"
    generated: int = 0
    accepted: int = 0
    rejected: int = 0
    retried: int = 0
    coverage_pct: float = 0.0
    rejection_reasons: dict[str, int] = field(default_factory=dict)
    seed_failures: list[str] = field(default_factory=list)
    elapsed_secs: float = 0.0


@dataclass
class PipelineResult:
    run_id: str
    run_dir: Path
    config: PipelineConfig
    progress: PipelineProgress
    coverage_report: dict
    export_result: dict
    eval_result: dict | None
    success: bool
    error: str = ""


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

class Pipeline:
    def __init__(
        self,
        config: PipelineConfig,
        progress_queue: asyncio.Queue | None = None,
        progress_callback: Callable[[PipelineProgress], None] | None = None,
    ) -> None:
        self._cfg = config
        self._q = progress_queue
        self._cb = progress_callback
        self._progress = PipelineProgress()
        self._t0 = time.time()

        # Set up run directory
        self._run_dir = Path("runs") / config.run_id
        self._run_dir.mkdir(parents=True, exist_ok=True)

        # Will be populated during ingest
        self._loader: GrammarLoader | None = None
        self._validator: SemanticValidator | None = None
        self._tracker: CoverageTracker | None = None
        self._client: LLMClient | None = None
        self._samples: list[Sample] = []
        self._rejected_records: list[dict] = []

    # ------------------------------------------------------------------
    # Public entry points
    # ------------------------------------------------------------------

    async def run(self) -> PipelineResult:
        try:
            self._emit("ingest")
            seeds = await self._stage_ingest()

            self._emit("sample")
            skeletons = await self._stage_sample(seeds)

            self._emit("enrich")
            enrich_results = await self._stage_enrich(skeletons, seeds)

            self._emit("verify")
            self._samples = await self._stage_verify(enrich_results)

            self._emit("export")
            export_result = await self._stage_export()

            self._emit("eval")
            eval_result = await self._stage_eval()

            self._emit("done")
            return self._make_result(export_result, eval_result, success=True)

        except Exception as exc:  # noqa: BLE001
            self._emit("error")
            return self._make_result({}, None, success=False, error=str(exc))

    def run_sync(self) -> PipelineResult:
        return asyncio.run(self.run())

    # ------------------------------------------------------------------
    # Stage 1 — Ingest
    # ------------------------------------------------------------------

    async def _stage_ingest(self) -> list[str]:
        cfg = self._cfg
        grammar_path = cfg.dsl_path / "grammar.lark"
        spec_path    = cfg.dsl_path / "spec.yaml"
        seeds_dir    = cfg.dsl_path / "seeds"

        self._loader    = GrammarLoader(grammar_path)
        self._validator = SemanticValidator(spec_path)
        self._tracker   = CoverageTracker(self._loader.alternatives())
        self._client    = self._make_client()

        # Verify seeds parse
        seeds: list[str] = []
        failures: list[str] = []
        for seed_file in sorted(seeds_dir.glob("*")):
            if seed_file.suffix in (".wf", ".qry", ".txt", ".dsl"):
                src = seed_file.read_text(encoding="utf-8").strip()
                try:
                    self._loader.parser().parse(src)
                    seeds.append(src)
                except LarkError as e:
                    failures.append(f"{seed_file.name}: {e}")

        self._progress.seed_failures = failures
        self._update()
        return seeds

    # ------------------------------------------------------------------
    # Stage 2 — Sample
    # ------------------------------------------------------------------

    async def _stage_sample(self, seeds: list[str]) -> list[str]:
        loader = self._loader
        tracker = self._tracker
        cfg = self._cfg

        declare_rules = self._validator.spec_declare_rules()
        use_rules = self._validator.spec_use_rules()
        value_ranges = self._validator.spec_value_ranges()

        sampler = CoverageSampler(
            loader,
            max_depth=cfg.max_depth,
            coverage_tracker=tracker,
            spec_declare_rules=declare_rules,
            spec_use_rules=use_rules,
            spec_value_ranges=value_ranges,
        )

        # Generate N*2 skeletons for headroom after rejection
        target = cfg.n_samples * 2
        skeletons = sampler.sample_batch(target)
        self._progress.generated = len(skeletons)
        self._progress.coverage_pct = tracker.coverage_pct()
        self._update()
        return skeletons

    # ------------------------------------------------------------------
    # Stage 3 — Enrich
    # ------------------------------------------------------------------

    async def _stage_enrich(
        self, skeletons: list[str], seeds: list[str]
    ) -> list[EnrichResult]:
        enricher = Enricher(
            client=self._client,
            validator=self._validator,
            parser=self._loader.parser(),
            max_retries=self._cfg.max_retries,
        )
        dsl_name = self._validator.dsl_name

        results: list[EnrichResult] = []

        # Enrich skeletons
        for i, skel in enumerate(skeletons):
            res = enricher.enrich_skeleton(skel, dsl_name)
            results.append(res)
            if res.retries > 0:
                self._progress.retried += 1
            # Yield control periodically
            if i % 10 == 0:
                await asyncio.sleep(0)
                self._update()

        # Also mutate a bounded number of seeds to increase coverage diversity
        seed_budget = min(len(seeds), max(1, self._cfg.n_samples // 5))
        for seed in seeds[:seed_budget]:
            res = enricher.mutate_seed(seed, dsl_name)
            results.append(res)

        return results

    # ------------------------------------------------------------------
    # Stage 4 — Verify
    # ------------------------------------------------------------------

    async def _stage_verify(self, results: list[EnrichResult]) -> list[Sample]:
        parser = self._loader.parser()
        validator = self._validator
        roundtrip = RoundTrip(parser)
        dedup = ASTDedup()

        accepted: list[Sample] = []
        reasons: dict[str, int] = {}
        self._rejected_records = []

        def _record_rejection(prog_text: str, category: str, error_msg: str, retries: int) -> None:
            self._progress.rejected += 1
            reasons[category] = reasons.get(category, 0) + 1
            self._rejected_records.append({
                "program": prog_text,
                "category": category,
                "error": error_msg,
                "retries": retries,
            })

        for res in results:
            if res.rejection_reason:
                cat = "syntax" if "ParseError" in res.rejection_reason else (
                    "semantic" if "SemanticError" in res.rejection_reason else "other"
                )
                _record_rejection(res.program, cat, res.rejection_reason, res.retries)
                continue

            program = res.program
            checks: dict[str, bool] = {}

            # Parse check
            try:
                tree = parser.parse(program)
                checks["parse"] = True
            except LarkError as e:
                checks["parse"] = False
                _record_rejection(program, "syntax", f"ParseError: {e}", res.retries)
                continue

            # Semantic check
            sem_errors = validator.validate(tree, program)
            checks["semantic"] = len(sem_errors) == 0
            if not checks["semantic"]:
                _record_rejection(program, "semantic", sem_errors[0], res.retries)
                continue

            # Round-trip check
            rt_ok, rt_err = roundtrip.check(program)
            checks["roundtrip"] = rt_ok
            if not rt_ok:
                _record_rejection(program, "roundtrip", rt_err, res.retries)
                continue

            # Dedup check
            is_dup, dup_reason = dedup.check(program, tree)
            checks["unique"] = not is_dup
            if is_dup:
                _record_rejection(program, dup_reason, dup_reason, res.retries)
                continue

            # Accepted!
            # Compute metadata
            ast_depth = self._tree_depth(tree)
            token_length = len(program.split())
            rules_hit = list(self._loader.reachable())

            for idx, instr in enumerate(res.instructions or [""]):
                style = INSTRUCTION_STYLES[idx] if idx < len(INSTRUCTION_STYLES) else res.instruction_style
                task = "bugfix" if style == "bugfix" else res.task_type
                sample = Sample(
                    instruction=instr,
                    program=program,
                    rules_covered=rules_hit,
                    ast_depth=ast_depth,
                    token_length=token_length,
                    task_type=task,
                    instruction_style=style,
                    retries=res.retries,
                    checks=checks,
                    is_simulated=res.is_simulated,
                )
                accepted.append(sample)
                self._progress.accepted += 1

                # Stop once we have enough
                if self._progress.accepted >= self._cfg.n_samples * 5:
                    break

            if self._progress.accepted >= self._cfg.n_samples * 5:
                break

        self._progress.rejection_reasons = reasons
        self._update()
        return accepted

    # ------------------------------------------------------------------
    # Stage 5 — Export
    # ------------------------------------------------------------------

    async def _stage_export(self) -> dict:
        exporter = Exporter(self._run_dir)
        result = exporter.export(
            self._samples,
            metadata={
                "dsl": self._cfg.dsl_path.name,
                "run_id": self._cfg.run_id,
                "backend": self._cfg.backend,
                "coverage_pct": self._tracker.coverage_pct(),
                "coverage_report": self._tracker.report(),
            },
        )
        # Save coverage tracker, rejected samples, and progress summary
        self._tracker.save(self._run_dir / "coverage.json")
        rejected_path = self._run_dir / "rejected.jsonl"
        with rejected_path.open("w", encoding="utf-8") as f:
            for rec in self._rejected_records:
                f.write(json.dumps(rec) + "\n")
        (self._run_dir / "progress.json").write_text(
            json.dumps(asdict(self._progress), indent=2), encoding="utf-8"
        )
        return {
            "chat_jsonl": str(result.chat_jsonl_path),
            "alpaca_jsonl": str(result.alpaca_jsonl_path),
            "train": str(result.train_path),
            "val": str(result.val_path),
            "n_train": result.n_train,
            "n_val": result.n_val,
            "report": str(result.report_path),
            "rejected_jsonl": str(rejected_path),
        }

    # ------------------------------------------------------------------
    # Stage 6 — Eval
    # ------------------------------------------------------------------

    async def _stage_eval(self) -> dict | None:
        if not self._samples:
            return None
        try:
            harness = EvalHarness(
                client=self._client,
                grammar_loader=self._loader,
                validator=self._validator,
                run_dir=self._run_dir,
            )
            result = harness.run(
                n_eval=self._cfg.n_eval,
                k_shot=self._cfg.k_shot,
            )
            return {
                "prompt_a_syntax_pct":   result.prompt_a_syntax_pct,
                "prompt_a_semantic_pct": result.prompt_a_semantic_pct,
                "prompt_b_syntax_pct":   result.prompt_b_syntax_pct,
                "prompt_b_semantic_pct": result.prompt_b_semantic_pct,
                "n_eval":                result.n_eval,
                "is_simulated":          result.is_simulated,
            }
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _make_client(self) -> LLMClient:
        backend = self._cfg.backend.lower()
        if backend == "mock":
            from grammaforge.llm.mock_client import MockClient
            return MockClient()
        elif backend == "openai":
            from grammaforge.llm.openai_client import OpenAIClient
            return OpenAIClient()
        elif backend == "ollama":
            from grammaforge.llm.ollama_client import OllamaClient
            return OllamaClient(model=self._cfg.ollama_model)
        else:
            from grammaforge.llm.mock_client import MockClient
            return MockClient()

    def _tree_depth(self, tree: lark.Tree, depth: int = 0) -> int:
        if not hasattr(tree, "children"):
            return depth
        if not tree.children:
            return depth
        return max(
            self._tree_depth(c, depth + 1) if isinstance(c, lark.Tree) else depth
            for c in tree.children
        )

    def _emit(self, stage: str) -> None:
        self._progress.stage = stage
        self._progress.elapsed_secs = time.time() - self._t0
        self._update()

    def _update(self) -> None:
        self._progress.elapsed_secs = time.time() - self._t0
        if self._q is not None:
            try:
                self._q.put_nowait(self._progress)
            except asyncio.QueueFull:
                pass
        if self._cb is not None:
            self._cb(self._progress)

    def _make_result(
        self, export_result: dict, eval_result: dict | None,
        success: bool, error: str = ""
    ) -> PipelineResult:
        return PipelineResult(
            run_id=self._cfg.run_id,
            run_dir=self._run_dir,
            config=self._cfg,
            progress=self._progress,
            coverage_report=self._tracker.report() if self._tracker else {},
            export_result=export_result,
            eval_result=eval_result,
            success=success,
            error=error,
        )

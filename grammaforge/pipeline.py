"""
grammaforge/pipeline.py

Orchestrates the end-to-end GrammaForge pipeline:

  1. Ingest  - load grammar + semantic spec + seeds; parse-check seeds; learn the
               seed lexicon (identifier idiom) and layout model from them
  2-4. Coverage rounds (repeated until the target is met AND every grammar
       alternative appears at least `min_hits` times in ACCEPTED data):
       Sample  - coverage-deficit-weighted derivation with seed vocabulary,
                 symbol-table awareness and required-child hints
       Enrich  - LLM backend rewrites / repairs (retry loop with parser feedback)
       Verify  - reference parser + semantic validator + round-trip + exact /
                 structural / near-duplicate removal (seeds pre-registered so
                 seed copies are rejected); accepted programs are laid out like
                 the seeds and their AST is matched back to grammar
                 alternatives for true accepted-data coverage
  5. Tasks + Export - each program becomes generate / explain / bugfix / complete
               pairs with AST-grounded instructions; JSONL (chat + alpaca),
               program-level train/val split, report with quality metrics
  6. Eval    - plain prompt vs few-shot prompt on held-out generate tasks

State lives in runs/<run_id>/.
"""
from __future__ import annotations

import asyncio
import json
import random
import re
import time
import uuid
from collections import Counter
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
from grammaforge.core.altmatch import AltMatcher, construct_features
from grammaforge.core.lexicon import SeedLexicon, LayoutModel, iter_tokens
from grammaforge.core.describe import Describer, Description
from grammaforge.core.tasks import TaskBuilder
from grammaforge.core import quality
from grammaforge.llm.base import LLMClient
from grammaforge.llm.enrich import Enricher, EnrichResult
from grammaforge.export import Exporter, Sample
from grammaforge.eval.harness import EvalHarness

SEED_SUFFIXES = (".wf", ".qry", ".cbl", ".sql", ".txt", ".dsl")


# ---------------------------------------------------------------------------
# Config & Progress types
# ---------------------------------------------------------------------------

@dataclass
class PipelineConfig:
    dsl_path: Path
    n_samples: int = 200               # target number of accepted (unique) programs
    backend: str = "mock"              # mock | openai | ollama
    ollama_model: str = "llama3"
    max_depth: int = 12
    max_retries: int = 3
    run_id: str = ""
    n_eval: int = 20                   # number of held-out instructions for eval
    k_shot: int = 3                    # few-shot examples per eval prompt
    min_hits: int = 3                  # each grammar alternative must appear >= this often
    max_rounds: int = 10               # sampling rounds budget
    paraphrase: bool = True            # LLM paraphrase of instructions (non-mock only)
    seed: int | None = None            # RNG seed for reproducible runs
    llm_workers: int = 3               # parallel LLM requests (Ollama / OpenAI backends)
    llm_repair_invalid: bool = True    # also ask the LLM to repair already-invalid candidates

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
    enriched_done: int = 0
    enriched_total: int = 0
    coverage_pct: float = 0.0
    rejection_reasons: dict[str, int] = field(default_factory=dict)
    seed_failures: list[str] = field(default_factory=list)
    elapsed_secs: float = 0.0
    round: int = 0
    coverage_sufficient_pct: float = 0.0
    samples: int = 0
    llm_kept: int = 0          # LLM rewrites that passed verification and were kept
    llm_fallback: int = 0      # LLM rewrites rejected; the verified original was kept instead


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
        self._rng = random.Random(config.seed)
        if config.seed is not None:
            random.seed(config.seed)

        self._run_dir = Path("runs") / config.run_id
        self._run_dir.mkdir(parents=True, exist_ok=True)

        self._loader: GrammarLoader | None = None
        self._validator: SemanticValidator | None = None
        self._tracker: CoverageTracker | None = None
        self._client: LLMClient | None = None
        self._samples: list[Sample] = []
        self._rejected_records: list[dict] = []
        self._seed_idioms: set[tuple[str, str]] = set()
        self._matched_seed_idioms: set[tuple[str, str]] = set()
        self._seed_texts: list[str] = []
        self._seed_trees: list[lark.Tree] = []
        self._programs: list[dict] = []      # accepted program records
        self._reasons: Counter = Counter()

    # ------------------------------------------------------------------
    # Public entry points
    # ------------------------------------------------------------------

    async def run(self) -> PipelineResult:
        try:
            self._emit("ingest")
            seeds = await self._stage_ingest()

            await self._coverage_rounds(seeds)

            self._emit("export")
            export_result = await self._stage_export()

            self._emit("eval")
            eval_result = await self._stage_eval()

            self._emit("done")
            return self._make_result(export_result, eval_result, success=True)

        except Exception as exc:  # noqa: BLE001
            self._emit("error")
            return self._make_result({}, None, success=False, error=f"{type(exc).__name__}: {exc}")

    def run_sync(self) -> PipelineResult:
        return asyncio.run(self.run())

    # ------------------------------------------------------------------
    # Stage 1 - Ingest
    # ------------------------------------------------------------------

    async def _stage_ingest(self) -> list[str]:
        cfg = self._cfg
        self._loader = GrammarLoader(cfg.dsl_path / "grammar.lark")
        self._validator = SemanticValidator(cfg.dsl_path / "spec.yaml")
        self._tracker = CoverageTracker(self._loader.alternatives())
        self._attempt_tracker = CoverageTracker(self._loader.alternatives())
        self._features = construct_features(self._loader)
        self._ctracker = CoverageTracker(sorted({f for fs in self._features.values() for f in fs}))
        self._client = self._make_client()
        self._matcher = AltMatcher(self._loader)
        literals = self._loader.terminal_literals()

        seeds: list[str] = []
        failures: list[str] = []
        for seed_file in sorted((cfg.dsl_path / "seeds").glob("*")):
            if seed_file.suffix not in SEED_SUFFIXES:
                continue
            src = seed_file.read_text(encoding="utf-8").strip()
            try:
                tree = self._loader.parser().parse(src)
            except LarkError as e:
                failures.append(f"{seed_file.name}: {str(e).splitlines()[0]}")
                continue
            sem = self._validator.validate(tree, src)
            if sem:
                failures.append(f"{seed_file.name}: {sem[0]}")
                continue
            seeds.append(src)
            self._seed_trees.append(tree)
            self._seed_idioms.update(self._extract_idioms(tree))

        if not seeds:
            raise ValueError("No seed program parses and validates against the grammar/spec.")

        self._seed_texts = seeds
        self._lexicon = SeedLexicon(self._seed_trees, literals)
        self._layout = LayoutModel(seeds, self._seed_trees, literals)
        self._describer = Describer(self._validator.spec, literals)
        self._task_builder = TaskBuilder(
            self._describer, self._validator, self._loader.parser(), self._layout,
            literals, rng=self._rng,
            paraphraser=self._paraphrase if (cfg.paraphrase and not self._is_mock()) else None,
        )
        self._dedup = ASTDedup()
        for src, tree in zip(seeds, self._seed_trees):
            self._dedup.register(src, tree)   # never ship verbatim seeds

        # Learned PCFG prior: how often the seeds use each alternative of each rule
        # (add-alpha smoothed so unseen alternatives stay reachable for coverage).
        seed_counts: Counter = Counter()
        for tree in self._seed_trees:
            seed_counts.update(self._matcher.alts_in_tree(tree))
        self._alt_prior: dict[str, float] = {}
        alpha = 0.5
        for rule, alts in self._loader.rule_map().items():
            keys = [f"{rule}:{i}" for i in range(len(alts))]
            total = sum(seed_counts[k] for k in keys)
            if total == 0:
                continue
            denom = total + alpha * len(keys)
            for k in keys:
                self._alt_prior[k] = (seed_counts[k] + alpha) / denom
        self._seed_alt_counts = dict(seed_counts)

        # Parent-annotated prior: P(alt | parent rule), e.g. a JOIN condition in the
        # seeds is always an equality even though WHERE conditions vary.
        ctx_counts: Counter = Counter()
        rep_lists: dict[tuple[str, str], list[int]] = {}
        for tree in self._seed_trees:
            for node in tree.iter_subtrees():
                kids = Counter()
                for ch in node.children:
                    if isinstance(ch, lark.Tree):
                        kids[str(ch.data)] += 1
                        key = self._matcher.match_node(ch)
                        if key:
                            ctx_counts[(str(node.data), key)] += 1
                for item, n in kids.items():
                    rep_lists.setdefault((str(node.data), item), []).append(n)
        self._ctx_prior: dict[tuple[str, str], float] = {}
        rule_alts = {r: [f"{r}:{i}" for i in range(len(a))] for r, a in self._loader.rule_map().items()}
        parents = {p for p, _ in ctx_counts}
        for parent in parents:
            for rule, keys in rule_alts.items():
                total = sum(ctx_counts[(parent, k)] for k in keys)
                if total == 0:
                    continue
                denom = total + alpha * len(keys)
                for k in keys:
                    self._ctx_prior[(parent, k)] = (ctx_counts[(parent, k)] + alpha) / denom
        self._rep_mean = {k: sum(v) / len(v) for k, v in rep_lists.items()}

        # Realism window: generated programs should be seed-sized, not degenerate
        lens = [len(s.split()) for s in seeds]
        self._len_lo = max(3, int(min(lens) * 0.5))
        self._len_hi = max(lens) * 2 + 10
        self._roundtrip = RoundTrip(self._loader.parser())

        self._progress.seed_failures = failures
        self._update()
        return seeds

    # ------------------------------------------------------------------
    # Stages 2-4 - coverage-driven rounds of sample -> enrich -> verify
    # ------------------------------------------------------------------

    async def _coverage_rounds(self, seeds: list[str]) -> None:
        cfg = self._cfg
        v = self._validator
        sampler = CoverageSampler(
            self._loader,
            max_depth=cfg.max_depth,
            coverage_tracker=self._tracker,
            spec_declare_rules=v.spec_declare_rules(),
            spec_use_rules=v.spec_use_rules(),
            spec_value_ranges=v.spec_value_ranges(),
            lexicon=self._lexicon,
            spec_unique_rules=v.spec_unique_rules(),
            spec_required_children=v.spec_required_children(),
            spec_reference_rules=v.spec_reference_rules(),
            spec_forbidden_patterns=v.spec_forbidden_patterns(),
            spec_operand_types=v.spec_operand_types(),
            record_hits=False,          # coverage is counted on ACCEPTED programs only
            min_hits=cfg.min_hits,
            alt_prior=self._alt_prior,
            attempt_tracker=self._attempt_tracker,
            boost_fn=self._deficit,
            ctx_prior=self._ctx_prior,
            rep_mean=self._rep_mean,
        )
        self._sampler = sampler
        enricher = Enricher(
            client=self._client,
            validator=v,
            parser=self._loader.parser(),
            max_retries=cfg.max_retries,
            with_instructions=False,
        )
        # show the LLM one short real seed as a syntax reference
        enricher.style_example = min(seeds, key=len) if seeds else ""
        enricher.skip_invalid = not cfg.llm_repair_invalid
        seed_shapes = {self._dedup._structural_hash(t) for t in self._seed_trees}
        seed_texts = {" ".join(s.split()) for s in seeds}
        enricher.is_copy = lambda prog, tree: (" ".join(prog.split()) in seed_texts
                                               or self._dedup._structural_hash(tree) in seed_shapes)
        dsl_name = v.dsl_name
        target = cfg.n_samples
        hard_cap = max(target * 3, target + 30)
        stalled = 0
        llm = not self._is_mock()
        self._llm_errors_in_a_row = 0

        for rnd in range(cfg.max_rounds):
            sampler.suppressed = set(self._infeasible())
            need = target - len(self._programs)
            under = self._under_covered()
            if need <= 0 and not under:
                break
            if len(self._programs) >= hard_cap or stalled >= 2:
                break
            self._progress.round = rnd + 1
            if llm:   # LLM calls are expensive: smaller rounds, results stream in
                # invalid candidates are filtered before any LLM call, so sample generously
                batch = max(6, need * 3 + 2) if need > 0 else max(6, min(target, 2 * len(under)))
            else:
                batch = max(10, need * 2) if need > 0 else max(10, min(target, 3 * len(under)))

            self._emit("sample")
            skeletons = sampler.sample_batch(batch)
            self._progress.generated += len(skeletons)
            self._progress.enriched_total += len(skeletons)
            before_under = len(under)

            # Generate and verify in one stream: every candidate is verified as soon as
            # it is ready, so accepted counts and coverage climb live.
            self._emit("generate")
            jobs = [(enricher.enrich_skeleton, (s, dsl_name)) for s in skeletons]
            if rnd == 0 and llm:   # LLM backends also write creative seed variants
                jobs += [(enricher.mutate_seed, (s, dsl_name)) for s in seeds[: max(1, min(len(seeds), target // 5))]]
                self._progress.enriched_total += len(jobs) - len(skeletons)
            stream = self._run_enrich(jobs, workers=cfg.llm_workers if llm else 1)
            try:
                async for res in stream:
                    self._track_llm(res, llm)
                    self._verify_one(res)
                    self._update()
                    if len(self._programs) >= hard_cap:
                        break
            finally:
                await stream.aclose()   # stops queued LLM requests on break / cancel

            if need <= 0 and len(self._under_covered()) >= before_under:
                stalled += 1   # top-up round made no progress
            else:
                stalled = 0

    async def _run_enrich(self, jobs, workers: int):
        """Yield EnrichResults as they complete. LLM backends run `workers` requests in
        parallel (Ollama serves concurrent requests); the offline engine runs inline."""
        if workers <= 1:
            for fn, args in jobs:
                yield fn(*args)
                await asyncio.sleep(0)
            return
        from concurrent.futures import ThreadPoolExecutor
        loop = asyncio.get_running_loop()
        pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="gf-llm")
        try:
            futs = [loop.run_in_executor(pool, fn, *args) for fn, args in jobs]
            for fut in asyncio.as_completed(futs):
                yield await fut
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def _track_llm(self, res: EnrichResult, llm: bool) -> None:
        self._progress.enriched_done += 1
        if res.retries > 0:
            self._progress.retried += 1
        if not llm:
            return
        if res.llm_error:
            self._llm_errors_in_a_row += 1
            if self._llm_errors_in_a_row >= 4:
                raise RuntimeError(f"The LLM backend stopped responding ({res.llm_error[:160]})")
        else:
            self._llm_errors_in_a_row = 0
        if res.rejection_reason is None:
            if res.source == "llm":
                self._progress.llm_kept += 1
            else:
                self._progress.llm_fallback += 1

    def _under_covered(self) -> list[str]:
        """Feasible constructs that still have fewer than min_hits accepted examples."""
        k = self._cfg.min_hits
        bad = set(self._infeasible_constructs())
        return [c for c, n in self._ctracker.report().items() if n < k and c not in bad]

    def _infeasible_constructs(self) -> list[str]:
        """Constructs that only occur in alternatives the semantic spec rules out."""
        bad_alts = set(self._infeasible())
        by_feat: dict[str, list[str]] = {}
        for alt, feats in self._features.items():
            for ft in feats:
                by_feat.setdefault(ft, []).append(alt)
        return sorted(ft for ft, alts in by_feat.items() if all(a in bad_alts for a in alts))

    def _deficit(self, alt_key: str) -> float:
        k = self._cfg.min_hits
        best = 0.0
        for ft in self._features.get(alt_key, []):
            best = max(best, max(0, k - self._ctracker.hit_count(ft)) / k)
        return best

    def _infeasible(self) -> list[str]:
        """Alternatives the sampler tried many times that NEVER survived verification:
        the semantic spec forbids them (e.g. a workflow with no steps)."""
        acc = self._tracker.report()
        return [a for a, n in self._attempt_tracker.report().items()
                if n >= 25 and acc.get(a, 0) == 0]

    def _reject(self, program: str, category: str, error: str, retries: int) -> None:
        self._progress.rejected += 1
        self._reasons[category] += 1
        self._progress.rejection_reasons = dict(self._reasons)
        self._rejected_records.append(
            {"program": program, "category": category, "error": error, "retries": retries}
        )

    def _verify_one(self, res: EnrichResult) -> None:
        parser = self._loader.parser()
        if res.rejection_reason:
            cat = "syntax" if "ParseError" in res.rejection_reason else (
                "semantic" if "SemanticError" in res.rejection_reason else "other")
            self._reject(res.program, cat, res.rejection_reason, res.retries)
            return

        program = res.program
        try:
            tree = parser.parse(program)
        except LarkError as e:
            self._reject(program, "syntax", f"ParseError: {e}", res.retries)
            return
        sem = self._validator.validate(tree, program)
        if sem:
            self._reject(program, "semantic", sem[0], res.retries)
            return

        # Lay the program out like the seeds; keep only if tokens are unchanged
        formatted = self._layout.format(program, tree)
        if formatted != program:
            try:
                ftree = parser.parse(formatted)
                if [str(t) for t, _ in iter_tokens(ftree)] == [str(t) for t, _ in iter_tokens(tree)]:
                    program, tree = formatted, ftree
            except LarkError:
                pass

        n_tok = len(program.split())
        if not (self._len_lo <= n_tok <= self._len_hi):
            self._reject(program, "unrealistic_size",
                         f"{n_tok} tokens outside seed-calibrated window [{self._len_lo}, {self._len_hi}]",
                         res.retries)
            return

        rt_ok, rt_err = self._roundtrip.check(program)
        if not rt_ok:
            self._reject(program, "roundtrip", rt_err, res.retries)
            return
        is_dup, why = self._dedup.check(program, tree)
        if is_dup:
            self._reject(program, why, why, res.retries)
            return

        # Accepted: credit grammar alternatives actually present in this program
        for alt, n in self._matcher.alts_in_tree(tree).items():
            for _ in range(n):
                self._tracker.record_hit(alt)
                for ft in self._features.get(alt, []):
                    self._ctracker.record_hit(ft)
        self._matched_seed_idioms.update(self._extract_idioms(tree) & self._seed_idioms)

        tasks, desc = self._task_builder.build(program, tree)
        checks = {"parse": True, "semantic": True, "roundtrip": True, "unique": True}
        ast_depth = self._tree_depth(tree)
        rules_hit = sorted({str(n.data) for n in tree.iter_subtrees()})
        entities = desc.entities
        kept = 0
        for t in tasks:
            # The quoted compiler error in bugfix prompts is tool output, not a claim
            claim = t.instruction.replace(t.extra.get("error", "\0"), "")
            prec, rec = quality.faithfulness(claim, program, entities)
            if t.style == "llm_paraphrase" and prec < 1.0:
                self._reasons["unfaithful_paraphrase"] += 1
                continue
            self._samples.append(Sample(
                instruction=t.instruction,
                program=program,
                response=t.response,
                rules_covered=rules_hit,
                ast_depth=ast_depth,
                token_length=len(program.split()),
                task_type=t.task_type,
                instruction_style=t.style,
                retries=res.retries,
                checks=checks,
                is_simulated=res.is_simulated,
                extra={**t.extra, "faithfulness_precision": round(prec, 3),
                       "faithfulness_recall": round(rec, 3)},
            ))
            kept += 1
        self._programs.append({"program": program, "entities": entities, "tree": tree})
        self._progress.accepted = len(self._programs)
        self._progress.samples = len(self._samples)
        self._progress.coverage_pct = self._ctracker.coverage_pct()
        self._progress.coverage_sufficient_pct = self._sufficient_pct()

    def _sufficient_pct(self) -> float:
        """% of semantically-feasible constructs with >= min_hits accepted examples."""
        bad = set(self._infeasible_constructs())
        rep = {a: n for a, n in self._ctracker.report().items() if a not in bad}
        if not rep:
            return 100.0
        return round(sum(1 for n in rep.values() if n >= self._cfg.min_hits) / len(rep) * 100, 2)

    # ------------------------------------------------------------------
    # LLM paraphrase (non-mock backends): accepted only if faithful
    # ------------------------------------------------------------------

    def _paraphrase(self, desc: Description, program: str) -> str | None:
        prompt = (
            f"Rewrite the following request as a natural instruction a developer might type. "
            f"Keep every name and value that appears in backticks or quotes EXACTLY as written, "
            f"do not add any new names, and do not include code.\n\n"
            f"Request: Write a {self._describer.display_name} {desc.summary}.\n\n"
            f"Instruction:"
        )
        try:
            out = self._client.generate(prompt, max_tokens=200).strip()
        except Exception:  # noqa: BLE001
            return None
        out = re.sub(r"^(instruction:)\s*", "", out, flags=re.I).strip().strip('"')
        return out if 10 <= len(out) <= 1200 and "```" not in out else None

    # ------------------------------------------------------------------
    # Stage 5 - Export
    # ------------------------------------------------------------------

    def _quality_report(self) -> dict:
        samples = self._samples
        programs = [p["program"] for p in self._programs]
        by_task: dict[str, list[Sample]] = {}
        for s in samples:
            by_task.setdefault(s.task_type, []).append(s)

        def avg(xs: list[float]) -> float:
            return round(sum(xs) / len(xs) * 100, 1) if xs else 100.0

        gen = by_task.get("generate", [])
        seed_vocab: set[str] = set()
        seed_parts: set[str] = set()
        literals = self._loader.terminal_literals()
        for tree in self._seed_trees:
            for tok, _ in iter_tokens(tree):
                if literals.get(tok.type) is None:
                    seed_vocab.add(str(tok))
                    seed_parts.update(p.lower() for p in re.split(r"[_\-]+", str(tok)) if p)
        shapes = {self._dedup._structural_hash(p["tree"]) for p in self._programs}
        return {
            "instruction_precision_pct": avg([s.extra.get("faithfulness_precision", 1.0) for s in samples]),
            "generate_instruction_recall_pct": avg([s.extra.get("faithfulness_recall", 1.0) for s in gen]),
            "distinct_1_programs": quality.distinct_n(programs, 1),
            "distinct_3_programs": quality.distinct_n(programs, 3),
            "distinct_2_instructions": quality.distinct_n([s.instruction for s in samples], 2),
            "mean_pairwise_jaccard": quality.mean_pairwise_jaccard(programs),
            "distinct_ast_shapes": len(shapes),
            "seed_vocab_share_pct": quality.seed_vocab_share(
                [p["entities"] for p in self._programs], seed_vocab, seed_parts),
            "bugfix_kinds": dict(Counter(s.extra.get("bug_kind") for s in by_task.get("bugfix", []))),
        }

    async def _stage_export(self) -> dict:
        exporter = Exporter(self._run_dir, seed=self._cfg.seed)
        idiom_pct = (
            round(len(self._matched_seed_idioms) / len(self._seed_idioms) * 100.0, 1)
            if self._seed_idioms else 100.0
        )
        under = self._under_covered()
        result = exporter.export(
            self._samples,
            metadata={
                "dsl": self._cfg.dsl_path.name,
                "language": self._describer.display_name,
                "run_id": self._cfg.run_id,
                "backend": self._cfg.backend,
                "coverage_basis": "accepted programs (AST matched back to the grammar)",
                "coverage_pct": self._ctracker.coverage_pct(),
                "coverage_min_hits": self._cfg.min_hits,
                "coverage_sufficient_pct": self._sufficient_pct(),
                "n_constructs": self._ctracker.total_count(),
                "construct_report": self._ctracker.report(),
                "under_covered_constructs": under,
                "infeasible_constructs": self._infeasible_constructs(),
                "alternative_coverage_pct": self._tracker.coverage_pct(),
                "infeasible_alternatives": self._infeasible(),
                "seed_alternative_counts": self._seed_alt_counts,
                "realism_window_tokens": [self._len_lo, self._len_hi],
                "n_alternatives": self._tracker.total_count(),
                "coverage_report": self._tracker.report(),
                "seed_idiom_alignment_pct": idiom_pct,
                "seeds_used": len(self._seed_texts),
                "seed_failures": self._progress.seed_failures,
                "skeletons_generated": self._progress.generated,
                "programs_accepted": len(self._programs),
                "programs_rejected": self._progress.rejected,
                "acceptance_rate_pct": round(
                    len(self._programs) / max(1, len(self._programs) + self._progress.rejected) * 100, 1),
                "rejection_reasons": dict(self._reasons),
                "rounds": self._progress.round,
                "quality": self._quality_report(),
            },
        )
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
            "dataset_card": str(result.card_path) if result.card_path else "",
        }

    # ------------------------------------------------------------------
    # Stage 6 - Eval
    # ------------------------------------------------------------------

    async def _stage_eval(self) -> dict | None:
        if not self._samples:
            return None
        try:
            import os
            from grammaforge.llm.ollama_client import OllamaClient

            eval_client = self._client
            eval_n = self._cfg.n_eval
            if (self._is_mock() and not os.environ.get("PYTEST_CURRENT_TEST")
                    and os.environ.get("GRAMMAFORGE_EVAL_OLLAMA", "1") != "0"
                    and OllamaClient.is_available()):
                installed = OllamaClient.list_models()
                if installed:
                    chosen_model = (
                        self._cfg.ollama_model if self._cfg.ollama_model in installed else installed[0]
                    )
                    eval_client = OllamaClient(model=chosen_model)
                    eval_n = min(eval_n, 4)

            harness = EvalHarness(
                client=eval_client,
                grammar_loader=self._loader,
                validator=self._validator,
                run_dir=self._run_dir,
            )
            result = harness.run(n_eval=eval_n, k_shot=self._cfg.k_shot)
            return {
                "prompt_a_syntax_pct":   result.prompt_a_syntax_pct,
                "prompt_a_semantic_pct": result.prompt_a_semantic_pct,
                "prompt_b_syntax_pct":   result.prompt_b_syntax_pct,
                "prompt_b_semantic_pct": result.prompt_b_semantic_pct,
                "n_eval":                result.n_eval,
                "is_simulated":          result.is_simulated,
                "eval_model":            eval_client.name(),
            }
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _is_mock(self) -> bool:
        return self._cfg.backend.lower() not in ("openai", "ollama")

    def _make_client(self) -> LLMClient:
        backend = self._cfg.backend.lower()
        if backend == "openai":
            from grammaforge.llm.openai_client import OpenAIClient
            return OpenAIClient()
        if backend == "ollama":
            from grammaforge.llm.ollama_client import OllamaClient
            return OllamaClient(model=self._cfg.ollama_model)
        from grammaforge.llm.mock_client import MockClient
        return MockClient()

    @staticmethod
    def _extract_idioms(tree: lark.Tree) -> set[tuple[str, str]]:
        """Extract parent->child AST rule pairs representing structural idioms."""
        idioms: set[tuple[str, str]] = set()
        for node in tree.iter_subtrees():
            for child in node.children:
                if isinstance(child, lark.Tree):
                    idioms.add((str(node.data), str(child.data)))
        return idioms

    def _tree_depth(self, tree: lark.Tree, depth: int = 0) -> int:
        if not getattr(tree, "children", None):
            return depth
        return max(
            self._tree_depth(c, depth + 1) if isinstance(c, lark.Tree) else depth
            for c in tree.children
        )

    def _emit(self, stage: str) -> None:
        self._progress.stage = stage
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

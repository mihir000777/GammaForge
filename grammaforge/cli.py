"""
grammaforge/cli.py  — Windows-friendly CLI runner (amendment #10).

Usage:
  python -m grammaforge.cli --dsl examples/workflow_dsl --n 200 --backend mock
  python -m grammaforge.cli --dsl examples/query_dsl --n 100 --backend ollama --model llama3
  python -m grammaforge.cli --dsl examples/workflow_dsl --n 50 --backend openai
      (requires OPENAI_API_KEY and OPENAI_MODEL env vars)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich import print as rprint


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="grammaforge",
        description="GrammaForge — Grammar-guided synthetic data engine",
    )
    parser.add_argument("--dsl",     required=True,  help="Path to DSL folder (grammar.lark + spec.yaml + seeds/)")
    parser.add_argument("--n",       type=int, default=200, help="Target number of accepted samples")
    parser.add_argument("--backend", default="mock", choices=["mock", "openai", "ollama"], help="LLM backend")
    parser.add_argument("--model",   default="",    help="Ollama model name (or use OLLAMA_MODEL env var)")
    parser.add_argument("--depth",   type=int, default=12, help="Max derivation depth")
    parser.add_argument("--retries", type=int, default=3,  help="Max LLM retries per sample")
    parser.add_argument("--run-id",  default="",    help="Resume a previous run by ID")
    parser.add_argument("--eval-n",  type=int, default=20, help="Number of eval instructions")
    parser.add_argument("--k-shot",  type=int, default=3,  help="Few-shot examples for eval")
    parser.add_argument("--min-hits", type=int, default=3, help="Min accepted examples per grammar construct")
    parser.add_argument("--rounds",  type=int, default=10, help="Max coverage rounds")
    parser.add_argument("--seed",    type=int, default=None, help="RNG seed for a reproducible run")
    args = parser.parse_args()

    dsl = Path(args.dsl)
    if not dsl.is_dir():
        parser.error(f"--dsl: {dsl} is not a folder")
    missing = [n for n in ("grammar.lark", "spec.yaml") if not (dsl / n).is_file()]
    if not (dsl / "seeds").is_dir():
        missing.append("seeds/")
    if missing:
        parser.error(f"--dsl: {dsl} is missing {', '.join(missing)}")

    console = Console()
    console.rule("[bold cyan]GrammaForge[/bold cyan]")
    console.print(f"  DSL path : [green]{args.dsl}[/green]")
    console.print(f"  Samples  : [green]{args.n}[/green]")
    console.print(f"  Backend  : [yellow]{args.backend}[/yellow]")
    if args.backend == "mock":
        console.print("  [dim]⚠  MockClient active — results labeled SIMULATED[/dim]")
    if args.backend == "openai":
        import os
        if not os.environ.get("OPENAI_API_KEY"):
            console.print("[red]ERROR: OPENAI_API_KEY not set[/red]")
            sys.exit(1)
        if not os.environ.get("OPENAI_MODEL"):
            console.print("[red]ERROR: OPENAI_MODEL not set (amendment #10: no hardcoded default)[/red]")
            sys.exit(1)
    console.print()

    # Import here so CLI import doesn't pull in heavy deps at module level
    from grammaforge.pipeline import Pipeline, PipelineConfig

    cfg = PipelineConfig(
        dsl_path=Path(args.dsl),
        n_samples=args.n,
        backend=args.backend,
        ollama_model=args.model or "llama3",
        max_depth=args.depth,
        max_retries=args.retries,
        run_id=args.run_id,
        n_eval=args.eval_n,
        k_shot=args.k_shot,
        min_hits=args.min_hits,
        max_rounds=args.rounds,
        seed=args.seed,
    )

    last_progress = {}

    def on_progress(p) -> None:
        last_progress.update({
            "stage":        p.stage,
            "generated":    p.generated,
            "accepted":     p.accepted,
            "rejected":     p.rejected,
            "retried":      p.retried,
            "coverage_pct": p.coverage_pct,
        })

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.fields[info]}"),
        console=console,
        transient=True,
    ) as prog:
        task = prog.add_task("Running pipeline...", total=6, info="")

        pipeline = Pipeline(cfg, progress_callback=on_progress)
        result = pipeline.run_sync()

        prog.update(task, completed=6, info="Done")

    # Print results
    console.rule("[bold green]Results[/bold green]")
    if not result.success:
        console.print(f"[red]Pipeline failed: {result.error}[/red]")
        sys.exit(1)

    t = Table(show_header=True, header_style="bold magenta")
    t.add_column("Metric",  style="cyan")
    t.add_column("Value",   style="green")

    p = result.progress
    t.add_row("Run ID",          result.run_id)
    t.add_row("Generated",       str(p.generated))
    t.add_row("Accepted",        str(p.accepted))
    t.add_row("Rejected",        str(p.rejected))
    t.add_row("Retried",         str(p.retried))
    report = {}
    try:
        report = json.loads(Path(result.export_result["report"]).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    q = report.get("quality", {})
    t.add_row("Training pairs",  str(report.get("total_samples", "?")))
    t.add_row("Task mix",        str(report.get("task_type_counts", {})))
    t.add_row("Construct coverage", f"{p.coverage_pct:.1f}% of {report.get('n_constructs', '?')}")
    t.add_row(f"Constructs >= {cfg.min_hits} hits", f"{report.get('coverage_sufficient_pct', 0):.1f}%")
    t.add_row("Instruction precision", f"{q.get('instruction_precision_pct', '?')}%")
    t.add_row("Generate-instr. recall", f"{q.get('generate_instruction_recall_pct', '?')}%")
    t.add_row("Mean pairwise Jaccard", str(q.get("mean_pairwise_jaccard", "?")))
    t.add_row("Seed vocab share", f"{q.get('seed_vocab_share_pct', '?')}%")
    t.add_row("N train",         str(result.export_result.get("n_train", "?")))
    t.add_row("N val",           str(result.export_result.get("n_val", "?")))
    console.print(t)

    if p.rejection_reasons:
        console.print("\n[bold]Rejection breakdown:[/bold]")
        for reason, count in sorted(p.rejection_reasons.items(), key=lambda x: -x[1]):
            console.print(f"  {reason}: {count}")

    if result.eval_result:
        er = result.eval_result
        label = " [dim](SIMULATED)[/dim]" if er.get("is_simulated") else ""
        console.print(f"\n[bold]Eval{label}:[/bold]")
        console.print(f"  Prompt A — syntax: {er.get('prompt_a_syntax_pct', '?')}%  semantic: {er.get('prompt_a_semantic_pct', '?')}%")
        console.print(f"  Prompt B — syntax: {er.get('prompt_b_syntax_pct', '?')}%  semantic: {er.get('prompt_b_semantic_pct', '?')}%")

    console.print(f"\n[dim]Run dir: {result.run_dir}[/dim]")
    console.print("[bold cyan]Done![/bold cyan]")


if __name__ == "__main__":
    main()

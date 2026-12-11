"""
scripts/build_site.py

Bakes REAL pipeline output into the static showcase site (site/data.js).

    python scripts/build_site.py            # reuse runs/demo_* if present
    python scripts/build_site.py --fresh    # regenerate the demo runs first

Every number and sample on the site comes from runs/demo_<dsl>/ produced by
the pipeline with a fixed seed, so the page is reproducible.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DSLS = ["cobol_dsl", "sql_dsl", "workflow_dsl", "query_dsl"]
N = 60
SEED = 42


def run_demo(dsl: str) -> None:
    from grammaforge.pipeline import Pipeline, PipelineConfig
    os.environ.setdefault("GRAMMAFORGE_EVAL_OLLAMA", "0")
    cfg = PipelineConfig(dsl_path=ROOT / "examples" / dsl, n_samples=N, backend="mock",
                         run_id=f"demo_{dsl}", seed=SEED, n_eval=10)
    res = Pipeline(cfg).run_sync()
    if not res.success:
        raise SystemExit(f"{dsl}: {res.error}")


def pick_samples(recs: list[dict], rng: random.Random) -> list[dict]:
    out = []
    for task, k in (("generate", 4), ("explain", 2), ("bugfix", 3), ("complete", 2)):
        pool = [r for r in recs if r["metadata"]["task_type"] == task]
        # prefer readable, mid-sized examples
        pool.sort(key=lambda r: abs(len(r["output"]) + len(r["instruction"]) - 520))
        for r in rng.sample(pool[: max(k, 15)], min(k, len(pool))):
            m = r["metadata"]
            out.append({
                "task": task,
                "style": m.get("instruction_style"),
                "instruction": r["instruction"],
                "response": r["output"],
                "checks": m.get("checks", {}),
                "precision": m.get("faithfulness_precision"),
                "recall": m.get("faithfulness_recall"),
                "bug_kind": m.get("bug_kind"),
                "error": m.get("error"),
                "ast_depth": m.get("ast_depth"),
            })
    return out


def grammar_graph(dsl: str, constructs: dict) -> dict:
    """The real rule graph of a grammar, with accepted-example counts per rule."""
    from grammaforge.core.grammar import GrammarLoader
    g = GrammarLoader(ROOT / "examples" / dsl / "grammar.lark")
    graph = g.rule_graph()
    depth = {"start": 0}
    queue = ["start"]
    while queue:  # BFS depth from the start rule, used for the 3D layering
        r = queue.pop(0)
        for c in graph.get(r, []):
            if c not in depth:
                depth[c] = depth[r] + 1
                queue.append(c)
    names = sorted(graph, key=lambda r: (depth.get(r, 99), r))
    idx = {r: i for i, r in enumerate(names)}
    nodes = [{"id": r, "hits": int(constructs.get(r, 0)), "depth": depth.get(r, 0),
              "alts": len(g.rule_map().get(r, []))} for r in names]
    edges = sorted({(idx[a], idx[b]) for a, cs in graph.items() for b in cs if a != b and b in idx})
    return {"nodes": nodes, "edges": [list(e) for e in edges]}


def export_zip(dsl: str, run: Path) -> None:
    """Static ZIP of a showcase dataset so the page can export without the server."""
    import zipfile
    out = ROOT / "site" / "downloads" / f"{dsl}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    names = ["dataset_chat.jsonl", "dataset_alpaca.jsonl", "train.jsonl", "val.jsonl",
             "report.json", "rejected.jsonl", "DATASET_CARD.md"]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for n in names:
            if (run / n).exists():
                zf.write(run / n, arcname=n)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true")
    args = ap.parse_args()
    os.chdir(ROOT)

    data = {"languages": []}
    for dsl in DSLS:
        run = ROOT / "runs" / f"demo_{dsl}"
        if args.fresh or not (run / "report.json").exists():
            print(f"running pipeline for {dsl} ...")
            run_demo(dsl)
        rep = json.loads((run / "report.json").read_text(encoding="utf-8"))
        recs = [json.loads(l) for l in (run / "dataset_alpaca.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        seed_files = sorted((ROOT / "examples" / dsl / "seeds").glob("*"))
        spec = (ROOT / "examples" / dsl / "spec.yaml").read_text(encoding="utf-8")
        grammar = (ROOT / "examples" / dsl / "grammar.lark").read_text(encoding="utf-8")
        q = rep.get("quality", {})
        graph = grammar_graph(dsl, rep.get("construct_report", {}))
        export_zip(dsl, run)
        data["languages"].append({
            "graph": graph,
            "export": f"downloads/{dsl}.zip",
            "id": dsl,
            "name": rep.get("language", dsl),
            "seeds": len(seed_files),
            "seed_example": seed_files[min(1, len(seed_files) - 1)].read_text(encoding="utf-8").strip(),
            "grammar_lines": len([l for l in grammar.splitlines() if l.strip() and not l.strip().startswith("//")]),
            "spec_rules": spec.count("- type:"),
            "metrics": {
                "pairs": rep["total_samples"],
                "programs": rep["unique_programs"],
                "train": rep["n_train"],
                "val": rep["n_val"],
                "skeletons": rep.get("skeletons_generated"),
                "rejected": rep.get("programs_rejected"),
                "acceptance": rep.get("acceptance_rate_pct"),
                "coverage": rep["coverage_pct"],
                "coverage_k": rep.get("coverage_sufficient_pct"),
                "min_hits": rep.get("coverage_min_hits"),
                "constructs": rep.get("n_constructs"),
                "alt_coverage": rep.get("alternative_coverage_pct"),
                "precision": q.get("instruction_precision_pct"),
                "recall": q.get("generate_instruction_recall_pct"),
                "jaccard": q.get("mean_pairwise_jaccard"),
                "shapes": q.get("distinct_ast_shapes"),
                "seed_vocab": q.get("seed_vocab_share_pct"),
                "idiom": rep.get("seed_idiom_alignment_pct"),
                "distinct3": q.get("distinct_3_programs"),
            },
            "tasks": rep.get("task_type_counts", {}),
            "rejections": rep.get("rejection_reasons", {}),
            "bug_kinds": q.get("bugfix_kinds", {}),
            "constructs": rep.get("construct_report", {}),
            "samples": pick_samples(recs, random.Random(SEED)),
        })

    oll = ROOT / "runs" / "ollama_cobol" / "report.json"
    if oll.exists():
        r = json.loads(oll.read_text(encoding="utf-8"))
        ev = ROOT / "runs" / "ollama_cobol" / "eval_result.json"
        data["ollama"] = {
            "programs": r.get("unique_programs"), "pairs": r.get("total_samples"),
            "precision": r.get("quality", {}).get("instruction_precision_pct"),
            "rejections": r.get("rejection_reasons", {}),
            "eval": json.loads(ev.read_text(encoding="utf-8")) if ev.exists() else None,
        }

    out = ROOT / "site" / "data.js"
    out.parent.mkdir(exist_ok=True)
    out.write_text("window.GF_DATA = " + json.dumps(data, indent=1) + ";\n", encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")

    # cache-bust the page's assets so a rebuilt dataset always shows up
    import re
    import time
    page = ROOT / "site" / "index.html"
    html = page.read_text(encoding="utf-8")
    stamp = str(int(time.time()))
    html = re.sub(r'(href="styles\.css|src="data\.js|src="app\.js|src="live\.js|src="graph3d\.js)(\?v=\d+)?"',
                  lambda m: m.group(1) + "?v=" + stamp + '"', html)
    page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()

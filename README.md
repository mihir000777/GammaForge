# GrammaForge

**Grammar-guided synthetic data engine for proprietary languages**  
*CodeRed'26 — Problem Statement: GrammaForge*

---

## Problem Statement

Proprietary Domain-Specific Languages (DSLs) have almost no public training data, so general-purpose LLMs hallucinate syntax, invent keywords, and violate domain semantics when asked to write them. Meanwhile, production DSL code is often locked behind NDAs and confidentiality policies, making it unavailable for cloud training.

**GrammaForge** solves this by taking only:
1. A formal grammar (`grammar.lark` in Lark EBNF format)
2. A declarative semantic spec (`spec.yaml`)
3. 5–10 seed programs (`seeds/`)

...and automatically generating a large, diverse, **parser-verified and semantically checked** instruction→program dataset ready for fine-tuning — running 100% locally by default.

---

## Architecture

```mermaid
flowchart LR
    A[grammar.lark + spec.yaml + seeds] --> B[1. Ingest<br/>GrammarLoader & Seed Check]
    B --> C[2. Sample<br/>Coverage-Guided + Symbol-Table Sampler]
    C --> D[3. Enrich<br/>LLMClient + Retry Loop]
    D --> E[4. Verify<br/>Parser + Semantic + RoundTrip + AST Dedup]
    E -->|Rejected| D
    E -->|Accepted| F[5. Export<br/>Chat/Alpaca JSONL + Program-Level 90/10 Split]
    F --> G[6. Eval<br/>Prompt A Plain vs Prompt B Few-Shot]
```

---

## Quickstart

### Windows (PowerShell)
```powershell
.\run.ps1 setup
.\run.ps1 test
.\run.ps1 demo
.\run.ps1 run
```

### Linux / macOS / Make
```bash
make setup
make test
make pipeline-demo
make run
```

### CLI Usage
```bash
# Offline / local mock (default, zero network calls)
python -m grammaforge.cli --dsl examples/workflow_dsl --n 50 --backend mock

# Local Ollama
python -m grammaforge.cli --dsl examples/query_dsl --n 100 --backend ollama --model llama3

# OpenAI-compatible API (explicit opt-in; requires env vars)
set OPENAI_API_KEY=sk-...
set OPENAI_MODEL=gpt-4o
python -m grammaforge.cli --dsl examples/workflow_dsl --n 100 --backend openai
```

---

## How Judging Criteria Are Met

| Criterion | Implementation | Where in Code |
|---|---|---|
| **1. Syntax & semantic validity** | Every accepted sample passes Lark Earley parser, generic `SemanticValidator` (`declared_before_use`, `unique_names`, `value_range`, `required_child`, `type_check`), and token round-trip check. | [`validators.py`](grammaforge/core/validators.py), [`roundtrip.py`](grammaforge/core/roundtrip.py) |
| **2. Complete grammar coverage** | Enumerates every user-visible `rule:alt` (excluding Lark `__` internals); boosts uncovered alternatives 3× during derivation; renders live coverage gauge & heatmap. | [`grammar.py`](grammaforge/core/grammar.py), [`coverage.py`](grammaforge/core/coverage.py), [`sampler.py`](grammaforge/core/sampler.py) |
| **3. Diversity & realism** | Depth-bounded derivation + symbol-table-aware identifier reuse + 5 instruction styles (`terse`, `verbose`, `beginner`, `expert`, `bugfix`) + exact & structural AST deduplication. | [`dedup.py`](grammaforge/core/dedup.py), [`enrich.py`](grammaforge/llm/enrich.py) |
| **4. Fine-tuning readiness** | Exports OpenAI Chat JSONL, Alpaca JSONL, and a **program-level** 90/10 `train.jsonl` / `val.jsonl` split (no program leakage across splits) with full per-sample metadata. | [`export.py`](grammaforge/export.py) |
| **5. Scalability & adaptability** | Language-agnostic engine: swap between `workflow_dsl` and `query_dsl` (or upload any `.lark` + `spec.yaml`) with **zero code changes**. | [`pipeline.py`](grammaforge/pipeline.py), [`app.py`](app.py) |
| **6. Confidentiality** | Runs 100% locally via `MockClient` or `OllamaClient` by default. Remote `OpenAIClient` requires explicit opt-in and shows a confidentiality warning in the UI. | [`base.py`](grammaforge/llm/base.py), [`app.py`](app.py) |

---

## Adding a New DSL (Zero Code Changes)

1. Create a folder `examples/my_dsl/` containing:
   - `grammar.lark` — standard Lark grammar (must include `%ignore /\s+/`).
   - `spec.yaml` — `name`, `description`, and `semantic_rules` list.
   - `seeds/` — 5–10 valid example programs.
2. Run `python -m grammaforge.cli --dsl examples/my_dsl --n 100 --backend mock` or select it in the Streamlit sidebar.

---

## Real Computed Results (Latest Verified Runs)

> **Note:** The runs below used `MockClient` (`backend=mock`) for offline reproducibility. Eval metrics from `MockClient` are explicitly labeled **SIMULATED**; run with `ollama` or `openai` for real LLM headline metrics.

| Metric | `workflow_dsl` (`runs/demo_workflow`) | `query_dsl` (`runs/demo_query`) |
|---|---|---|
| Skeletons Generated | 100 | 100 |
| Accepted Samples | 70 (14 unique programs × 5 styles) | 250 (50 unique programs × 5 styles) |
| Rejected Programs | 94 | 25 |
| Retried | 93 | 29 |
| **Grammar Coverage %** | **94.3%** | **100.0%** |
| Train / Val Split | 60 / 10 | 225 / 25 |
| AST Depth (min / avg / max) | 3 / 8.14 / 10 | — |
| Avg Token Length | 80.07 | — |
| Eval Prompt A (Plain, *SIMULATED*) | 20.0% syntax / 20.0% semantic | 15.0% syntax / 15.0% semantic |
| Eval Prompt B (Few-Shot, *SIMULATED*) | 100.0% syntax / 100.0% semantic | 100.0% syntax / 100.0% semantic |

---

## Confidentiality Notes

- **Default mode (`MockClient` / `OllamaClient`)**: Zero bytes leave `localhost`. Suitable for air-gapped or NDA-restricted proprietary DSLs.
- **Opt-in API mode (`OpenAIClient`)**: Requires explicit user selection + `OPENAI_API_KEY` and `OPENAI_MODEL` environment variables, and displays a visible warning banner in the Streamlit sidebar.

---

## Known Limitations and Next Steps

- **Rule-level vs. semantic-guided sampling**: `workflow_dsl` requires at least one `step_block` per `workflow` (`required_child`), which caused 85/94 rejections during pure random derivation. Adding `required_child` hints directly to the sampler will raise acceptance rate substantially.
- **No embedding-based semantic deduplication**: Deduplication currently uses exact source hashing and structural AST hashing (`ASTDedup`), not dense vector similarity on instructions.
- **No integrated LoRA fine-tuning**: The eval harness measures Prompt A (zero-shot) vs. Prompt B (few-shot from `train.jsonl`). Adding a third bar for a locally LoRA-fine-tuned small model (e.g., Qwen-2.5-Coder-1.5B) is the immediate next step.
- **MockClient eval is simulated**: True model improvement numbers require running `--backend ollama` or `--backend openai`.

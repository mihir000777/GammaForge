# GrammaForge

**Grammar-guided synthetic data engine for proprietary languages**
*CodeRed'26 - Unisys Problem Statement 04: GrammaForge*

Proprietary domain-specific languages have almost no public training code, and production code is locked behind confidentiality rules. Rule-based generators produce repetitive, semantically hollow code; general LLMs hallucinate low-resource syntax.

GrammaForge takes only:

1. a formal grammar (`grammar.lark`, Lark EBNF),
2. a semantic specification (`spec.yaml`),
3. 5-20 seed programs (`seeds/`),

and produces a diverse, **parser-verified, semantically-checked, coverage-complete** instruction-response dataset for fine-tuning a proprietary-language model. It runs 100% offline by default.

**Website with live runs:** `python -m grammaforge.web` then open http://127.0.0.1:8765. The site shows real seeded results and lets you run the pipeline from the browser: pick a language or paste your own grammar/spec/seeds, choose the offline engine or your local Ollama model, watch progress live and download the dataset.

---

## Architecture

```mermaid
flowchart LR
    A[grammar.lark + spec.yaml + seeds] --> B[1. Ingest<br/>parse + validate seeds]
    B --> L[2. Learn from seeds<br/>parent-aware PCFG, list lengths,<br/>naming style, layout, token gluing]
    L --> C[3. Sample<br/>coverage-deficit weighted derivation<br/>symbol table + required-child hints]
    C --> D[Enrich<br/>optional local LLM rewrite / repair]
    D --> E[4. Verify<br/>reference parser + semantic spec +<br/>round-trip + size window + dedup]
    E -->|accepted tree matched back to grammar| COV[Construct coverage on ACCEPTED data]
    COV -->|constructs below min_hits| C
    E --> T[5. Expand<br/>generate / explain / bugfix / complete<br/>AST-grounded instructions]
    T --> F[6. Export<br/>chat + alpaca JSONL, program-level split,<br/>report + dataset card]
    F --> G[Eval<br/>plain vs few-shot prompt]
```

Key ideas:

* **Instructions are rendered from the parse tree.** `spec.yaml` holds `describe:` templates per grammar rule; the describer walks the AST, so every identifier, value and construct an instruction mentions is guaranteed to be in the response. A faithfulness checker measures this for every pair, and LLM paraphrases are only kept when they pass it.
* **Coverage is measured on what ships.** An exact recogniser (`core/altmatch.py`) maps every accepted parse-tree node back to the grammar alternative that produced it. Coverage is reported over *constructs*: each rule, each `|` branch, each optional element and keyword choice. Sampling repeats in rounds, boosting under-covered constructs, until each has `min_hits` (default 3) accepted examples. Constructs the semantic spec makes impossible are detected and reported, not chased.
* **Realism is learned from the seeds.** A parent-annotated PCFG prior, repetition lengths, position-aware identifier vocabulary (the 1st `NAME` of an `UPDATE` is a table, the 2nd a column), naming convention (e.g. COBOL `UPPER-HYPHEN`), line layout and token gluing (`9(3)`, `CALC-PAY.`) all come from the seeds. A seed-calibrated size window rejects degenerate programs.
* **Four task types per program**, matching the brief's users (completion, explanation, migration/repair): `generate`, `explain`, `bugfix` (spec-driven mutation, kept only if the real parser/validator rejects it, with the error recorded), `complete`.

---

## How the brief is met

| Brief requirement | Implementation | Evidence (seeded demo runs) |
|---|---|---|
| **01 Grammar, semantics, seeds as inputs** | Lark EBNF grammar; `spec.yaml` with 6 generic rule types (`declared_before_use`, `unique_names`, `value_range`, `required_child`, `type_check`, `forbid_pattern`); seeds that fail parse/spec are reported, not used | 4 languages, 26 seeds, 28 semantic rules |
| **02 Instruction-response pairs that accurately describe** | AST-grounded describer (`core/describe.py`), faithfulness metric (`core/quality.py`) | Instruction entity precision **100%** in all 4 languages; generate-instruction recall 84-99% |
| **03 Complete grammar-scope coverage, enough times** | `core/altmatch.py` + coverage rounds in `pipeline.py` | Construct coverage 98.5-100%; constructs with 3+ examples 92-100% |
| **04 Reference-parser verification** | parse + semantic + round-trip + dedup on every program; seeds pre-registered so they are never copied | 401/401 shipped programs re-validate; 529 candidates rejected |
| **05 Realistic and diverse code** | seed-learned PCFG / lexicon / layout; exact + structural + near-duplicate removal | every program has a distinct AST shape; 90-99% of names from seed vocabulary; 100% seed idiom alignment |
| Success: validity shown on COBOL | COBOL spec with declare-before-use and PIC/VALUE type agreement | 0 type mismatches in shipped COBOL |
| Success: DSLM readiness | OpenAI chat + Alpaca JSONL, program-level train/val split, per-pair metadata, `DATASET_CARD.md` | 1,994 pairs; 1,779 train / 215 val |
| Success: scalability / adaptability | No language-specific code anywhere in the engine | 4 languages, 0 code changes |
| Constraint: confidentiality | Offline mock backend by default; local Ollama for LLM steps; remote API is explicit opt-in | demo data generated with no network calls |

---

## Results (seed 42, `--n 60`, offline)

| | COBOL | SQL | WorkflowDSL | QueryDSL |
|---|---|---|---|---|
| Training pairs | 315 | 500 | 605 | 574 |
| Unique programs | 63 | 102 | 121 | 115 |
| Grammar constructs | 65 | 59 | 77 | 119 |
| Construct coverage | 98.5% | 100% | 100% | 100% |
| Constructs with 3+ examples | 92.3% | 96.6% | 97.4% | 100% |
| Instruction entity precision | 100% | 100% | 100% | 100% |
| Generate-instruction recall | 92.7% | 84.2% | 98.8% | 89.7% |
| Mean pairwise token Jaccard | 0.44 | 0.20 | 0.26 | 0.27 |
| Verifier acceptance rate | 15.8% | 63.7% | 66.5% | 60.5% |

COBOL's low acceptance is the verifier working: a context-free sampler cannot see PIC/VALUE types or declarations, and the semantic spec rejects those candidates. With an LLM backend, the retry loop feeds the exact error back for repair.

A real local-LLM run (`--backend ollama --model qwen2.5-coder:0.5b`, COBOL) exercised the LLM path end to end: the 0.5B model broke 30 of its rewrites (25 syntax, 5 semantic) and the verifier caught every one; all 5 LLM paraphrases it wrote passed the faithfulness check (100% entity precision, none rejected).

Reproduce: `python scripts/build_site.py --fresh`.

---

## Quickstart

### Windows (PowerShell)
```powershell
.\run.ps1 setup
.\run.ps1 test
.\run.ps1 demo
.\run.ps1 run
```

### CLI
```bash
# Offline, deterministic, zero network calls
python -m grammaforge.cli --dsl examples/cobol_dsl --n 60 --seed 42

# Local LLM (Ollama) for enrichment, repair and faithful paraphrases
python -m grammaforge.cli --dsl examples/sql_dsl --n 60 --backend ollama --model qwen2.5-coder:0.5b

# Options: --min-hits 3 (examples per construct), --rounds 10, --seed N
```

### Website (live runs in the browser, Ollama in the background)
```bash
ollama serve                           # optional: enables the Ollama engine in the page
python -m grammaforge.web              # http://127.0.0.1:8765  (or: .\run.ps1 web)
python scripts/build_site.py           # re-bake the showcase numbers from demo runs
```
The site shows each language's real grammar as an interactive 3D rule graph (glow = accepted examples per rule), a 3D coverage skyline (one tower per grammar construct), the sample explorer, the brief mapping, a live console and an export area.

* **Export:** every showcase dataset has an *Export ZIP* button (static files in `site/downloads/`, so it works without the server). Every live run gets an *Export ZIP* button plus per-format links (chat JSONL, Alpaca JSONL, train/val, report, rejected candidates, dataset card).
* **Ollama:** the server warms the model up, sends 3 requests in parallel, verifies each rewrite the moment it returns, skips the LLM for candidates that are already invalid, and falls back to the verified original when a rewrite breaks the grammar or just copies a seed. The console shows how many rewrites were kept vs replaced. If the daemon stops responding the run fails fast with a clear message.
* The server binds to 127.0.0.1, runs one job at a time (cancellable) and detects installed models automatically. API: `GET /api/health`, `GET /api/languages`, `POST /api/run`, `GET /api/jobs/<id>`, `POST /api/jobs/<id>/cancel`, `GET /api/jobs/<id>/files/<name>`, `GET /api/jobs/<id>/export.zip`, `GET /api/demo/<dsl>/export.zip`.

### Demo video (Team Chaos Cartel)
```bash
python -m grammaforge.web          # the live site must be running
python video/make_video.py         # -> video/out/GrammaForge_ChaosCartel_demo.mp4 (+ .srt, narration_script.txt)
```
Scenes, narration and on-screen actions live in `video/storyboard.py`; title slides in `video/slides/`. Footage is recorded from the real site in headless Chrome (including a real offline run and a real Ollama run), narration uses the built-in Windows voice with one clip per caption line so captions stay in sync, and the music bed is generated in code. `--only intro,hero` builds a quick preview; `--voice Zira` switches voice.

### Streamlit dashboard
```bash
streamlit run app.py
```

### Tests
```bash
python -m pytest -q     # 77 tests, including end-to-end dataset guarantees, the web API and headless UI tests
```

---

## Adding a new language (zero code changes)

1. `examples/my_dsl/grammar.lark` - Lark grammar (include `%ignore` for whitespace).
2. `examples/my_dsl/spec.yaml` - `name`, `display_name`, `artifact`, `semantic_rules`, and optionally `describe:` / `brief:` templates. Without templates a generic AST-outline describer is used.
3. `examples/my_dsl/seeds/` - 5-20 valid programs.

Template placeholders: `{NAME}`, `{NAME#2}`, `{rule}`, `{each:rule}`, `{names:rule}`, `{children}`, `{children<KW}`, `{text:rule}`, `{body:rule}`, `{lower:rule}`, `{kw}`, and `[ ... ]` for optional sections (see `core/describe.py`).

---

## Outputs per run (`runs/<run_id>/`)

`dataset_chat.jsonl`, `dataset_alpaca.jsonl`, `train.jsonl`, `val.jsonl`, `report.json` (coverage, construct report, quality block, rejection reasons), `coverage.json`, `rejected.jsonl` (every rejected candidate with its error), `DATASET_CARD.md`, `eval_result.json`.

---

## Known limitations

* **Context-free sampling** cannot see types, so strongly typed languages (COBOL) have low raw acceptance; quality is enforced by the verifier, efficiency by the LLM repair loop.
* **Realism is bounded by the spec.** QueryDSL has no schema, so table/column pairings are plausible rather than consistent. Adding schema-style rules to `spec.yaml` tightens this.
* **No LoRA training in the box.** The dataset is fine-tuning ready and an A/B (plain vs few-shot) eval harness is included; MockClient eval results are labelled SIMULATED.

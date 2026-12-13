# GrammaForge

### Teach a model a language the internet has never seen.

*CodeRed'26 Â· Unisys Problem Statement 04 Â· Team Chaos Cartel*

**[Live showcase â†’](https://mihir000777.github.io/GammaForge/)**  Â·  [Quickstart](#quickstart)  Â·  [How it works](#how-it-works)  Â·  [Results](#the-numbers)

---

Somewhere in a bank, an insurer or a mainframe shop, there's a codebase written in a language that public AI models barely know. Maybe it's COBOL. Maybe it's an in-house DSL that only forty people have ever written. Either way, the code is under confidentiality rules, there's almost no public training data, and when you ask a general-purpose LLM for help, it confidently makes up syntax.

The usual workarounds don't hold up either. Rule-based generators churn out repetitive, hollow code, and LLMs hallucinate the very syntax you need them to get right.

**GrammaForge takes a different route.** Hand it three things:

| | You provide | What it's for |
|---|---|---|
| ðŸ“ | `grammar.lark`, a formal grammar (Lark EBNF) | what *can* be written |
| ðŸ“ | `spec.yaml`, a small semantic spec | what *makes sense* to write |
| ðŸŒ± | 5â€“20 seed programs | what real code *looks like* |

It returns a fine-tuning dataset of instruction/response pairs in which **every program has passed the reference parser, the semantic checks and a round-trip test, and every grammar construct is covered by real examples.** By default it runs entirely offline, with no network calls.

> **Nothing ships unchecked.** Every candidate program is re-parsed, checked against the semantic spec, round-tripped and deduplicated. In the seeded demo runs, 401 of 401 shipped programs re-validate, and 529 candidates were caught and rejected along the way.

---

## How it works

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

Four ideas make it work:

**ðŸŒ³ Instructions are written from the parse tree, so they can't lie.**
`spec.yaml` holds `describe:` templates per grammar rule, and the describer walks the AST to write each instruction. Every identifier, value and construct an instruction mentions is guaranteed to be in the response. A faithfulness checker scores every pair, and an LLM paraphrase is kept only if it passes.

**ðŸŽ¯ Coverage is measured on what actually ships.**
An exact recogniser (`core/altmatch.py`) maps every accepted parse-tree node back to the grammar alternative that produced it. Coverage counts *constructs*: each rule, each `|` branch, each optional element and each keyword choice. Sampling runs in rounds and boosts whatever is under-covered until every construct has `min_hits` (default 3) accepted examples. Constructs the semantic spec makes impossible are detected and reported rather than chased forever.

**ðŸ§¬ Realism is learned from the seeds.**
From the seeds it learns a parent-annotated PCFG prior, repetition lengths, a position-aware identifier vocabulary (the 1st `NAME` of an `UPDATE` is a table, the 2nd a column), the naming convention (COBOL's `UPPER-HYPHEN`, for example), line layout and token gluing (`9(3)`, `CALC-PAY.`). A size window calibrated on the seeds throws out degenerate programs.

**ðŸ› ï¸ Four kinds of task per program**, matching the users in the brief (completion, explanation, migration/repair):
`generate` Â· `explain` Â· `bugfix` Â· `complete`. Bugfix pairs come from spec-driven mutations, and each one is kept only if the *real* parser or validator rejects the broken version, with the exact error recorded.

---

## The numbers

Seed 42, `--n 60`, fully offline:

| | COBOL | SQL | WorkflowDSL | QueryDSL |
|---|---|---|---|---|
| Training pairs | 315 | 500 | 605 | 574 |
| Unique programs | 63 | 102 | 121 | 115 |
| Grammar constructs | 65 | 59 | 77 | 119 |
| Construct coverage | 98.5% | 100% | 100% | 100% |
| Constructs with 3+ examples | 92.3% | 96.6% | 97.4% | 100% |
| Instruction entity precision | **100%** | **100%** | **100%** | **100%** |
| Generate-instruction recall | 92.7% | 84.2% | 98.8% | 89.7% |
| Mean pairwise token Jaccard | 0.44 | 0.20 | 0.26 | 0.27 |
| Verifier acceptance rate | 15.8% | 63.7% | 66.5% | 60.5% |

**Why is COBOL's acceptance rate so low? Because the verifier is doing its job.** A context-free sampler can't see PIC/VALUE types or declarations, so the semantic spec rejects those candidates, and every COBOL program that ships has zero type mismatches. With an LLM backend, the retry loop feeds the exact error back so the model can repair it.

**A real local-LLM run was put to the test.** With `--backend ollama --model qwen2.5-coder:0.5b` on COBOL, the 0.5B model broke 30 of its rewrites (25 syntax errors, 5 semantic). The verifier caught every one. All 5 paraphrases the model wrote passed the faithfulness check: 100% entity precision, none rejected.

Reproduce all of it with `python scripts/build_site.py --fresh`.

---

## How the brief is met

| Brief requirement | How GrammaForge does it | Evidence (seeded demo runs) |
|---|---|---|
| **01** Grammar, semantics, seeds as inputs | Lark EBNF grammar; `spec.yaml` with 6 generic rule types (`declared_before_use`, `unique_names`, `value_range`, `required_child`, `type_check`, `forbid_pattern`); seeds that fail parse/spec are reported, not used | 4 languages, 26 seeds, 28 semantic rules |
| **02** Instruction/response pairs that describe accurately | AST-grounded describer (`core/describe.py`), faithfulness metric (`core/quality.py`) | Instruction entity precision **100%** in all 4 languages; generate-instruction recall 84â€“99% |
| **03** Complete grammar coverage, enough times | `core/altmatch.py` + coverage rounds in `pipeline.py` | Construct coverage 98.5â€“100%; constructs with 3+ examples 92â€“100% |
| **04** Reference-parser verification | Parse + semantic + round-trip + dedup on every program; seeds pre-registered so they're never copied | 401/401 shipped programs re-validate; 529 candidates rejected |
| **05** Realistic, diverse code | Seed-learned PCFG / lexicon / layout; exact, structural and near-duplicate removal | Every program has a distinct AST shape; about 90â€“99% of names from the seed vocabulary; 100% seed idiom alignment |
| âœ… Validity shown on COBOL | COBOL spec with declare-before-use and PIC/VALUE type agreement | 0 type mismatches in shipped COBOL |
| âœ… Ready for DSLM fine-tuning | OpenAI chat + Alpaca JSONL, program-level train/val split, per-pair metadata, `DATASET_CARD.md` | 1,994 pairs; 1,779 train / 215 val |
| âœ… Scales to new languages | No language-specific code anywhere in the engine | 4 languages, 0 code changes |
| ðŸ”’ Confidentiality | Offline mock backend by default; local Ollama for LLM steps; remote API only by explicit opt-in | Demo data generated with no network calls |

---

## Quickstart

### Windows (PowerShell)
```powershell
.\run.ps1 setup    # install dependencies
.\run.ps1 test     # run the test suite
.\run.ps1 demo     # WorkflowDSL demo run, offline
.\run.ps1 web      # the website with live runs
```

### Command line
```bash
# Offline, deterministic, zero network calls
python -m grammaforge.cli --dsl examples/cobol_dsl --n 60 --seed 42

# Local LLM (Ollama) for enrichment, repair and faithful paraphrases
python -m grammaforge.cli --dsl examples/sql_dsl --n 60 --backend ollama --model qwen2.5-coder:0.5b

# Handy options: --min-hits 3 (examples per construct), --rounds 10, --seed N
```

### The website: watch it work live
```bash
ollama serve                           # optional: enables the Ollama engine in the page
python -m grammaforge.web              # then open http://127.0.0.1:8765
```

Pick a language, or paste your own grammar, spec and seeds. Choose the offline engine or your local Ollama model, then watch the candidates get checked, rejected and accepted in real time. Along the way you'll find:

- **A 3D rule graph** of each language's real grammar, where nodes glow brighter with more accepted examples.
- **A 3D coverage skyline**, with one tower per grammar construct.
- **A sample explorer**, the brief mapping, a live console and an export area.
- **One-click export.** Every showcase dataset has an *Export ZIP* button (static files in `site/downloads/`, so it works without the server). Every live run gets one too, plus per-format links: chat JSONL, Alpaca JSONL, train/val, report, rejected candidates and the dataset card.

<details>
<summary><b>Under the hood of the live server</b></summary>

- **Ollama handling:** the server warms the model up, sends 3 requests in parallel, verifies each rewrite the moment it returns, skips the LLM for candidates that are already invalid, and falls back to the verified original when a rewrite breaks the grammar or just copies a seed. The console shows how many rewrites were kept or replaced. If the daemon stops responding, the run fails fast with a clear message.
- **Safety:** it binds to 127.0.0.1, runs one job at a time (cancellable) and detects installed models automatically.
- **API:** `GET /api/health`, `GET /api/languages`, `POST /api/run`, `GET /api/jobs/<id>`, `POST /api/jobs/<id>/cancel`, `GET /api/jobs/<id>/files/<name>`, `GET /api/jobs/<id>/export.zip`, `GET /api/demo/<dsl>/export.zip`.
- `python scripts/build_site.py` re-bakes the showcase numbers from demo runs.

</details>

### Streamlit dashboard
```bash
streamlit run app.py      # or: .\run.ps1 run
```

### Tests
```bash
python -m pytest -q       # 79 tests: end-to-end dataset guarantees, the web API and headless UI tests
```

<details>
<summary><b>Rebuilding the demo video</b></summary>

```bash
python -m grammaforge.web          # the live site must be running
python video/make_video.py         # -> video/out/GrammaForge_ChaosCartel_demo.mp4 (+ .srt, narration_script.txt)
```

Scenes, narration and on-screen actions live in `video/storyboard.py`, and title slides in `video/slides/`. Footage is recorded from the real site in headless Chrome, including a real offline run and a real Ollama run. Narration uses the built-in Windows voice with one clip per caption line, so captions stay in sync, and the music bed is generated in code. `--only intro,hero` builds a quick preview; `--voice Zira` switches the voice.

</details>

---

## Bring your own language (zero code changes)

GrammaForge has no idea what COBOL is. Every language it handles is just a folder:

```
examples/my_dsl/
â”œâ”€â”€ grammar.lark   # Lark grammar (include %ignore for whitespace)
â”œâ”€â”€ spec.yaml      # name, display_name, artifact, semantic_rules,
â”‚                  # and optionally describe: / brief: templates
â””â”€â”€ seeds/         # 5â€“20 valid programs
```

Without `describe:` templates, a generic AST-outline describer is used. Template placeholders: `{NAME}`, `{NAME#2}`, `{rule}`, `{each:rule}`, `{names:rule}`, `{children}`, `{children<KW}`, `{text:rule}`, `{body:rule}`, `{lower:rule}`, `{kw}`, and `[ ... ]` for optional sections (see `core/describe.py`).

Or skip the folder entirely: on the website, choose **Custom language** and paste the three pieces straight into the browser.

---

## What you get from every run

Each run writes to `runs/<run_id>/`:

| File | What's in it |
|---|---|
| `dataset_chat.jsonl` | OpenAI chat (messages) format |
| `dataset_alpaca.jsonl` | Alpaca instruction / input / output format |
| `train.jsonl`, `val.jsonl` | Program-level split, so the same program never lands in both |
| `report.json` | Coverage, construct report, quality block, rejection reasons |
| `coverage.json` | Coverage details |
| `rejected.jsonl` | Every rejected candidate, with its error |
| `DATASET_CARD.md` | A human-readable card for the dataset |
| `eval_result.json` | Plain vs few-shot evaluation results |

---

## Honest limitations

- **Context-free sampling can't see types**, so strongly typed languages like COBOL have low raw acceptance. The verifier enforces quality, and the LLM repair loop improves efficiency.
- **Realism is bounded by the spec.** QueryDSL has no schema, so table/column pairings are plausible rather than consistent. Adding schema-style rules to `spec.yaml` tightens this.
- **No LoRA training in the box.** The dataset is ready for fine-tuning and an A/B (plain vs few-shot) eval harness is included; results from the offline MockClient are labelled SIMULATED.

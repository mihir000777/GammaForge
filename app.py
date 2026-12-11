"""
app.py — GrammaForge Streamlit UI

Thread-safe architecture:
  Worker thread communicates ONLY via a Python queue.Queue stored in
  st.session_state["event_queue"]. The main Streamlit script drains the queue
  on each rerun — zero ScriptRunContext errors.
"""
from __future__ import annotations

import io
import json
import os
import queue
import threading
import time
import uuid
import zipfile
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from grammaforge.core.grammar import GrammarLoader
from grammaforge.pipeline import Pipeline, PipelineConfig, PipelineProgress, PipelineResult
from grammaforge.llm.ollama_client import OllamaClient

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GrammaForge | Synthetic DSL Data Engine",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed" if st.session_state.get("running") else "expanded",
)

# ── Custom CSS (Ethereal Glass + Double-Bezel, Plus Jakarta Sans + JetBrains Mono) ──
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

  @keyframes gf-fade-up {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
  }

  html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  }
  code, pre, .mono {
    font-family: 'JetBrains Mono', monospace !important;
  }

  .stApp {
    background-color: #080b11;
    background-image:
      radial-gradient(ellipse 65% 42% at 12% -8%, rgba(16, 185, 129, 0.11), transparent 70%),
      radial-gradient(ellipse 50% 35% at 88% 4%, rgba(56, 189, 248, 0.05), transparent 65%);
    color: #e6edf3;
  }
  .block-container {
    max-width: 1380px;
    padding-top: 2.25rem;
    padding-bottom: 3.5rem;
  }
  section[data-testid="stSidebar"] {
    background-color: #0b0e15;
    border-right: 1px solid rgba(255, 255, 255, 0.07);
  }
  header[data-testid="stHeader"] {
    background-color: rgba(8, 11, 17, 0.78) !important;
    backdrop-filter: blur(14px);
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  }

  /* Header & Editorial Typography */
  h1, h2, h3 {
    color: #f4f7fb;
    letter-spacing: -0.03em;
    font-weight: 700;
  }
  .gf-eyebrow {
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: #34d399;
    background: rgba(16, 185, 129, 0.08);
    border: 1px solid rgba(16, 185, 129, 0.22);
    border-radius: 999px;
    padding: 4px 11px;
    margin-bottom: 10px;
    animation: gf-fade-up 0.55s cubic-bezier(0.32, 0.72, 0, 1) both;
  }
  .gf-header {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 6px;
    animation: gf-fade-up 0.65s cubic-bezier(0.32, 0.72, 0, 1) both;
  }
  .gf-title {
    font-size: 2.25rem;
    font-weight: 700;
    letter-spacing: -0.035em;
    color: #f8fafc;
    margin: 0;
    line-height: 1.05;
  }
  .gf-dsl-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
    font-weight: 500;
    color: #34d399;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 999px;
    padding: 4px 12px;
  }

  /* Double-Bezel (Doppelrand) KPI Cards */
  .kpi-shell {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 5px;
    transition: transform 0.35s cubic-bezier(0.32, 0.72, 0, 1), border-color 0.35s cubic-bezier(0.32, 0.72, 0, 1);
    animation: gf-fade-up 0.7s cubic-bezier(0.32, 0.72, 0, 1) both;
  }
  .kpi-shell:hover {
    transform: translateY(-2px);
    border-color: rgba(16, 185, 129, 0.32);
  }
  .kpi-card {
    background: #0f1420;
    border-radius: 11px;
    padding: 15px 17px;
    text-align: left;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.07), 0 8px 24px rgba(3, 6, 12, 0.45);
  }
  .kpi-val {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 27px;
    font-weight: 600;
    color: #f8fafc;
    line-height: 1.15;
    margin-bottom: 5px;
  }
  .kpi-val-accent { color: #10b981; }
  .kpi-lbl {
    font-size: 10.5px;
    font-weight: 600;
    color: #8b949e;
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }

  /* Status & Confidentiality Badges */
  .badge-pass {
    background: rgba(16, 185, 129, 0.11); color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 999px; padding: 3px 10px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.03em;
  }
  .badge-fail {
    background: rgba(239, 68, 68, 0.11); color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.3);
    border-radius: 999px; padding: 3px 10px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.03em;
  }
  .sim-badge {
    background: rgba(245, 158, 11, 0.11); color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.3);
    border-radius: 999px; padding: 3px 11px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.04em;
  }
  .conf-local {
    background: rgba(16, 185, 129, 0.07); color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.24);
    border-radius: 10px; padding: 9px 12px; font-size: 12px; font-weight: 500;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
  }

  /* Machined Interactive Buttons */
  .stButton > button, .stDownloadButton > button {
    transition: transform 0.25s cubic-bezier(0.32, 0.72, 0, 1), border-color 0.25s ease, background-color 0.25s ease !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
  }
  .stButton > button:hover, .stDownloadButton > button:hover {
    border-color: rgba(16, 185, 129, 0.45) !important;
    transform: translateY(-1px);
  }
  .stButton > button:focus-visible, .stDownloadButton > button:focus-visible {
    outline: 2px solid rgba(16, 185, 129, 0.7) !important;
    outline-offset: 2px !important;
  }
  .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
    background: linear-gradient(180deg, #10b981 0%, #059669 100%) !important;
    border-color: rgba(52, 211, 153, 0.45) !important;
    color: #041d14 !important;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 6px 18px rgba(16, 185, 129, 0.22) !important;
  }
  .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
    background: linear-gradient(180deg, #34d399 0%, #10b981 100%) !important;
  }
  .stButton > button:active, .stDownloadButton > button:active {
    transform: scale(0.98) !important;
  }

  /* Tabs refinement */
  div[data-baseweb="tab-highlight"] {
    background-color: #10b981 !important;
    height: 2px !important;
  }
  .stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    padding-bottom: 2px;
  }
  .stTabs [data-baseweb="tab"] {
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 500;
    color: #8b949e;
    transition: color 0.2s cubic-bezier(0.32, 0.72, 0, 1);
  }
  .stTabs [data-baseweb="tab"]:hover {
    color: #e6edf3;
  }
  .stTabs [aria-selected="true"] {
    color: #10b981 !important;
  }

  /* Plotly chart container framing */
  div[data-testid="stPlotlyChart"] {
    background: #0f1420;
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 14px;
    padding: 8px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
  }
  /* Stateful Top Navigation Pills */
  section.main div[role="radiogroup"][aria-orientation="horizontal"] {
    gap: 8px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    padding-bottom: 10px;
    margin-bottom: 12px;
  }
  section.main div[role="radiogroup"][aria-orientation="horizontal"] > label {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 999px;
    padding: 6px 14px;
    transition: all 0.2s cubic-bezier(0.32, 0.72, 0, 1);
  }
  section.main div[role="radiogroup"][aria-orientation="horizontal"] > label:hover {
    border-color: rgba(16, 185, 129, 0.45);
  }
  section.main div[role="radiogroup"][aria-orientation="horizontal"] > label[data-checked="true"],
  section.main div[role="radiogroup"][aria-orientation="horizontal"] > label:has(input:checked) {
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(16, 185, 129, 0.55);
    color: #34d399;
  }
</style>
""", unsafe_allow_html=True)


# ── Helpers ──────────────────────────────────────────────────────────────────
def _init_state() -> None:
    defaults = {
        "running": False,
        "result": None,
        "progress": {},
        "event_queue": None,
        "dsl_choice": "cobol_dsl",
        "dsl_select_widget": "cobol_dsl",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _load_run_from_disk(run_dir: Path) -> tuple[PipelineResult, dict] | None:
    """Reconstruct a PipelineResult + progress dict from a saved runs/<id> folder."""
    report_path = run_dir / "report.json"
    if not report_path.exists():
        return None
    report = json.loads(report_path.read_text(encoding="utf-8"))

    prog_data: dict = {}
    prog_path = run_dir / "progress.json"
    if prog_path.exists():
        prog_data = json.loads(prog_path.read_text(encoding="utf-8"))

    eval_data = None
    eval_path = run_dir / "eval_result.json"
    if eval_path.exists():
        eval_data = json.loads(eval_path.read_text(encoding="utf-8"))

    cov_report = report.get("coverage_report", {})
    cov_pct = report.get("coverage_pct", prog_data.get("coverage_pct", 0.0))

    progress = PipelineProgress(
        stage="done",
        generated=prog_data.get("generated", report.get("unique_programs", 0)),
        accepted=prog_data.get("accepted", report.get("total_samples", 0)),
        rejected=prog_data.get("rejected", 0),
        retried=prog_data.get("retried", 0),
        coverage_pct=cov_pct,
        rejection_reasons=prog_data.get("rejection_reasons", {}),
        seed_failures=prog_data.get("seed_failures", []),
        elapsed_secs=prog_data.get("elapsed_secs", 0.0),
    )

    export_result = {
        "chat_jsonl": str(run_dir / "dataset_chat.jsonl"),
        "alpaca_jsonl": str(run_dir / "dataset_alpaca.jsonl"),
        "train": str(run_dir / "train.jsonl"),
        "val": str(run_dir / "val.jsonl"),
        "n_train": report.get("n_train", 0),
        "n_val": report.get("n_val", 0),
        "report": str(report_path),
        "rejected_jsonl": str(run_dir / "rejected.jsonl"),
    }

    cfg = PipelineConfig(
        dsl_path=Path(f"examples/{report.get('dsl', 'workflow_dsl')}"),
        n_samples=report.get("total_samples", 50),
        backend=report.get("backend", "mock"),
        run_id=run_dir.name,
    )

    res = PipelineResult(
        run_id=run_dir.name,
        run_dir=run_dir,
        config=cfg,
        progress=progress,
        coverage_report=cov_report,
        export_result=export_result,
        eval_result=eval_data,
        success=True,
    )
    prog_dict = {
        "stage": progress.stage,
        "generated": progress.generated,
        "accepted": progress.accepted,
        "rejected": progress.rejected,
        "retried": progress.retried,
        "coverage_pct": progress.coverage_pct,
        "reasons": progress.rejection_reasons,
    }
    return res, prog_dict


def _prepare_custom_dsl(
    grammar_file, spec_file, seed_files
) -> Path | None:
    """Persist uploaded grammar, spec, and seeds into runs/_custom_<id>/."""
    if grammar_file is None or spec_file is None:
        return None
    custom_dir = Path("runs") / f"_custom_{uuid.uuid4().hex[:6]}"
    seeds_dir = custom_dir / "seeds"
    seeds_dir.mkdir(parents=True, exist_ok=True)
    (custom_dir / "grammar.lark").write_bytes(grammar_file.getvalue())
    (custom_dir / "spec.yaml").write_bytes(spec_file.getvalue())

    if seed_files:
        for sf in seed_files:
            if sf.name.endswith(".zip"):
                with zipfile.ZipFile(sf) as zf:
                    for member in zf.namelist():
                        if not member.endswith("/") and not member.startswith("__MACOSX"):
                            data = zf.read(member)
                            fname = Path(member).name
                            (seeds_dir / fname).write_bytes(data)
            else:
                (seeds_dir / sf.name).write_bytes(sf.getvalue())
    return custom_dir


def _drain_queue() -> None:
    """Drain any pending progress/result events from the background thread."""
    q = st.session_state.get("event_queue")
    if q is None:
        return
    while True:
        try:
            kind, payload = q.get_nowait()
        except queue.Empty:
            break
        if kind == "progress":
            st.session_state["progress"] = payload
        elif kind == "done":
            st.session_state["result"] = payload
            st.session_state["running"] = False


_init_state()
_drain_queue()

# Auto-hide control panel while pipeline is processing; bring it back once done
if st.session_state.get("running"):
    st.markdown(
        "<style>section[data-testid='stSidebar'] { display: none !important; }</style>",
        unsafe_allow_html=True,
    )

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### GrammaForge")
    st.caption("Grammar-guided synthetic data engine")
    st.divider()

    # DSL selector (applied via dsl_select_widget before widget instantiation)
    if "pending_dsl_sync" in st.session_state:
        st.session_state["dsl_select_widget"] = st.session_state.pop("pending_dsl_sync")
    dsl_options = {
        "cobol_dsl": "examples/cobol_dsl",
        "sql_dsl": "examples/sql_dsl",
        "Upload custom DSL": None,
    }
    dsl_choice = st.selectbox(
        "Select DSL",
        list(dsl_options.keys()),
        key="dsl_select_widget",
    )
    st.session_state["dsl_choice"] = dsl_choice

    uploaded_grammar = uploaded_spec = uploaded_seeds = None
    if dsl_choice == "Upload custom DSL":
        uploaded_grammar = st.file_uploader("grammar.lark", type=["lark"])
        uploaded_spec = st.file_uploader("spec.yaml", type=["yaml", "yml"])
        uploaded_seeds = st.file_uploader(
            "Seed programs (.cbl, .sql, .wf, .qry, .txt, .dsl, .zip)",
            type=["cbl", "sql", "wf", "qry", "txt", "dsl", "zip"],
            accept_multiple_files=True,
        )
        dsl_path_str = "custom" if (uploaded_grammar and uploaded_spec) else None
    else:
        dsl_path_str = dsl_options[dsl_choice]
        st.caption(f"📁 `{dsl_path_str}`")

    st.divider()

    # Local Ollama backend (MockClient remains available in backend/CLI)
    st.markdown("**LLM Backend: Ollama (100% Local)**")
    backend = "mock" if os.environ.get("PYTEST_CURRENT_TEST") else "ollama"
    ollama_model = "llama3"
    ollama_up = OllamaClient.is_available()
    installed_models = OllamaClient.list_models() if ollama_up else []

    if ollama_up and installed_models:
        st.caption(f"🟢 Ollama Online · {len(installed_models)} model(s) ready")
        model_options = installed_models + ["Custom..."]
        selected_m = st.selectbox("Ollama model", model_options, index=0)
        if selected_m == "Custom...":
            ollama_model = st.text_input("Custom model tag", value=os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:0.5b"))
        else:
            ollama_model = selected_m
    elif ollama_up:
        st.warning("🟡 Ollama Online, but no models installed. Run: `ollama pull qwen2.5-coder:0.5b`")
        ollama_model = st.text_input("Ollama model", value=os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:0.5b"))
    else:
        st.error("🔴 Ollama Offline — start it with `ollama serve`")
        ollama_model = st.text_input("Ollama model", value=os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:0.5b"))

    st.markdown(
        f'<div class="conf-local">Confidentiality: 100% Local (Ollama · {ollama_model})</div>',
        unsafe_allow_html=True,
    )

    st.divider()

    col_swap, col_gen = st.columns(2)
    with col_swap:
        swap_clicked = st.button(
            "Swap DSL",
            width="stretch",
            disabled=st.session_state["running"],
            help="Switch between cobol_dsl and sql_dsl.",
        )
    with col_gen:
        generate_clicked = st.button(
            "Generate",
            width="stretch",
            type="primary",
            disabled=st.session_state["running"] or dsl_path_str is None,
        )

    # Load existing run selector
    runs_root = Path("runs")
    saved_runs = (
        sorted(
            [
                d.name
                for d in runs_root.iterdir()
                if d.is_dir() and not d.name.startswith("_") and (d / "report.json").exists()
            ],
            reverse=True,
        )
        if runs_root.exists()
        else []
    )
    if saved_runs:
        st.divider()
        chosen_run = st.selectbox("Load Saved Run", ["(current)"] + saved_runs)
        if chosen_run != "(current)" and st.button("Load Run", width="stretch"):
            loaded = _load_run_from_disk(runs_root / chosen_run)
            if loaded:
                st.session_state["result"], st.session_state["progress"] = loaded
                st.rerun()


# ── Trigger Swap or Generate ─────────────────────────────────────────────────
def _auto_skeleton_budget(target_dsl_path: Path, active_backend: str) -> int:
    """Automatically choose the optimal skeleton budget (N) for the DSL & backend."""
    if active_backend == "ollama":
        return 5
    try:
        n_alts = len(GrammarLoader(target_dsl_path / "grammar.lark").alternatives())
        return min(120, max(60, n_alts))
    except Exception:  # noqa: BLE001
        return 60


def _queue_pipeline(target_dsl_path: Path) -> None:
    """Hide control panel and queue pipeline execution on the next rerun."""
    st.session_state["running"] = True
    st.session_state["pending_run"] = {
        "dsl_path": str(target_dsl_path),
        "backend": backend,
        "ollama_model": ollama_model,
    }
    st.rerun()


def _execute_pending_pipeline() -> None:
    """Run the queued pipeline with live status while the control panel is hidden."""
    job = st.session_state.get("pending_run")
    if not job:
        st.session_state["running"] = False
        return

    target_dsl_path = Path(job["dsl_path"])
    active_backend = job["backend"]
    active_model = job["ollama_model"]
    auto_n = _auto_skeleton_budget(target_dsl_path, active_backend)
    cfg = PipelineConfig(
        dsl_path=target_dsl_path,
        n_samples=auto_n,
        backend=active_backend,
        ollama_model=active_model,
        max_depth=8,
        max_retries=1 if active_backend == "ollama" else 3,
        n_eval=4 if active_backend == "ollama" else 20,
    )

    with st.status(f"Generating dataset for `{target_dsl_path.name}`...", expanded=True) as status_box:
        prog_bar = st.progress(0.0, text="Stage: ingest")
        live_metrics = st.empty()
        stage_pct = {
            "ingest": 0.1,
            "sample": 0.3,
            "generate": 0.55,
            "export": 0.9,
            "eval": 0.95,
            "done": 1.0,
        }

        def on_progress(p: PipelineProgress) -> None:
            pct = stage_pct.get(p.stage, 0.5)
            if p.stage == "generate" and p.enriched_total > 0:
                pct = 0.30 + 0.55 * min(1.0, p.enriched_done / p.enriched_total)
                stage_txt = f"Stage: GENERATE + VERIFY ({p.enriched_done}/{p.enriched_total})"
            else:
                stage_txt = f"Stage: {p.stage.upper()}"
            prog_bar.progress(pct, text=stage_txt)
            live_metrics.caption(
                f"Generated Skeletons: {p.generated} | Accepted Skeletons: {p.accepted} | "
                f"Rejected Skeletons: {p.rejected} | Retried Skeletons: {p.retried} | Coverage: {p.coverage_pct:.1f}% | {p.elapsed_secs:.0f}s"
            )

        res = Pipeline(cfg, progress_callback=on_progress).run_sync()
        if res.success:
            status_box.update(
                label=f"Completed `{target_dsl_path.name}` in {res.progress.elapsed_secs:.1f}s!",
                state="complete",
                expanded=False,
            )
        else:
            status_box.update(label=f"Failed: {res.error}", state="error", expanded=True)

    st.session_state["result"] = res
    st.session_state["progress"] = {
        "stage": res.progress.stage,
        "generated": res.progress.generated,
        "accepted": res.progress.accepted,
        "rejected": res.progress.rejected,
        "retried": res.progress.retried,
        "coverage_pct": res.progress.coverage_pct,
        "reasons": dict(res.progress.rejection_reasons),
    }
    st.session_state["running"] = False
    st.session_state.pop("pending_run", None)
    st.session_state["just_finished"] = res.success
    st.rerun()


if st.session_state.get("running") and st.session_state.get("pending_run"):
    _execute_pending_pipeline()

if swap_clicked and not st.session_state["running"]:
    next_dsl = "sql_dsl" if st.session_state["dsl_choice"] == "cobol_dsl" else "cobol_dsl"
    st.session_state["dsl_choice"] = next_dsl
    st.session_state["pending_dsl_sync"] = next_dsl
    st.session_state["result"] = None
    st.session_state["progress"] = {}
    st.rerun()

if generate_clicked and dsl_path_str and not st.session_state["running"]:
    if dsl_path_str == "custom":
        custom_dir = _prepare_custom_dsl(uploaded_grammar, uploaded_spec, uploaded_seeds)
        if custom_dir is None:
            st.sidebar.error("Please upload both grammar.lark and spec.yaml.")
        else:
            _queue_pipeline(custom_dir)
    else:
        _queue_pipeline(Path(dsl_path_str))


# ── Main Header & KPI Strip ──────────────────────────────────────────────────
prog = st.session_state.get("progress") or {}
result: PipelineResult | None = st.session_state.get("result")

active_dsl = result.config.dsl_path.name if result else st.session_state.get("dsl_choice", "workflow_dsl")
active_backend = result.config.backend if result else backend
backend_pill = (
    '<span class="sim-badge">SIMULATED (MockClient)</span>'
    if active_backend == "mock"
    else f'<span class="badge-pass">LOCAL ({active_backend.upper()})</span>'
)
st.markdown(
    f'<div class="gf-eyebrow">100% Local · Grammar-Guided Synthetic Data Engine</div>'
    f'<div class="gf-header">'
    f'<h1 class="gf-title">GrammaForge</h1>'
    f'<span class="gf-dsl-pill">{active_dsl}</span>'
    f'{backend_pill}'
    f'</div>',
    unsafe_allow_html=True,
)
st.caption("Creates verified, 100%-private training datasets for custom languages — no hand-labeling needed.")

st.session_state.pop("just_finished", None)
if result and result.success:
    n_pairs = (result.export_result.get("n_train", 0) + result.export_result.get("n_val", 0)) if result.export_result else 0
    er = result.eval_result or {}
    if er and "error" not in er:
        accept_pct = er.get("prompt_b_semantic_pct", 0.0)
        n_eval = er.get("n_eval", 0)
        ai_label = "Ollama" if not er.get("is_simulated") else "Simulated AI"
        st.success(
            f"**{accept_pct:.1f}% of codes generated by {ai_label} (guided by 3 examples from our dataset) are accepted by `{active_dsl}`** "
            f"(tested on {n_eval} prompts · {n_pairs} training pairs ready in **Export**)."
        )
    else:
        st.success(f"Dataset ready — {n_pairs} training pairs available in **Export**.")

if st.session_state["running"]:
    st.info(f"Pipeline running — current stage: **{prog.get('stage', 'ingest').upper()}**")

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(f'<div class="kpi-shell"><div class="kpi-card"><div class="kpi-val">{prog.get("generated", 0)}</div><div class="kpi-lbl">Generated Skeletons</div></div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-shell"><div class="kpi-card"><div class="kpi-val kpi-val-accent">{prog.get("accepted", 0)}</div><div class="kpi-lbl">Accepted Skeletons</div></div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-shell"><div class="kpi-card"><div class="kpi-val">{prog.get("rejected", 0)}</div><div class="kpi-lbl">Rejected Skeletons</div></div></div>', unsafe_allow_html=True)
with k4:
    st.markdown(f'<div class="kpi-shell"><div class="kpi-card"><div class="kpi-val">{prog.get("retried", 0)}</div><div class="kpi-lbl">Retried Skeletons</div></div></div>', unsafe_allow_html=True)
with k5:
    cov = prog.get("coverage_pct", 0.0)
    st.markdown(f'<div class="kpi-shell"><div class="kpi-card"><div class="kpi-val kpi-val-accent">{cov:.1f}%</div><div class="kpi-lbl">Grammar Coverage</div></div></div>', unsafe_allow_html=True)

st.write("")

# ── Stateful Navigation (persists active view across widget clicks) ───────────
TAB_NAMES = [
    "Coverage",
    "Pipeline",
    "Samples",
    "Diversity",
    "Export",
    "Grammar & Spec",
]
active_tab = st.radio(
    "Navigation",
    TAB_NAMES,
    horizontal=True,
    key="active_tab",
    label_visibility="collapsed",
)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Coverage HERO
# ═══════════════════════════════════════════════════════════════════════════════
if active_tab == "Coverage":
    if result and result.coverage_report:
        cov_pct = prog.get("coverage_pct", 0.0)
        report = result.coverage_report
        items = sorted(report.items(), key=lambda x: (x[0].split(":")[0], int(x[0].split(":")[1])))
        keys = [k for k, _ in items]
        counts = [v for _, v in items]
        covered_alts = sum(1 for v in counts if v > 0)

        st.caption(f"Alternatives covered: **{covered_alts}/{len(keys)}** ({cov_pct:.1f}%) — Green = Hit, Red = Uncovered")

        rule_totals: dict[str, int] = {}
        for k, v in items:
            rname = k.split(":")[0]
            rule_totals[rname] = rule_totals.get(rname, 0) + v
        r_names = list(rule_totals.keys())
        r_vals = [rule_totals[r] for r in r_names]
        fig_rule = go.Figure(go.Bar(
            x=r_names,
            y=r_vals,
            marker_color=["#10b981" if v > 0 else "#f87171" for v in r_vals],
            hovertemplate="Rule %{x}: %{y} hits<extra></extra>",
        ))
        fig_rule.update_layout(
            title="Hits by Grammar Rule",
            paper_bgcolor="#0c0f16",
            plot_bgcolor="#131722",
            font_color="#e6edf3",
            height=360,
            margin=dict(t=45, b=70, l=40, r=10),
            xaxis={"tickangle": -40},
            yaxis_title="Hits",
        )
        st.plotly_chart(fig_rule, width="stretch")

        uncovered = [k for k, v in items if v == 0]
        if uncovered:
            with st.expander(f"Uncovered alternatives ({len(uncovered)})"):
                st.write(", ".join(f"`{u}`" for u in uncovered))
    else:
        st.info("Click **Generate** in the sidebar to compute live grammar coverage.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Pipeline Progress
# ═══════════════════════════════════════════════════════════════════════════════
elif active_tab == "Pipeline":
    stages_all = ["ingest", "sample", "generate", "export", "eval", "done"]
    current_stage = prog.get("stage", "idle")
    stage_idx = stages_all.index(current_stage) if current_stage in stages_all else -1

    cols = st.columns(len(stages_all))
    for i, (col, s) in enumerate(zip(cols, stages_all)):
        with col:
            if i < stage_idx or (current_stage == "done" and i == len(stages_all) - 1):
                st.success(f"✅ {s}")
            elif i == stage_idx:
                st.warning(f"⏳ {s}")
            else:
                st.info(f"⬜ {s}")

    if result:
        if result.success:
            st.success(f"✅ Run `{result.run_id}` completed in {result.progress.elapsed_secs:.1f}s (`{result.run_dir}`)")
            if result.progress.seed_failures:
                st.warning("Seed parse failures:")
                for sf in result.progress.seed_failures:
                    st.code(sf)
        else:
            st.error(f"❌ Pipeline failed: {result.error}")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Sample Browser (Accepted + Rejected)
# ═══════════════════════════════════════════════════════════════════════════════
elif active_tab == "Samples":
    if result and result.export_result:
        view_mode = st.radio(
            "Show",
            ["Accepted Samples", "Rejected Samples"],
            horizontal=True,
            key="samples_view_mode",
        )

        if view_mode == "Accepted Samples":
            jsonl_path = Path(result.export_result.get("alpaca_jsonl", ""))
            samples_data = []
            if jsonl_path.exists():
                with jsonl_path.open(encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            samples_data.append(json.loads(line))

            if samples_data:
                styles = sorted({s.get("metadata", {}).get("instruction_style", "terse") for s in samples_data})
                f_col1, f_col2 = st.columns([1, 2])
                with f_col1:
                    style_filter = st.selectbox("Filter by instruction style", ["All"] + styles, key="samples_style_filter")
                with f_col2:
                    search_q = st.text_input("Search instruction or program", placeholder="e.g. retry, SELECT, schedule...", key="samples_search_q")
                if style_filter != "All":
                    samples_data = [s for s in samples_data if s.get("metadata", {}).get("instruction_style") == style_filter]
                if search_q.strip():
                    q_low = search_q.strip().lower()
                    samples_data = [
                        s for s in samples_data
                        if q_low in s.get("instruction", "").lower() or q_low in s.get("output", "").lower()
                    ]

                # Group pairs by unique skeleton/program so each card shows 1 skeleton + all its pairs
                grouped: dict[str, list[dict]] = {}
                for s in samples_data:
                    prog_text = s.get("output", "")
                    grouped.setdefault(prog_text, []).append(s)
                skeleton_groups = list(grouped.items())

                page_size = 5
                total_skels = len(skeleton_groups)
                total_pairs = len(samples_data)
                page = st.number_input("Page", min_value=1, max_value=max(1, (total_skels - 1) // page_size + 1), value=1, key="samples_page")
                start = (page - 1) * page_size
                end = min(start + page_size, total_skels)
                st.caption(f"Showing skeletons {start+1}–{end} of {total_skels} ({total_pairs} total instruction pairs)")

                for i, (prog_text, pairs) in enumerate(skeleton_groups[start:end]):
                    first_meta = pairs[0].get("metadata", {})
                    checks = first_meta.get("checks", {})
                    badges = " ".join(
                        f'<span class="badge-pass">{k}</span>' if v else f'<span class="badge-fail">{k}</span>'
                        for k, v in checks.items()
                    )
                    sim_badge = '<span class="sim-badge">SIMULATED</span> ' if first_meta.get("is_simulated") else ""
                    preview = pairs[0].get("instruction", "")[:55]
                    with st.expander(
                        f"Skeleton #{start+i+1} ({len(pairs)} pairs) — {preview}",
                        expanded=(i == 0),
                    ):
                        st.markdown(f"{sim_badge}{badges}", unsafe_allow_html=True)
                        c_prog, c_pairs = st.columns([1, 1])
                        with c_prog:
                            st.markdown("**Verified Program (Skeleton)**")
                            st.code(prog_text, language="text")
                            st.caption(
                                f"depth={first_meta.get('ast_depth')} | "
                                f"tokens={first_meta.get('token_length')} | "
                                f"retries={first_meta.get('retries')}"
                            )
                        with c_pairs:
                            st.markdown(f"**Instruction Pairs ({len(pairs)})**")
                            for p_item in pairs:
                                p_style = p_item.get("metadata", {}).get("instruction_style", "")
                                st.markdown(f"**`[{p_style}]`** {p_item.get('instruction', '')}")
            else:
                st.warning("No accepted samples in this run.")
        else:
            reasons = prog.get("reasons", {})
            if reasons:
                summary_badges = " ".join(
                    f'<span class="badge-fail">{cause}: {cnt}</span>'
                    for cause, cnt in reasons.items()
                )
                st.markdown(f"**Rejection summary:** {summary_badges}", unsafe_allow_html=True)
                st.write("")
            rej_path = Path(result.export_result.get("rejected_jsonl", ""))
            rej_data = []
            if rej_path.exists():
                with rej_path.open(encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            rej_data.append(json.loads(line))
            if rej_data:
                st.caption(f"Showing first {min(20, len(rej_data))} of {len(rej_data)} rejected programs")
                for i, r in enumerate(rej_data[:20]):
                    with st.expander(f"Rejected #{i+1} [{r.get('category', 'error')}] — {r.get('error', '')[:70]}"):
                        st.markdown(f'<span class="badge-fail">❌ {r.get("category")}</span>', unsafe_allow_html=True)
                        st.error(r.get("error", ""))
                        st.code(r.get("program", ""), language="text")
            else:
                st.info("No rejected sample log found for this run.")
    else:
        st.info("Generate or load a run to browse samples.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Diversity Panel
# ═══════════════════════════════════════════════════════════════════════════════
elif active_tab == "Diversity":
    if result and result.export_result:
        report_path = Path(result.export_result.get("report", ""))
        jsonl_path = Path(result.export_result.get("alpaca_jsonl", ""))
        if report_path.exists() and jsonl_path.exists():
            report = json.loads(report_path.read_text(encoding="utf-8"))
            depths, lengths = [], []
            with jsonl_path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        m = json.loads(line).get("metadata", {})
                        depths.append(m.get("ast_depth", 0))
                        lengths.append(m.get("token_length", 0))

            d1, d2, d3, d4, d5 = st.columns(5)
            d1.metric("Unique Programs", report.get("unique_programs", 0))
            d2.metric("Unique Bigram Ratio", f"{report.get('unique_bigram_ratio', 0):.3f}")
            d3.metric("Avg AST Depth", report.get("ast_depth_avg", 0))
            d4.metric("Avg Token Length", report.get("token_len_avg", 0))
            d5.metric("Seed Idiom Alignment", f"{report.get('seed_idiom_alignment_pct', 100.0):.1f}%")

            q = report.get("quality", {}) or {}
            if q:
                q1, q2, q3, q4, q5 = st.columns(5)
                q1.metric("Instruction Precision", f"{q.get('instruction_precision_pct', 0):.1f}%",
                          help="Share of names/values an instruction mentions that exist in its paired response.")
                q2.metric("Generate Recall", f"{q.get('generate_instruction_recall_pct', 0):.1f}%",
                          help="Share of a program's identifiers/literals its generate-instruction specifies.")
                q3.metric("Construct Coverage (>=k)", f"{report.get('coverage_sufficient_pct', 0):.1f}%",
                          help=f"Grammar constructs with at least {report.get('coverage_min_hits', 1)} accepted examples.")
                q4.metric("Mean Pairwise Jaccard", f"{q.get('mean_pairwise_jaccard', 0):.3f}",
                          help="Token overlap between random program pairs (lower = more diverse).")
                q5.metric("Seed Vocabulary Share", f"{q.get('seed_vocab_share_pct', 0):.1f}%",
                          help="Identifiers/literals drawn from or recombined from the seed programs.")
                tasks = report.get("task_type_counts", {})
                if tasks:
                    fig_t = px.bar(x=list(tasks.keys()), y=list(tasks.values()), title="Task Mix",
                                   color_discrete_sequence=["#ef4444"], labels={"x": "Task", "y": "Pairs"})
                    fig_t.update_layout(paper_bgcolor="#0c0f16", plot_bgcolor="#131722", font_color="#e6edf3", height=300)
                    st.plotly_chart(fig_t, width="stretch")

            fig_d = px.histogram(x=depths, nbins=15, title="AST Depth Distribution", color_discrete_sequence=["#10b981"], labels={"x": "AST Depth", "y": "Count"})
            fig_d.update_layout(paper_bgcolor="#0c0f16", plot_bgcolor="#131722", font_color="#e6edf3", height=340)
            st.plotly_chart(fig_d, width="stretch")
        else:
            st.info("No diversity stats available for this run.")
    else:
        st.info("Generate a dataset to view diversity metrics.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Eval A vs B
# ═══════════════════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Export
# ═══════════════════════════════════════════════════════════════════════════════
elif active_tab == "Export":
    if result and result.export_result:
        er = result.export_result
        st.caption("Download your verified dataset in standard fine-tuning formats (90% train / 10% validation split).")

        # Bundle all available export files into a single ZIP for 1-click download
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for key in ("chat_jsonl", "alpaca_jsonl", "train", "val", "report", "rejected_jsonl"):
                p = Path(er.get(key, "")) if er.get(key) else None
                if p and p.exists():
                    zf.write(p, arcname=p.name)
        st.download_button(
            label="Download All Files (ZIP)",
            data=zip_buf.getvalue(),
            file_name=f"grammaforge_{result.run_id}.zip",
            mime="application/zip",
            type="primary",
            width="stretch",
        )
        st.write("")

        def _dl(label: str, path_str: str) -> None:
            p = Path(path_str) if path_str else None
            if p and p.exists():
                st.download_button(label=label, data=p.read_bytes(), file_name=p.name, mime="application/json", width="stretch")

        c1, c2 = st.columns(2)
        with c1:
            _dl("Download Chat JSONL", er.get("chat_jsonl", ""))
            _dl("Download Alpaca JSONL", er.get("alpaca_jsonl", ""))
        with c2:
            _dl("Download Train Split (90%)", er.get("train", ""))
            _dl("Download Val Split (10%)", er.get("val", ""))
        _dl("Download Full Run Report (JSON)", er.get("report", ""))
    else:
        st.info("Download buttons will appear here after generation.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 7 — Grammar & Spec Inspector
# ═══════════════════════════════════════════════════════════════════════════════
elif active_tab == "Grammar & Spec":
    inspect_dir = result.config.dsl_path if result else Path(f"examples/{st.session_state.get('dsl_choice', 'workflow_dsl')}")
    g_path = inspect_dir / "grammar.lark"
    s_path = inspect_dir / "spec.yaml"
    seeds_dir = inspect_dir / "seeds"

    st.caption(f"Inspecting `{inspect_dir}` — zero hardcoded language rules in engine.")
    c_gram, c_spec = st.columns(2)
    with c_gram:
        st.subheader("grammar.lark")
        if g_path.exists():
            st.code(g_path.read_text(encoding="utf-8"), language="text")
        else:
            st.info("No grammar.lark found.")
    with c_spec:
        st.subheader("spec.yaml")
        if s_path.exists():
            st.code(s_path.read_text(encoding="utf-8"), language="yaml")
        else:
            st.info("No spec.yaml found.")

    if seeds_dir.exists():
        seed_files = sorted([p for p in seeds_dir.iterdir() if p.is_file()])
        if seed_files:
            with st.expander(f"Seed Programs ({len(seed_files)} files)"):
                for sf in seed_files[:8]:
                    st.markdown(f"**`{sf.name}`**")
                    st.code(sf.read_text(encoding="utf-8"), language="text")

# Done — no polling rerun loop needed

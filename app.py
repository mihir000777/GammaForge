"""
app.py — GrammaForge Streamlit UI

Thread-safe architecture:
  Worker thread communicates ONLY via a Python queue.Queue stored in
  st.session_state["event_queue"]. The main Streamlit script drains the queue
  on each rerun — zero ScriptRunContext errors.
"""
from __future__ import annotations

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

from grammaforge.pipeline import Pipeline, PipelineConfig, PipelineProgress, PipelineResult
from grammaforge.llm.ollama_client import OllamaClient

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GrammaForge | Synthetic DSL Data Engine",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS (Space/Plus Jakarta Sans + JetBrains Mono, restrained slate + emerald) ──
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

  html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  }
  code, pre, .mono {
    font-family: 'JetBrains Mono', monospace !important;
  }

  .stApp {
    background-color: #0c0f16;
    color: #e6edf3;
  }
  .block-container {
    max-width: 1380px;
    padding-top: 2rem;
    padding-bottom: 3rem;
  }
  section[data-testid="stSidebar"] {
    background-color: #10141e;
    border-right: 1px solid #1d2433;
  }

  /* Header & Typography */
  h1, h2, h3 {
    color: #f0f4f8;
    letter-spacing: -0.025em;
    font-weight: 700;
  }
  .gf-header {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 4px;
  }
  .gf-title {
    font-size: 2rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    color: #f0f4f8;
    margin: 0;
    line-height: 1.1;
  }
  .gf-dsl-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    font-weight: 500;
    color: #10b981;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 6px;
    padding: 3px 10px;
  }

  /* KPI Cards */
  .kpi-card {
    background: #131722;
    border: 1px solid #1d2433;
    border-radius: 10px;
    padding: 16px 18px;
    text-align: left;
    transition: border-color 0.2s ease, transform 0.2s ease;
    box-shadow: 0 4px 16px rgba(6, 10, 18, 0.45);
  }
  .kpi-card:hover {
    border-color: #2d384d;
    transform: translateY(-1px);
  }
  .kpi-val {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 26px;
    font-weight: 600;
    color: #f0f4f8;
    line-height: 1.2;
    margin-bottom: 4px;
  }
  .kpi-val-accent { color: #10b981; }
  .kpi-lbl {
    font-size: 11px;
    font-weight: 600;
    color: #8b949e;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }

  /* Status & Confidentiality Badges */
  .badge-pass {
    background: rgba(16, 185, 129, 0.12); color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 5px; padding: 2px 8px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.02em;
  }
  .badge-fail {
    background: rgba(239, 68, 68, 0.12); color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.35);
    border-radius: 5px; padding: 2px 8px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.02em;
  }
  .sim-badge {
    background: rgba(245, 158, 11, 0.12); color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-radius: 5px; padding: 3px 10px; font-size: 11px; font-weight: 600;
    letter-spacing: 0.03em;
  }
  .conf-local {
    background: rgba(16, 185, 129, 0.08); color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 8px; padding: 8px 12px; font-size: 12px; font-weight: 500;
  }
  .conf-remote {
    background: rgba(245, 158, 11, 0.1); color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.32);
    border-radius: 8px; padding: 8px 12px; font-size: 12px; font-weight: 500;
  }

  /* Interactive Button Transitions */
  .stButton > button {
    transition: transform 0.15s ease, border-color 0.2s ease, background-color 0.2s ease !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
  }
  .stButton > button:active {
    transform: scale(0.98) !important;
  }

  /* Tabs refinement */
  .stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid #1d2433;
  }
  .stTabs [data-baseweb="tab"] {
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 500;
    color: #8b949e;
  }
  .stTabs [aria-selected="true"] {
    color: #f0f4f8 !important;
    border-bottom-color: #10b981 !important;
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
        "dsl_choice": "workflow_dsl",
        "dsl_select_widget": "workflow_dsl",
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

# Auto-load a pre-generated demo run on first visit if nothing is loaded yet
if st.session_state["result"] is None and not st.session_state["running"]:
    default_run = Path("runs/demo_workflow")
    if default_run.exists():
        loaded = _load_run_from_disk(default_run)
        if loaded:
            st.session_state["result"], st.session_state["progress"] = loaded


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### GrammaForge")
    st.caption("Grammar-guided synthetic data engine")
    st.divider()

    # DSL selector (applied via dsl_select_widget before widget instantiation)
    if "pending_dsl_sync" in st.session_state:
        st.session_state["dsl_select_widget"] = st.session_state.pop("pending_dsl_sync")
    dsl_options = {
        "workflow_dsl": "examples/workflow_dsl",
        "query_dsl": "examples/query_dsl",
        "Upload custom DSL": None,
    }
    dsl_choice = st.selectbox(
        "🗂 Select DSL",
        list(dsl_options.keys()),
        key="dsl_select_widget",
    )
    st.session_state["dsl_choice"] = dsl_choice

    uploaded_grammar = uploaded_spec = uploaded_seeds = None
    if dsl_choice == "Upload custom DSL":
        uploaded_grammar = st.file_uploader("grammar.lark", type=["lark"])
        uploaded_spec = st.file_uploader("spec.yaml", type=["yaml", "yml"])
        uploaded_seeds = st.file_uploader(
            "Seed programs (.wf, .qry, .txt, .dsl, .zip)",
            type=["wf", "qry", "txt", "dsl", "zip"],
            accept_multiple_files=True,
        )
        dsl_path_str = "custom" if (uploaded_grammar and uploaded_spec) else None
    else:
        dsl_path_str = dsl_options[dsl_choice]
        st.caption(f"📁 `{dsl_path_str}`")

    n_samples = st.slider(
        "📊 Skeleton budget (N)",
        min_value=10,
        max_value=250,
        value=50,
        step=10,
        help="Generates 2×N skeletons and up to 5×N instruction-program pairs.",
    )

    st.divider()

    # LLM backend
    backend_choice = st.radio(
        "🤖 LLM Backend",
        ["🔒 Local Mock (offline)", "🌐 Ollama (local)", "⚠️ OpenAI API (remote)"],
        index=0,
    )

    ollama_model = "llama3"
    if "Mock" in backend_choice:
        backend = "mock"
        st.markdown(
            '<div class="conf-local">🟢 Confidentiality: 100% Local (MockClient)</div>',
            unsafe_allow_html=True,
        )
    elif "Ollama" in backend_choice:
        backend = "ollama"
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
            f'<div class="conf-local">🟢 Confidentiality: 100% Local (Ollama · {ollama_model})</div>',
            unsafe_allow_html=True,
        )
    else:
        backend = "openai"
        st.markdown(
            '<div class="conf-remote">⚠️ Warning: Data leaves this machine to OpenAI API. '
            'Requires OPENAI_API_KEY & OPENAI_MODEL env vars.</div>',
            unsafe_allow_html=True,
        )

    st.divider()

    col_swap, col_gen = st.columns(2)
    with col_swap:
        swap_clicked = st.button(
            "🔄 Swap DSL",
            width="stretch",
            disabled=st.session_state["running"],
            help="Switch between workflow_dsl and query_dsl with zero code changes.",
        )
    with col_gen:
        generate_clicked = st.button(
            "🚀 Generate",
            width="stretch",
            type="primary",
            disabled=st.session_state["running"] or dsl_path_str is None,
        )

    # Load existing run selector
    runs_root = Path("runs")
    saved_runs = (
        sorted(
            [d.name for d in runs_root.iterdir() if d.is_dir() and (d / "report.json").exists()],
            reverse=True,
        )
        if runs_root.exists()
        else []
    )
    if saved_runs:
        st.divider()
        chosen_run = st.selectbox("📂 Load Saved Run", ["(current)"] + saved_runs)
        if chosen_run != "(current)" and st.button("Load Run", width="stretch"):
            loaded = _load_run_from_disk(runs_root / chosen_run)
            if loaded:
                st.session_state["result"], st.session_state["progress"] = loaded
                st.rerun()


# ── Trigger Swap or Generate ─────────────────────────────────────────────────
def _start_pipeline(target_dsl_path: Path) -> None:
    """Run the pipeline with live in-place Streamlit status & KPI updates (no rerun loop)."""
    cfg = PipelineConfig(
        dsl_path=target_dsl_path,
        n_samples=n_samples,
        backend=backend,
        ollama_model=ollama_model,
        max_depth=8,
        max_retries=3,
    )

    with st.status(f"⏳ Running GrammaForge on `{target_dsl_path.name}`...", expanded=True) as status_box:
        prog_bar = st.progress(0.0, text="Stage: ingest")
        live_metrics = st.empty()
        stage_pct = {
            "ingest": 0.1,
            "sample": 0.3,
            "enrich": 0.55,
            "verify": 0.75,
            "export": 0.9,
            "eval": 0.95,
            "done": 1.0,
        }

        def on_progress(p: PipelineProgress) -> None:
            pct = stage_pct.get(p.stage, 0.5)
            prog_bar.progress(pct, text=f"Stage: {p.stage.upper()}")
            live_metrics.caption(
                f"Generated: {p.generated} | Accepted: {p.accepted} | "
                f"Rejected: {p.rejected} | Retried: {p.retried} | Coverage: {p.coverage_pct:.1f}%"
            )

        res = Pipeline(cfg, progress_callback=on_progress).run_sync()
        if res.success:
            status_box.update(
                label=f"✅ Completed `{target_dsl_path.name}` in {res.progress.elapsed_secs:.1f}s!",
                state="complete",
                expanded=False,
            )
        else:
            status_box.update(label=f"❌ Failed: {res.error}", state="error", expanded=True)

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


if swap_clicked and not st.session_state["running"]:
    next_dsl = "query_dsl" if st.session_state["dsl_choice"] == "workflow_dsl" else "workflow_dsl"
    st.session_state["dsl_choice"] = next_dsl
    st.session_state["pending_dsl_sync"] = next_dsl
    _start_pipeline(Path(dsl_options[next_dsl]))
    st.rerun()

if generate_clicked and dsl_path_str and not st.session_state["running"]:
    if dsl_path_str == "custom":
        custom_dir = _prepare_custom_dsl(uploaded_grammar, uploaded_spec, uploaded_seeds)
        if custom_dir is None:
            st.sidebar.error("Please upload both grammar.lark and spec.yaml.")
        else:
            _start_pipeline(custom_dir)
    else:
        _start_pipeline(Path(dsl_path_str))


# ── Main Header & KPI Strip ──────────────────────────────────────────────────
prog = st.session_state.get("progress") or {}
result: PipelineResult | None = st.session_state.get("result")

active_dsl = result.config.dsl_path.name if result else st.session_state.get("dsl_choice", "workflow_dsl")
active_backend = result.config.backend if result else backend
backend_pill = (
    '<span class="sim-badge">SIMULATED (MockClient)</span>'
    if active_backend == "mock"
    else (
        f'<span class="badge-pass">🟢 LOCAL ({active_backend.upper()})</span>'
        if active_backend == "ollama"
        else '<span class="badge-fail">⚠️ REMOTE (OPENAI)</span>'
    )
)
st.markdown(
    f'<div class="gf-header">'
    f'<h1 class="gf-title">GrammaForge</h1>'
    f'<span class="gf-dsl-pill">{active_dsl}</span>'
    f'{backend_pill}'
    f'</div>',
    unsafe_allow_html=True,
)
st.caption("Grammar-guided, coverage-complete synthetic dataset engine for proprietary DSLs")

if st.session_state["running"]:
    st.info(f"Pipeline running — current stage: **{prog.get('stage', 'ingest').upper()}**")

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-val">{prog.get("generated", 0)}</div><div class="kpi-lbl">Generated</div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-val kpi-val-accent">{prog.get("accepted", 0)}</div><div class="kpi-lbl">Accepted</div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-val">{prog.get("rejected", 0)}</div><div class="kpi-lbl">Rejected</div></div>', unsafe_allow_html=True)
with k4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-val">{prog.get("retried", 0)}</div><div class="kpi-lbl">Retried</div></div>', unsafe_allow_html=True)
with k5:
    cov = prog.get("coverage_pct", 0.0)
    st.markdown(f'<div class="kpi-card"><div class="kpi-val kpi-val-accent">{cov:.1f}%</div><div class="kpi-lbl">Grammar Coverage</div></div>', unsafe_allow_html=True)

st.write("")

# ── Tabs ─────────────────────────────────────────────────────────────────────
tabs = st.tabs([
    "Coverage",
    "Pipeline",
    "Samples",
    "Diversity",
    "Rejections",
    "Eval (A vs B)",
    "Export",
    "Grammar & Spec",
])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Coverage HERO
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[0]:
    if result and result.coverage_report:
        cov_pct = prog.get("coverage_pct", 0.0)
        report = result.coverage_report
        items = sorted(report.items(), key=lambda x: (x[0].split(":")[0], int(x[0].split(":")[1])))
        keys = [k for k, _ in items]
        counts = [v for _, v in items]
        covered_alts = sum(1 for v in counts if v > 0)

        col_g, col_s = st.columns([1, 2])
        with col_g:
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number",
                value=cov_pct,
                title={"text": f"Alternatives Covered ({covered_alts}/{len(keys)})", "font": {"color": "#93c5fd", "size": 15}},
                gauge={
                    "axis": {"range": [0, 100], "tickcolor": "#93c5fd"},
                    "bar": {"color": "#10b981" if cov_pct >= 80 else "#fbbf24"},
                    "steps": [
                        {"range": [0, 50], "color": "#161b28"},
                        {"range": [50, 80], "color": "#1e293b"},
                        {"range": [80, 100], "color": "#064e3b"},
                    ],
                    "threshold": {"line": {"color": "white", "width": 2}, "value": 100},
                },
                number={"suffix": "%", "font": {"color": "#e6edf3"}},
            ))
            fig_gauge.update_layout(paper_bgcolor="#0c0f16", font_color="#e6edf3", height=270, margin=dict(t=45, b=15, l=35, r=35))
            st.plotly_chart(fig_gauge, width="stretch")

        with col_s:
            # Rule-level summary heatmap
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
                height=270,
                margin=dict(t=40, b=60, l=40, r=10),
                xaxis={"tickangle": -40},
            )
            st.plotly_chart(fig_rule, width="stretch")

        # Full per-alternative bar chart
        colors = ["#10b981" if v > 0 else "#f87171" for v in counts]
        fig_hm = go.Figure(go.Bar(
            x=keys,
            y=counts,
            marker_color=colors,
            hovertemplate="%{x}: %{y} hits<extra></extra>",
        ))
        fig_hm.update_layout(
            title="Per-Alternative Coverage Heatmap (Green = Hit, Red = Uncovered)",
            xaxis_title="Alternative (rule:index)",
            yaxis_title="Hits",
            paper_bgcolor="#0c0f16",
            plot_bgcolor="#131722",
            font_color="#e6edf3",
            height=340,
            xaxis={"tickangle": -45},
        )
        st.plotly_chart(fig_hm, width="stretch")

        uncovered = [k for k, v in items if v == 0]
        if uncovered:
            with st.expander(f"Uncovered alternatives ({len(uncovered)})"):
                st.write(", ".join(f"`{u}`" for u in uncovered))
    else:
        st.info("Click **Generate** in the sidebar to compute live grammar coverage.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Pipeline Progress
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[1]:
    stages_all = ["ingest", "sample", "enrich", "verify", "export", "eval", "done"]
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
with tabs[2]:
    if result and result.export_result:
        view_mode = st.radio("Show", ["✅ Accepted Samples", "❌ Rejected Samples"], horizontal=True)

        if view_mode == "✅ Accepted Samples":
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
                    style_filter = st.selectbox("Filter by instruction style", ["All"] + styles)
                with f_col2:
                    search_q = st.text_input("Search instruction or program", placeholder="e.g. retry, SELECT, schedule...")
                if style_filter != "All":
                    samples_data = [s for s in samples_data if s.get("metadata", {}).get("instruction_style") == style_filter]
                if search_q.strip():
                    q_low = search_q.strip().lower()
                    samples_data = [
                        s for s in samples_data
                        if q_low in s.get("instruction", "").lower() or q_low in s.get("output", "").lower()
                    ]

                page_size = 8
                total = len(samples_data)
                page = st.number_input("Page", min_value=1, max_value=max(1, (total - 1) // page_size + 1), value=1)
                start = (page - 1) * page_size
                end = min(start + page_size, total)
                st.caption(f"Showing {start+1}–{end} of {total} verified samples")

                for i, s in enumerate(samples_data[start:end]):
                    meta = s.get("metadata", {})
                    checks = meta.get("checks", {})
                    badges = " ".join(
                        f'<span class="badge-pass">✅ {k}</span>' if v else f'<span class="badge-fail">❌ {k}</span>'
                        for k, v in checks.items()
                    )
                    sim_badge = '<span class="sim-badge">SIMULATED</span> ' if meta.get("is_simulated") else ""
                    with st.expander(f"#{start+i+1} [{meta.get('instruction_style','')}] — {s.get('instruction','')[:70]}"):
                        st.markdown(f"{sim_badge}{badges}", unsafe_allow_html=True)
                        c_in, c_out = st.columns(2)
                        with c_in:
                            st.markdown("**Instruction**")
                            st.write(s.get("instruction", ""))
                        with c_out:
                            st.markdown("**Verified Program**")
                            st.code(s.get("output", ""), language="text")
                        st.caption(f"depth={meta.get('ast_depth')} | tokens={meta.get('token_length')} | retries={meta.get('retries')}")
            else:
                st.warning("No accepted samples in this run.")
        else:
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
with tabs[3]:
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

            d1, d2, d3, d4 = st.columns(4)
            d1.metric("Unique Programs", report.get("unique_programs", 0))
            d2.metric("Unique Bigram Ratio", f"{report.get('unique_bigram_ratio', 0):.3f}")
            d3.metric("Avg AST Depth", report.get("ast_depth_avg", 0))
            d4.metric("Avg Token Length", report.get("token_len_avg", 0))

            col1, col2 = st.columns(2)
            with col1:
                fig_d = px.histogram(x=depths, nbins=15, title="AST Depth Distribution", color_discrete_sequence=["#10b981"], labels={"x": "AST Depth", "y": "Count"})
                fig_d.update_layout(paper_bgcolor="#0c0f16", plot_bgcolor="#131722", font_color="#e6edf3")
                st.plotly_chart(fig_d, width="stretch")
            with col2:
                fig_l = px.histogram(x=lengths, nbins=15, title="Program Token Length Distribution", color_discrete_sequence=["#60a5fa"], labels={"x": "Tokens", "y": "Count"})
                fig_l.update_layout(paper_bgcolor="#0c0f16", plot_bgcolor="#131722", font_color="#e6edf3")
                st.plotly_chart(fig_l, width="stretch")

            style_counts = report.get("instruction_style_counts", {})
            if style_counts:
                fig_pie = px.pie(names=list(style_counts.keys()), values=list(style_counts.values()), title="Instruction Style Mix")
                fig_pie.update_layout(paper_bgcolor="#0c0f16", font_color="#e6edf3")
                st.plotly_chart(fig_pie, width="stretch")
        else:
            st.info("No diversity stats available for this run.")
    else:
        st.info("Generate a dataset to view diversity metrics.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Rejection Breakdown
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[4]:
    reasons = prog.get("reasons", {})
    if reasons:
        fig_rej = go.Figure(go.Bar(
            x=list(reasons.keys()),
            y=list(reasons.values()),
            marker_color="#f87171",
            text=list(reasons.values()),
            textposition="outside",
        ))
        fig_rej.update_layout(
            title="Rejection Breakdown by Cause",
            xaxis_title="Cause",
            yaxis_title="Count",
            paper_bgcolor="#0c0f16",
            plot_bgcolor="#131722",
            font_color="#e6edf3",
            height=380,
        )
        st.plotly_chart(fig_rej, width="stretch")
    else:
        st.info("No rejections recorded yet.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 6 — Eval A vs B
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[5]:
    if result and result.eval_result and "error" not in result.eval_result:
        er = result.eval_result
        is_sim = er.get("is_simulated", False)
        if is_sim:
            st.markdown('<span class="sim-badge">⚠ SIMULATED (MockClient) — Run with Ollama or OpenAI for real LLM headline metrics</span>', unsafe_allow_html=True)
            st.write("")

        delta_syn = er.get("prompt_b_syntax_pct", 0) - er.get("prompt_a_syntax_pct", 0)
        delta_sem = er.get("prompt_b_semantic_pct", 0) - er.get("prompt_a_semantic_pct", 0)

        e1, e2, e3 = st.columns(3)
        e1.metric("Prompt A (Plain) Syntax", f"{er.get('prompt_a_syntax_pct', 0):.1f}%")
        e2.metric("Prompt B (Few-Shot) Syntax", f"{er.get('prompt_b_syntax_pct', 0):.1f}%", delta=f"+{delta_syn:.1f}%")
        e3.metric("Prompt B Semantic", f"{er.get('prompt_b_semantic_pct', 0):.1f}%", delta=f"+{delta_sem:.1f}%")

        fig_eval = go.Figure()
        cats = ["Syntax Valid %", "Semantic Valid %"]
        fig_eval.add_trace(go.Bar(name="Prompt A (Grammar Desc Only)", x=cats, y=[er.get("prompt_a_syntax_pct", 0), er.get("prompt_a_semantic_pct", 0)], marker_color="#f87171"))
        fig_eval.add_trace(go.Bar(name="Prompt B (Few-Shot Verified)", x=cats, y=[er.get("prompt_b_syntax_pct", 0), er.get("prompt_b_semantic_pct", 0)], marker_color="#10b981"))
        fig_eval.update_layout(
            title="Held-Out Val Evaluation: Prompt A vs Prompt B" + (" [SIMULATED]" if is_sim else ""),
            barmode="group",
            yaxis={"title": "% Valid", "range": [0, 110]},
            paper_bgcolor="#0c0f16",
            plot_bgcolor="#131722",
            font_color="#e6edf3",
            height=380,
        )
        st.plotly_chart(fig_eval, width="stretch")
        st.caption(f"Evaluated on {er.get('n_eval', 0)} held-out val instructions; few-shot examples retrieved from train split only.")
    else:
        st.info("Eval results will appear here once a run completes.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 7 — Export
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[6]:
    if result and result.export_result:
        er = result.export_result

        def _dl(label: str, path_str: str) -> None:
            p = Path(path_str) if path_str else None
            if p and p.exists():
                st.download_button(label=label, data=p.read_bytes(), file_name=p.name, mime="application/json", width="stretch")

        c1, c2 = st.columns(2)
        with c1:
            _dl("⬇️ Download Chat JSONL", er.get("chat_jsonl", ""))
            _dl("⬇️ Download Alpaca JSONL", er.get("alpaca_jsonl", ""))
        with c2:
            _dl("⬇️ Download Train Split (90%)", er.get("train", ""))
            _dl("⬇️ Download Val Split (10%)", er.get("val", ""))
        _dl("📋 Download Full Run Report (JSON)", er.get("report", ""))
    else:
        st.info("Download buttons will appear here after generation.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 8 — Grammar & Spec Inspector
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[7]:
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

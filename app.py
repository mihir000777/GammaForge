"""
app.py — GrammaForge Streamlit UI

Panels:
  Sidebar    : DSL selector, N samples, LLM backend, confidentiality badge, Generate
  Pipeline   : Live stage progress, counters
  Coverage   : HERO heatmap + coverage % gauge + unreachable rules
  Samples    : Paginated instruction+program browser with PASS/FAIL badges
  Diversity  : AST depth hist, length hist, n-gram ratio, style pie
  Rejections : Rejection breakdown bar chart
  Eval       : A vs B bar chart (labeled SIMULATED for mock backend)
  Export     : Download buttons for all output files
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from pathlib import Path

import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GrammaForge",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .stApp { background: #0f1117; color: #e8eaed; }
  .metric-card {
    background: #1e2130; border-radius: 10px; padding: 16px;
    border: 1px solid #2d3148; text-align: center;
  }
  .badge-pass { background:#1a4731; color:#4ade80; border-radius:4px; padding:2px 8px; font-size:12px; }
  .badge-fail { background:#4a1a1a; color:#f87171; border-radius:4px; padding:2px 8px; font-size:12px; }
  .simulated-label { background:#2d2d00; color:#fbbf24; border-radius:4px;
                     padding:3px 10px; font-size:12px; font-weight:600; }
  h1, h2, h3 { color: #93c5fd; }
  .stTab [data-baseweb="tab"] { font-size: 14px; }
</style>
""", unsafe_allow_html=True)

# ── State helpers ────────────────────────────────────────────────────────────
def _init_state() -> None:
    defaults = {
        "running": False,
        "result": None,
        "progress": None,
        "log": [],
        "run_id": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/grammar.png", width=60)
    st.title("GrammaForge")
    st.caption("Grammar-guided synthetic data engine")
    st.divider()

    # DSL selector
    dsl_options = {
        "workflow_dsl": "examples/workflow_dsl",
        "query_dsl":    "examples/query_dsl",
        "Upload custom DSL": None,
    }
    dsl_choice = st.selectbox("🗂 Select DSL", list(dsl_options.keys()), key="dsl_choice")

    if dsl_choice == "Upload custom DSL":
        uploaded_grammar = st.file_uploader("grammar.lark", type=["lark"])
        uploaded_spec    = st.file_uploader("spec.yaml",    type=["yaml", "yml"])
        uploaded_seeds   = st.file_uploader("Seeds (zip)",  type=["zip"])
        dsl_path_str = None
        st.info("Upload all three files, then click Generate.")
    else:
        dsl_path_str = dsl_options[dsl_choice]
        st.caption(f"📁 `{dsl_path_str}`")

    st.divider()

    # Sample count
    n_samples = st.slider("📊 Target samples", min_value=20, max_value=500, value=100, step=10)

    st.divider()

    # LLM backend
    backend_choice = st.radio(
        "🤖 LLM Backend",
        ["🔒 Local Mock (offline)", "🌐 Ollama (local)", "⚠️ OpenAI API (remote)"],
        index=0,
        key="backend_radio",
    )

    if "Mock" in backend_choice:
        backend = "mock"
        st.markdown("🟢 **Confidentiality:** Data stays local — MockClient")
        is_local = True
    elif "Ollama" in backend_choice:
        backend = "ollama"
        ollama_model = st.text_input("Ollama model", value=os.environ.get("OLLAMA_MODEL", "llama3"))
        st.markdown("🟢 **Confidentiality:** Data stays local — Ollama")
        is_local = True
    else:
        backend = "openai"
        st.markdown(
            "🟡 **Confidentiality Warning:** Programs will be sent to OpenAI. "
            "Do NOT use with proprietary code.",
            unsafe_allow_html=False,
        )
        is_local = False

    st.divider()

    # Swap Language shortcut
    if st.button("🔄 Swap Language", use_container_width=True):
        # Toggle between the two built-in DSLs
        current = st.session_state.get("dsl_choice", "workflow_dsl")
        st.session_state["dsl_choice"] = (
            "query_dsl" if current == "workflow_dsl" else "workflow_dsl"
        )
        st.rerun()

    generate_clicked = st.button(
        "🚀 Generate Dataset",
        use_container_width=True,
        type="primary",
        disabled=st.session_state["running"] or dsl_path_str is None,
    )

# ── Launch pipeline in background thread ─────────────────────────────────────
if generate_clicked and dsl_path_str and not st.session_state["running"]:
    st.session_state["running"] = True
    st.session_state["result"]  = None
    st.session_state["log"]     = []

    from grammaforge.pipeline import Pipeline, PipelineConfig

    cfg = PipelineConfig(
        dsl_path=Path(dsl_path_str),
        n_samples=n_samples,
        backend=backend,
        ollama_model=locals().get("ollama_model", "llama3"),
        max_depth=12,
        max_retries=3,
    )

    def _run_pipeline(cfg: PipelineConfig) -> None:
        def on_progress(p) -> None:
            st.session_state["progress"] = {
                "stage":        p.stage,
                "generated":    p.generated,
                "accepted":     p.accepted,
                "rejected":     p.rejected,
                "retried":      p.retried,
                "coverage_pct": p.coverage_pct,
                "reasons":      p.rejection_reasons,
            }

        pipeline = Pipeline(cfg, progress_callback=on_progress)
        result = pipeline.run_sync()
        st.session_state["result"]  = result
        st.session_state["running"] = False
        st.session_state["run_id"]  = result.run_id

    t = threading.Thread(target=_run_pipeline, args=(cfg,), daemon=True)
    t.start()
    st.rerun()

# ── Auto-refresh while running ───────────────────────────────────────────────
if st.session_state["running"]:
    time.sleep(0.5)
    st.rerun()

# ── Main content ─────────────────────────────────────────────────────────────
st.title("🔬 GrammaForge")
st.caption("Grammar-guided synthetic data engine for proprietary DSLs · CodeRed'26")

tabs = st.tabs(["🚀 Pipeline", "🗺️ Coverage", "📋 Samples", "📊 Diversity", "❌ Rejections", "🔬 Eval", "💾 Export"])

prog = st.session_state.get("progress") or {}
result = st.session_state.get("result")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Pipeline progress
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[0]:
    if st.session_state["running"]:
        st.info(f"⏳ Running stage: **{prog.get('stage', '...')}**")

    stages_all = ["ingest", "sample", "enrich", "verify", "export", "eval", "done"]
    current_stage = prog.get("stage", "idle")
    stage_idx = stages_all.index(current_stage) if current_stage in stages_all else -1

    cols = st.columns(len(stages_all))
    for i, (col, s) in enumerate(zip(cols, stages_all)):
        with col:
            if i < stage_idx:
                st.success(f"✅ {s}")
            elif i == stage_idx:
                st.warning(f"⏳ {s}")
            else:
                st.info(f"⬜ {s}")

    st.divider()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Generated", prog.get("generated", 0))
    with c2:
        st.metric("Accepted", prog.get("accepted", 0))
    with c3:
        st.metric("Rejected", prog.get("rejected", 0))
    with c4:
        st.metric("Retried", prog.get("retried", 0))

    if prog.get("accepted", 0) + prog.get("rejected", 0) > 0:
        total = prog["accepted"] + prog["rejected"]
        acc_rate = prog["accepted"] / total * 100
        st.metric("Acceptance Rate", f"{acc_rate:.1f}%")

    if result:
        if result.success:
            st.success(f"✅ Pipeline complete! Run ID: `{result.run_id}`")
        else:
            st.error(f"❌ Pipeline failed: {result.error}")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Coverage HERO
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[1]:
    if result and result.coverage_report:
        cov_pct = prog.get("coverage_pct", 0.0)

        # Gauge
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=cov_pct,
            title={"text": "Grammar Coverage %", "font": {"color": "#93c5fd"}},
            gauge={
                "axis":  {"range": [0, 100], "tickcolor": "#93c5fd"},
                "bar":   {"color": "#4ade80" if cov_pct >= 80 else "#fbbf24"},
                "steps": [
                    {"range": [0,  50],  "color": "#1e2130"},
                    {"range": [50, 80],  "color": "#1e3148"},
                    {"range": [80, 100], "color": "#1e4131"},
                ],
                "threshold": {"line": {"color": "white", "width": 2}, "value": 100},
            },
            number={"suffix": "%", "font": {"color": "#e8eaed"}},
        ))
        fig_gauge.update_layout(
            paper_bgcolor="#0f1117", font_color="#e8eaed", height=250
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

        # Heatmap bar chart
        report = result.coverage_report
        items = sorted(report.items(), key=lambda x: (x[0].split(":")[0], int(x[0].split(":")[1])))
        keys   = [k for k, _ in items]
        counts = [v for _, v in items]
        colors = ["#4ade80" if v > 0 else "#f87171" for v in counts]

        fig_hm = go.Figure(go.Bar(
            x=keys, y=counts,
            marker_color=colors,
            hovertemplate="%{x}: %{y} hits<extra></extra>",
        ))
        fig_hm.update_layout(
            title="Rule Alternative Hit Counts",
            xaxis_title="Alternative (rule:index)",
            yaxis_title="Hits",
            paper_bgcolor="#0f1117",
            plot_bgcolor="#1e2130",
            font_color="#e8eaed",
            height=400,
            xaxis={"tickangle": -45},
        )
        st.plotly_chart(fig_hm, use_container_width=True)

        # Unreachable rules
        if result.progress.seed_failures:
            st.warning("**Seed parse failures:**")
            for f in result.progress.seed_failures:
                st.code(f)
    else:
        st.info("Generate a dataset to see the coverage heatmap.")
        st.markdown("""
        The **Coverage HERO** will show:
        - A gauge showing % of grammar alternatives covered
        - A bar chart coloured 🟢 (hit) / 🔴 (never hit) for every rule alternative
        """)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Sample Browser
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[2]:
    if result and result.export_result:
        jsonl_path = Path(result.export_result.get("alpaca_jsonl", ""))
        if jsonl_path.exists():
            samples_data = []
            with jsonl_path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        try:
                            samples_data.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass

            page_size = 10
            total = len(samples_data)
            page = st.number_input("Page", min_value=1, max_value=max(1, (total // page_size) + 1), value=1)
            start = (page - 1) * page_size
            end   = min(start + page_size, total)

            st.caption(f"Showing samples {start+1}–{end} of {total}")
            for i, s in enumerate(samples_data[start:end]):
                checks = s.get("metadata", {}).get("checks", {})
                badges = " ".join(
                    f'<span class="badge-pass">✅ {k}</span>' if v else f'<span class="badge-fail">❌ {k}</span>'
                    for k, v in checks.items()
                )
                is_sim = s.get("metadata", {}).get("is_simulated", False)
                sim_label = '<span class="simulated-label">SIMULATED</span> ' if is_sim else ""
                with st.expander(f"Sample {start+i+1} — {s.get('instruction','')[:60]}"):
                    st.markdown(f"{sim_label}{badges}", unsafe_allow_html=True)
                    st.markdown("**Instruction:**")
                    st.write(s.get("instruction", ""))
                    st.markdown("**Program:**")
                    st.code(s.get("output", ""), language="text")
                    meta = s.get("metadata", {})
                    st.caption(
                        f"depth={meta.get('ast_depth')}  "
                        f"tokens={meta.get('token_length')}  "
                        f"style={meta.get('instruction_style')}  "
                        f"retries={meta.get('retries')}"
                    )
        else:
            st.warning("JSONL file not found — run pipeline first.")
    else:
        st.info("Generate a dataset to browse samples here.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Diversity Panel
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[3]:
    if result and result.export_result:
        report_path = Path(result.export_result.get("report", ""))
        if report_path.exists():
            report = json.loads(report_path.read_text())

            col1, col2 = st.columns(2)
            with col1:
                # AST depth distribution — load from JSONL
                jsonl_path = Path(result.export_result.get("alpaca_jsonl", ""))
                if jsonl_path.exists():
                    depths, lengths = [], []
                    with jsonl_path.open() as f:
                        for line in f:
                            if line.strip():
                                try:
                                    r = json.loads(line)
                                    m = r.get("metadata", {})
                                    depths.append(m.get("ast_depth", 0))
                                    lengths.append(m.get("token_length", 0))
                                except Exception:
                                    pass

                    fig_d = px.histogram(
                        x=depths, nbins=20,
                        title="AST Depth Distribution",
                        color_discrete_sequence=["#4ade80"],
                        labels={"x": "AST Depth", "y": "Count"},
                    )
                    fig_d.update_layout(paper_bgcolor="#0f1117", plot_bgcolor="#1e2130",
                                        font_color="#e8eaed")
                    st.plotly_chart(fig_d, use_container_width=True)

            with col2:
                if jsonl_path.exists() and lengths:
                    fig_l = px.histogram(
                        x=lengths, nbins=20,
                        title="Token Length Distribution",
                        color_discrete_sequence=["#60a5fa"],
                        labels={"x": "Token Length", "y": "Count"},
                    )
                    fig_l.update_layout(paper_bgcolor="#0f1117", plot_bgcolor="#1e2130",
                                        font_color="#e8eaed")
                    st.plotly_chart(fig_l, use_container_width=True)

            # Instruction style pie
            style_counts = report.get("instruction_style_counts", {})
            if style_counts:
                fig_pie = px.pie(
                    names=list(style_counts.keys()),
                    values=list(style_counts.values()),
                    title="Instruction Style Mix",
                    color_discrete_sequence=px.colors.qualitative.Set3,
                )
                fig_pie.update_layout(paper_bgcolor="#0f1117", font_color="#e8eaed")
                st.plotly_chart(fig_pie, use_container_width=True)

            # Key diversity metrics
            st.divider()
            d1, d2, d3 = st.columns(3)
            with d1:
                st.metric("Unique Programs", report.get("unique_programs", "?"))
            with d2:
                st.metric("Unique Bigram Ratio", f"{report.get('unique_bigram_ratio', 0):.3f}")
            with d3:
                st.metric("Avg AST Depth", report.get("ast_depth_avg", "?"))
    else:
        st.info("Generate a dataset to see diversity statistics.")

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
            xaxis_title="Rejection Reason",
            yaxis_title="Count",
            paper_bgcolor="#0f1117",
            plot_bgcolor="#1e2130",
            font_color="#e8eaed",
            height=400,
        )
        st.plotly_chart(fig_rej, use_container_width=True)

        total_rej = sum(reasons.values())
        for reason, count in sorted(reasons.items(), key=lambda x: -x[1]):
            st.metric(reason, count, delta=f"{count/max(total_rej,1)*100:.1f}%")
    else:
        st.info("Rejection data will appear here during/after generation.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 6 — Eval A vs B
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[5]:
    if result and result.eval_result:
        er = result.eval_result
        is_sim = er.get("is_simulated", False)

        if is_sim:
            st.markdown(
                '<span class="simulated-label">⚠ SIMULATED — Run with real backend for headline metrics</span>',
                unsafe_allow_html=True,
            )
            st.caption("MockClient produces deterministic synthetic responses. These numbers are illustrative only.")

        fig_eval = go.Figure()
        categories = ["Syntax Valid %", "Semantic Valid %"]
        fig_eval.add_trace(go.Bar(
            name="Prompt A (grammar desc only)",
            x=categories,
            y=[er.get("prompt_a_syntax_pct", 0), er.get("prompt_a_semantic_pct", 0)],
            marker_color="#f87171",
        ))
        fig_eval.add_trace(go.Bar(
            name="Prompt B (few-shot from dataset)",
            x=categories,
            y=[er.get("prompt_b_syntax_pct", 0), er.get("prompt_b_semantic_pct", 0)],
            marker_color="#4ade80",
        ))
        fig_eval.update_layout(
            title="Eval: Prompt A vs Prompt B" + (" [SIMULATED]" if is_sim else ""),
            barmode="group",
            yaxis={"title": "% Valid", "range": [0, 110]},
            paper_bgcolor="#0f1117",
            plot_bgcolor="#1e2130",
            font_color="#e8eaed",
            legend={"bgcolor": "#1e2130"},
            height=400,
        )
        st.plotly_chart(fig_eval, use_container_width=True)

        st.caption(f"Evaluated on {er.get('n_eval', '?')} held-out val instructions. "
                   f"Few-shot examples drawn from train split only.")
    else:
        st.info("Eval results will appear here after generation completes.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 7 — Export / Download
# ═══════════════════════════════════════════════════════════════════════════════
with tabs[6]:
    if result and result.export_result:
        er = result.export_result

        def _download_btn(label: str, path_str: str, mime: str = "application/json") -> None:
            p = Path(path_str) if path_str else None
            if p and p.exists():
                data = p.read_bytes()
                st.download_button(label=label, data=data, file_name=p.name, mime=mime)
            else:
                st.warning(f"{label}: file not found")

        c1, c2 = st.columns(2)
        with c1:
            _download_btn("⬇️ Chat JSONL (OpenAI format)",  er.get("chat_jsonl", ""),  "application/json")
            _download_btn("⬇️ Alpaca JSONL",               er.get("alpaca_jsonl", ""), "application/json")
        with c2:
            _download_btn("⬇️ Train split",  er.get("train", ""),  "application/json")
            _download_btn("⬇️ Val split",    er.get("val", ""),    "application/json")

        st.divider()
        _download_btn("📋 Full Run Report (JSON)", er.get("report", ""), "application/json")

        # Print key stats
        if er.get("report"):
            report = json.loads(Path(er["report"]).read_text())
            st.json({
                "total_samples":    report.get("total_samples"),
                "n_train":          report.get("n_train"),
                "n_val":            report.get("n_val"),
                "unique_programs":  report.get("unique_programs"),
                "coverage_pct":     report.get("coverage_pct"),
                "ast_depth_avg":    report.get("ast_depth_avg"),
                "unique_bigram_ratio": report.get("unique_bigram_ratio"),
            })
    else:
        st.info("Download buttons will appear here after generation completes.")

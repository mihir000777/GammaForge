"""
tests/test_ui.py — Headless Streamlit UI judge tests using AppTest.
Verifies app.py renders cleanly, loads saved runs, and runs Swap DSL & Generate
without ScriptRunContext or runtime exceptions.
"""
from __future__ import annotations

from pathlib import Path
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_initial_load_no_exceptions():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception, f"UI raised exception on initial load: {at.exception}"
    assert at.session_state["result"] is not None
    assert at.session_state["result"].success


def test_app_swap_dsl_runs_cleanly():
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception

    # Click "Swap DSL" button in sidebar
    swap_btns = [b for b in at.sidebar.button if "Swap" in b.label]
    assert swap_btns, "Swap DSL button not found in sidebar"
    swap_btns[0].click().run()

    assert not at.exception, f"UI raised exception during Swap DSL: {at.exception}"
    res = at.session_state["result"]
    assert res is not None and res.success, f"Swap DSL pipeline failed: {getattr(res, 'error', None)}"
    assert res.config.dsl_path.name == "query_dsl"
    assert res.progress.accepted > 0


def test_app_generate_runs_cleanly():
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception

    gen_btns = [b for b in at.sidebar.button if "Generate" in b.label]
    assert gen_btns, "Generate button not found in sidebar"
    gen_btns[0].click().run()

    assert not at.exception, f"UI raised exception during Generate: {at.exception}"
    res = at.session_state["result"]
    assert res is not None and res.success
    assert res.progress.accepted > 0

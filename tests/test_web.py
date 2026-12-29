"""
tests/test_web.py - the live website API (grammaforge/web.py), offline backend only.
"""
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from grammaforge import web


@pytest.fixture(scope="module")
def base(monkeypatch_module=None):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _req(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read() or b"{}"
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:   # static-file errors are HTML
            return e.code, {"raw": raw.decode("utf-8", "replace")}


def _wait(base, job_id, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        _, j = _req(f"{base}/api/jobs/{job_id}")
        if j["status"] != "running":
            return j
        time.sleep(0.3)
    raise AssertionError("job did not finish")


def test_health_and_languages(base):
    code, h = _req(f"{base}/api/health")
    assert code == 200 and h["ok"] and "available" in h["ollama"]
    code, langs = _req(f"{base}/api/languages")
    assert {"cobol_dsl", "sql_dsl"} <= {l["id"] for l in langs["languages"]}


def test_offline_run_produces_verified_dataset(base):
    code, r = _req(f"{base}/api/run", {"dsl": "sql_dsl", "n": 8, "backend": "mock", "seed": 1})
    assert code == 202
    job = _wait(base, r["id"])
    assert job["status"] == "done", job["error"]
    assert job["result"]["pairs"] > 0 and job["result"]["precision"] == 100.0
    assert job["samples"]
    with urllib.request.urlopen(f"{base}/api/jobs/{r['id']}/files/train.jsonl") as f:
        assert f.status == 200 and f.read().strip()
    # one-click export: a real ZIP with every dataset file
    import io, zipfile
    with urllib.request.urlopen(f"{base}/api/jobs/{r['id']}/export.zip") as f:
        assert f.headers["Content-Type"] == "application/zip"
        names = set(zipfile.ZipFile(io.BytesIO(f.read())).namelist())
    assert {"dataset_chat.jsonl", "dataset_alpaca.jsonl", "train.jsonl", "val.jsonl", "DATASET_CARD.md"} <= names


def test_missing_static_file_is_a_clean_404(base):
    code, _ = _req(f"{base}/favicon.ico")
    assert code == 404
    with urllib.request.urlopen(f"{base}/") as f:   # server still healthy afterwards
        assert f.status == 200


def test_custom_language_and_bad_inputs(base):
    custom = {
        "grammar": 'start: item+\nitem: "set" NAME "=" INT ";"\nNAME: /[a-z]+/\nINT: /[0-9]+/\n%ignore /\\s+/',
        "spec": "name: tiny\nsemantic_rules:\n  - type: unique_names\n    node: item\n    field: NAME\n",
        "seeds": ["set a = 1 ;\nset b = 2 ;", "set x = 10 ;", "set speed = 4 ;\nset gear = 2 ;"],
    }
    code, r = _req(f"{base}/api/run", {"custom": custom, "n": 5, "backend": "mock"})
    assert code == 202
    assert _wait(base, r["id"])["status"] == "done"

    code, e = _req(f"{base}/api/run", {"custom": {**custom, "grammar": "start: foo"}, "n": 5, "backend": "mock"})
    assert code == 400 and "Grammar" in e["error"]
    code, e = _req(f"{base}/api/run", {"dsl": "../app", "n": 5, "backend": "mock"})
    assert code == 400
    code, _ = _req(f"{base}/api/jobs/{r['id']}/files/..%2Fapp.py")
    assert code == 404


def test_voice_booth_take_roundtrip(base, tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setattr(web, "VOICE_DIR", tmp_path / "voice")
    clip = tmp_path / "take.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=0.7",
                    "-f", "lavfi", "-i", "sine=frequency=300:duration=1.2:sample_rate=48000",
                    "-filter_complex", "[0][1]concat=n=2:v=0:a=1", str(clip)], check=True)
    req = urllib.request.Request(f"{base}/api/booth/take/intro/0", data=clip.read_bytes(),
                                 headers={"Content-Type": "audio/wav"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        dur = json.loads(r.read())["duration"]
    assert 1.0 < dur < 1.6          # leading silence trimmed
    code, lines = _req(f"{base}/api/booth/lines")
    assert any(l["scene"] == "intro" and l["i"] == 0 and l["recorded"] for l in lines["lines"])
    code, _ = _req(f"{base}/api/booth/take/nosuch/0", {"x": 1})
    assert code == 404


def test_share_mode_blocks_owner_tools(base, monkeypatch):
    monkeypatch.setattr(web, "PUBLIC", True)
    code, _ = _req(f"{base}/api/booth/lines")
    assert code == 403
    code, _ = _req(f"{base}/api/booth/take/intro/0/delete", {"x": 1})
    assert code == 403
    code, _ = _req(f"{base}/booth.html")
    assert code == 403
    code, h = _req(f"{base}/api/health")
    assert code == 200


@pytest.mark.parametrize("spec,expected", [
    ("name: t\nsemantic_rules:\n  - type: uniqe_names\n", "Spec has a problem: unknown semantic rule type(s): 'uniqe_names'"),
    ("name: [unclosed", "Spec is not valid YAML"),
])
def test_custom_spec_error_names_the_real_problem(base, spec, expected):
    custom = {"grammar": 'start: "a"', "spec": spec, "seeds": ["a", "a"]}
    code, e = _req(f"{base}/api/run", {"custom": custom, "n": 5, "backend": "mock"})
    assert code == 400 and e["error"].startswith(expected), e
    assert "_custom_" not in e["error"]   # no server path in the message

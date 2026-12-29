"""
grammaforge/web.py - local web server: the showcase site + a live pipeline API.

    python -m grammaforge.web            # http://127.0.0.1:8765
    python -m grammaforge.web --port 9000

Endpoints (JSON):
    GET  /api/health                  server + Ollama status and installed models
    GET  /api/languages               built-in example languages
    POST /api/run                     start a job  {dsl | custom, n, backend, model}
    GET  /api/jobs/<id>               live progress, then metrics + samples
    POST /api/jobs/<id>/cancel        stop a running job
    GET  /api/jobs/<id>/files/<name>  download a dataset file

Everything stays on this machine: the server binds to 127.0.0.1 and the only
LLM it talks to is the local Ollama daemon. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import threading
import time
import traceback
import uuid
from dataclasses import asdict
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
EXAMPLES = ROOT / "examples"

LIMITS = {"mock": 200, "ollama": 25}
MAX_BODY = 256 * 1024
# Share mode (--public): for exposing the site through a tunnel. Owner-only tools
# (the voice booth, which can upload and delete narration files) are switched off
# and runs are smaller so one visitor cannot tie the machine up.
PUBLIC = False
PUBLIC_LIMITS = {"mock": 60, "ollama": 8}
PRIVATE_PATHS = ("/api/booth", "/booth.html")


def blocked(path: str) -> bool:
    return PUBLIC and path.startswith(PRIVATE_PATHS)
DOWNLOADS = {"dataset_chat.jsonl", "dataset_alpaca.jsonl", "train.jsonl", "val.jsonl",
             "report.json", "rejected.jsonl", "DATASET_CARD.md"}

JOBS: dict[str, dict] = {}
LOCK = threading.Lock()


class Cancelled(Exception):
    pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def languages() -> list[dict]:
    import yaml
    out = []
    for d in sorted(EXAMPLES.iterdir()):
        if (d / "grammar.lark").exists() and (d / "spec.yaml").exists():
            spec = yaml.safe_load((d / "spec.yaml").read_text(encoding="utf-8")) or {}
            out.append({"id": d.name, "name": spec.get("display_name", d.name),
                        "seeds": len([f for f in (d / "seeds").glob("*") if f.is_file()])})
    return out


def ollama_status() -> dict:
    from grammaforge.llm.ollama_client import OllamaClient
    ok = OllamaClient.is_available(timeout=1.5)
    return {"available": ok, "models": OllamaClient.list_models(timeout=1.5) if ok else [],
            "host": OllamaClient.default_host()}


def write_custom(job_id: str, custom: dict) -> Path:
    """Persist a pasted grammar / spec / seeds into runs/_custom_<id>/ and sanity-check it."""
    import yaml
    from grammaforge.core.grammar import GrammarLoader
    from grammaforge.core.validators import SemanticValidator

    grammar = str(custom.get("grammar", "")).strip()
    spec = str(custom.get("spec", "")).strip()
    seeds = [s.strip() for s in custom.get("seeds", []) if str(s).strip()]
    if not grammar or not spec:
        raise ValueError("A custom language needs a grammar and a spec.")
    if not 2 <= len(seeds) <= 40:
        raise ValueError("Provide between 2 and 40 seed programs (separate them with a line containing ---).")
    d = ROOT / "runs" / f"_custom_{job_id}"
    (d / "seeds").mkdir(parents=True, exist_ok=True)
    (d / "grammar.lark").write_text(grammar + "\n", encoding="utf-8")
    (d / "spec.yaml").write_text(spec + "\n", encoding="utf-8")
    for i, s in enumerate(seeds, 1):
        (d / "seeds" / f"seed_{i:02d}.dsl").write_text(s + "\n", encoding="utf-8")
    try:
        GrammarLoader(d / "grammar.lark")
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Grammar does not load: {str(e).splitlines()[0][:300]}") from e
    try:
        SemanticValidator(d / "spec.yaml")
    except yaml.YAMLError as e:
        raise ValueError(f"Spec is not valid YAML: {str(e).splitlines()[0][:300]}") from e
    except Exception as e:  # noqa: BLE001
        reason = str(e).replace(f"{d / 'spec.yaml'}: ", "")   # the server path means nothing to the visitor
        raise ValueError(f"Spec has a problem: {reason.splitlines()[0][:300]}") from e
    return d


def pick_samples(run_dir: Path, rng: random.Random, per_task: int = 3) -> list[dict]:
    path = run_dir / "dataset_alpaca.jsonl"
    if not path.exists():
        return []
    recs = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    for task in ("generate", "explain", "bugfix", "complete"):
        pool = [r for r in recs if r["metadata"]["task_type"] == task]
        for r in rng.sample(pool, min(per_task, len(pool))):
            m = r["metadata"]
            out.append({"task": task, "style": m.get("instruction_style"), "instruction": r["instruction"],
                        "response": r["output"], "checks": m.get("checks", {}),
                        "precision": m.get("faithfulness_precision"), "bug_kind": m.get("bug_kind")})
    return out


def zip_run(run_dir: Path) -> bytes:
    """All exportable files of a run in one ZIP (in memory; runs are small)."""
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(DOWNLOADS):
            f = run_dir / name
            if f.exists():
                zf.write(f, arcname=name)
    return buf.getvalue()


def summarize(run_dir: Path) -> dict:
    rep = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    q = rep.get("quality", {}) or {}
    ev = run_dir / "eval_result.json"
    return {
        "language": rep.get("language"),
        "pairs": rep.get("total_samples"), "programs": rep.get("unique_programs"),
        "train": rep.get("n_train"), "val": rep.get("n_val"),
        "coverage": rep.get("coverage_pct"), "coverage_k": rep.get("coverage_sufficient_pct"),
        "min_hits": rep.get("coverage_min_hits"), "constructs": rep.get("n_constructs"),
        "acceptance": rep.get("acceptance_rate_pct"),
        "precision": q.get("instruction_precision_pct"), "recall": q.get("generate_instruction_recall_pct"),
        "jaccard": q.get("mean_pairwise_jaccard"), "seed_vocab": q.get("seed_vocab_share_pct"),
        "tasks": rep.get("task_type_counts", {}), "rejections": rep.get("rejection_reasons", {}),
        "seed_failures": rep.get("seed_failures", []),
        "under_covered": rep.get("under_covered_constructs", [])[:12],
        "eval": json.loads(ev.read_text(encoding="utf-8")) if ev.exists() else None,
        "files": sorted(f.name for f in run_dir.iterdir() if f.name in DOWNLOADS),
    }


# ---------------------------------------------------------------------------
# Job runner
# ---------------------------------------------------------------------------

def run_job(job_id: str, dsl_path: Path, n: int, backend: str, model: str, seed: int | None) -> None:
    from grammaforge.pipeline import Pipeline, PipelineConfig

    job = JOBS[job_id]

    def on_progress(p) -> None:
        if job["cancel"]:
            raise Cancelled()
        with LOCK:
            job["progress"] = {k: v for k, v in asdict(p).items() if k != "seed_failures"}
            job["log_stage"] = p.stage

    cfg = PipelineConfig(
        dsl_path=dsl_path, n_samples=n, backend=backend, ollama_model=model or "llama3",
        run_id=f"web_{job_id}", seed=seed, n_eval=4 if backend == "ollama" else 10,
        # LLM rewrites that fail verification fall back to the verified original,
        # so one retry with the error message is enough
        # one LLM attempt per candidate; a failed rewrite falls back to the verified original
        max_retries=0 if backend == "ollama" else 3, llm_repair_invalid=False, max_rounds=8 if backend == "ollama" else 10,
        # every LLM candidate costs seconds on CPU: ask for 2 examples per construct, not 3
        min_hits=2 if backend == "ollama" else 3,
        llm_workers=3,
    )
    try:
        if backend == "ollama":
            from grammaforge.llm.ollama_client import OllamaClient
            with LOCK:
                job["progress"] = {"stage": "loading model"}
            t0 = time.time()
            OllamaClient(model=model, timeout=180).warm_up()
            with LOCK:
                job["warmup_secs"] = round(time.time() - t0, 1)
            if job["cancel"]:
                raise Cancelled()
        res = Pipeline(cfg, progress_callback=on_progress).run_sync()
        with LOCK:
            if job["cancel"]:
                job["status"] = "cancelled"
            elif res.success:
                job["status"] = "done"
                job["result"] = summarize(res.run_dir)
                job["samples"] = pick_samples(res.run_dir, random.Random(seed or 0))
                job["run_dir"] = str(res.run_dir)
            else:
                job["status"] = "error"
                job["error"] = res.error
    except Exception as e:  # noqa: BLE001
        with LOCK:
            if job["cancel"]:
                job["status"] = "cancelled"
            else:
                job["status"] = "error"
                job["error"] = f"{type(e).__name__}: {e}"
                job["trace"] = traceback.format_exc()[-1500:]
    finally:
        with LOCK:
            job["finished"] = time.time()


def start_job(body: dict) -> tuple[int, dict]:
    backend = body.get("backend", "mock")
    if backend not in LIMITS:
        return 400, {"error": "backend must be 'mock' or 'ollama'"}
    with LOCK:
        if any(j["status"] == "running" for j in JOBS.values()):
            return 409, {"error": "A run is already in progress. Wait for it or cancel it."}
    try:
        n = int(body.get("n", 20))
    except (TypeError, ValueError):
        return 400, {"error": "n must be a number"}
    n = max(3, min(n, LIMITS[backend]))
    model = str(body.get("model", ""))
    if backend == "ollama":
        st = ollama_status()
        if not st["available"]:
            return 503, {"error": f"Ollama is not reachable at {st['host']}. Start it with: ollama serve"}
        if model not in st["models"]:
            if not st["models"]:
                return 503, {"error": "Ollama has no models installed. Try: ollama pull qwen2.5-coder:0.5b"}
            model = st["models"][0]
    seed = body.get("seed")
    seed = int(seed) if isinstance(seed, (int, float, str)) and str(seed).lstrip("-").isdigit() else None

    job_id = uuid.uuid4().hex[:8]
    if body.get("custom"):
        try:
            dsl_path = write_custom(job_id, body["custom"])
        except ValueError as e:
            return 400, {"error": str(e)}
        label = "Custom language"
    else:
        dsl = str(body.get("dsl", ""))
        if not re.fullmatch(r"[A-Za-z0-9_\-]+", dsl) or not (EXAMPLES / dsl / "grammar.lark").exists():
            return 400, {"error": f"Unknown language '{dsl}'"}
        dsl_path = EXAMPLES / dsl
        label = dsl

    with LOCK:
        JOBS[job_id] = {"id": job_id, "status": "running", "started": time.time(), "finished": None,
                        "dsl": label, "backend": backend, "model": model if backend == "ollama" else "",
                        "n": n, "progress": {}, "cancel": False, "result": None, "samples": [], "error": ""}
    threading.Thread(target=run_job, args=(job_id, dsl_path, n, backend, model, seed), daemon=True).start()
    return 202, {"id": job_id, "n": n, "model": model}


def job_view(job: dict) -> dict:
    out = {k: job[k] for k in ("id", "status", "dsl", "backend", "model", "n", "progress",
                               "result", "samples", "error")}
    out["warmup_secs"] = job.get("warmup_secs")
    end = job["finished"] or time.time()
    out["elapsed"] = round(end - job["started"], 1)
    return out


# ---------------------------------------------------------------------------
# Voice booth: record the demo-video narration line by line (video/storyboard.py)
# ---------------------------------------------------------------------------

VOICE_DIR = ROOT / "video" / "voice"
MAX_AUDIO = 8 * 1024 * 1024


def storyboard() -> list[dict]:
    import importlib.util
    spec = importlib.util.spec_from_file_location("gf_storyboard", ROOT / "video" / "storyboard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.SCENES


def booth_lines() -> list[dict]:
    out = []
    for sc in storyboard():
        for i, ln in enumerate(sc["lines"]):
            wav = VOICE_DIR / f"{sc['id']}_{i}.wav"
            dur = None
            if wav.exists():
                import wave
                with wave.open(str(wav)) as w:
                    dur = round(w.getnframes() / w.getframerate(), 2)
            out.append({"scene": sc["id"], "i": i, "text": ln["text"], "recorded": wav.exists(), "duration": dur})
    return out


def save_take(scene: str, i: int, data: bytes, ext: str) -> float:
    """Store a browser recording as a clean narration clip: trimmed, filtered, loudness-normalized."""
    import subprocess
    import wave
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    raw = VOICE_DIR / f"{scene}_{i}.raw.{ext}"
    wav = VOICE_DIR / f"{scene}_{i}.wav"
    raw.write_bytes(data)
    trim = "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08"
    chain = ",".join(["highpass=f=75", "afftdn=nf=-25", trim, "areverse", trim, "areverse",
                      "loudnorm=I=-16:TP=-1.5:LRA=11", "aresample=44100"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", chain,
                    "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", str(wav)], check=True)
    with wave.open(str(wav)) as w:
        return round(w.getnframes() / w.getframerate(), 2)


# ---------------------------------------------------------------------------
# HTTP layer
# ---------------------------------------------------------------------------

class Handler(SimpleHTTPRequestHandler):
    server_version = "GrammaForge/1.0"

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(SITE), **kw)

    def log_message(self, fmt, *args):  # quieter console: skip job polling noise
        first = str(args[0]) if args else ""
        if "/api/jobs/" not in first:
            super().log_message(fmt, *args)

    def end_headers(self):
        if self.path.startswith("/api/") or self.path.split("?")[0].endswith((".js", ".html", ".css")):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code: int, obj: dict) -> None:
        data = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return None
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return None

    def do_GET(self):
        path = self.path.split("?")[0]
        if blocked(path):
            return self._json(403, {"error": "not available on the shared link"})
        if path == "/api/health":
            return self._json(200, {"ok": True, "ollama": ollama_status()})
        if path == "/api/languages":
            return self._json(200, {"languages": languages(), "limits": LIMITS})
        m = re.fullmatch(r"/api/jobs/([0-9a-f]{8})", path)
        if m:
            job = JOBS.get(m.group(1))
            if not job:
                return self._json(404, {"error": "no such job"})
            with LOCK:
                return self._json(200, job_view(job))
        m = re.fullmatch(r"/api/jobs/([0-9a-f]{8})/export\.zip", path)
        if m:
            job = JOBS.get(m.group(1))
            if not job or job.get("status") != "done":
                return self._json(404, {"error": "export not available"})
            return self._send_zip(Path(job["run_dir"]), f"grammaforge_{job['id']}.zip")
        m = re.fullmatch(r"/api/demo/([a-z_]+)/export\.zip", path)
        if m:
            run = ROOT / "runs" / f"demo_{m.group(1)}"
            if not (run / "report.json").exists():
                return self._json(404, {"error": "demo dataset not built"})
            return self._send_zip(run, f"grammaforge_{m.group(1)}.zip")
        m = re.fullmatch(r"/api/jobs/([0-9a-f]{8})/files/([A-Za-z_.]+)", path)
        if m:
            job = JOBS.get(m.group(1))
            name = m.group(2)
            if not job or job.get("status") != "done" or name not in DOWNLOADS:
                return self._json(404, {"error": "file not available"})
            f = Path(job["run_dir"]) / name
            if not f.exists():
                return self._json(404, {"error": "file not available"})
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{job["id"]}_{name}"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/api/booth/lines":
            return self._json(200, {"lines": booth_lines()})
        m = re.fullmatch(r"/api/booth/audio/([a-z_]+)_(\d+)\.wav", path)
        if m:
            f = VOICE_DIR / f"{m.group(1)}_{m.group(2)}.wav"
            if not f.exists():
                return self._json(404, {"error": "not recorded"})
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path.startswith("/api/"):
            return self._json(404, {"error": "unknown endpoint"})
        return super().do_GET()

    def _send_zip(self, run_dir: Path, filename: str) -> None:
        data = zip_run(run_dir)
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        path = self.path.split("?")[0]
        if blocked(path):
            return self._json(403, {"error": "not available on the shared link"})
        if path == "/api/run":
            body = self._body()
            if body is None:
                return self._json(400, {"error": "invalid or too large JSON body"})
            code, obj = start_job(body)
            return self._json(code, obj)
        m = re.fullmatch(r"/api/booth/take/([a-z_]+)/(\d+)", path)
        if m:
            scene, i = m.group(1), int(m.group(2))
            if not any(l["scene"] == scene and l["i"] == i for l in booth_lines()):
                return self._json(404, {"error": "no such line"})
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_AUDIO:
                return self._json(400, {"error": "recording missing or too large"})
            ctype = self.headers.get("Content-Type", "")
            ext = "ogg" if "ogg" in ctype else "wav" if "wav" in ctype else "webm"
            try:
                dur = save_take(scene, i, self.rfile.read(length), ext)
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"error": f"could not process audio: {e}"})
            return self._json(200, {"ok": True, "duration": dur})
        m = re.fullmatch(r"/api/booth/take/([a-z_]+)/(\d+)/delete", path)
        if m:
            for f in VOICE_DIR.glob(f"{m.group(1)}_{int(m.group(2))}.*"):
                f.unlink()
            return self._json(200, {"ok": True})
        m = re.fullmatch(r"/api/jobs/([0-9a-f]{8})/cancel", path)
        if m and m.group(1) in JOBS:
            with LOCK:
                JOBS[m.group(1)]["cancel"] = True
            return self._json(200, {"ok": True})
        return self._json(404, {"error": "unknown endpoint"})


def main() -> None:
    ap = argparse.ArgumentParser(description="GrammaForge site + live pipeline API")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default: localhost only)")
    ap.add_argument("--public", action="store_true",
                    help="share mode for a tunnel: disables the voice booth and caps run sizes")
    args = ap.parse_args()
    os.chdir(ROOT)
    # mock runs evaluate with the simulated client (fast); Ollama runs evaluate with Ollama
    os.environ.setdefault("GRAMMAFORGE_EVAL_OLLAMA", "0")
    global PUBLIC
    if args.public:
        PUBLIC = True
        LIMITS.update(PUBLIC_LIMITS)
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    st = ollama_status()
    print(f"GrammaForge running at http://{args.host}:{args.port}" + ("  [share mode]" if PUBLIC else ""), flush=True)
    print(f"Ollama: {'connected, models: ' + ', '.join(st['models']) if st['available'] else 'not reachable at ' + st['host']}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

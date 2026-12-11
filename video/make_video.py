"""
video/make_video.py - builds the GrammaForge demo video end to end.

    python -m grammaforge.web          # 1. the live site must be running on :8765
    python video/make_video.py         # 2. build  ->  video/out/GrammaForge_ChaosCartel_demo.mp4

What it does
  1. Narration: every caption line is synthesized separately with the Windows
     speech engine, so captions are exactly in sync with the voice.
  2. Footage: headless Chrome is driven over the DevTools protocol. Slides are
     animated HTML (video/slides); site scenes drive the real website, including
     a real offline run and a real Ollama run (sped up to fit its narration).
  3. Composition: ffmpeg turns captured frames into clips, mixes narration with a
     quiet generated music bed, and burns in captions (ASS). An .srt is written too.

Options:  --only intro,hero   build a subset of scenes (for quick previews)
          --voice Zira        pick a different installed voice
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import queue
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.request
import wave
from pathlib import Path

import websocket  # websocket-client

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "video"))
from storyboard import SCENES, TEAM  # noqa: E402

OUT = ROOT / "video" / "out"
SITE = "http://127.0.0.1:8765"
W, H, FPS = 1920, 1080, 30
LEAD, GAP, TAIL = 0.6, 0.28, 0.9          # seconds of silence around narration lines
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


# ---------------------------------------------------------------------------
# 1. Narration
# ---------------------------------------------------------------------------

def synthesize(lines: list[tuple[str, Path]], voice: str, rate: int) -> None:
    import pyttsx3
    eng = pyttsx3.init()
    for v in eng.getProperty("voices"):
        if voice.lower() in v.name.lower():
            eng.setProperty("voice", v.id)
            break
    eng.setProperty("rate", rate)
    for text, path in lines:
        if path.exists() and path.stat().st_size > 1000:
            continue
        eng.save_to_file(text, str(path))
        eng.runAndWait()


NEURAL_FIXES = {"D S Ls": "DSLs", "L L Ms": "LLMs", "L L M": "LLM", "S Q L": "SQL", "three D": "3D"}


def neural_text(text: str) -> str:
    """The spoken-form hints in the storyboard help the old SAPI voice; neural voices read the real words."""
    for a, b in NEURAL_FIXES.items():
        text = text.replace(a, b)
    return text


def synthesize_edge(lines: list[tuple[str, Path]], voice: str, rate: str) -> None:
    """Microsoft neural voices via edge-tts (sends only the narration text to the speech service)."""
    import asyncio
    import edge_tts

    async def one(text: str, path: Path) -> None:
        for attempt in range(4):
            try:
                await edge_tts.Communicate(neural_text(text), voice, rate=rate).save(str(path))
                if path.exists() and path.stat().st_size > 1000:
                    return
            except Exception:  # noqa: BLE001
                await asyncio.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"neural voice failed for: {text[:60]}")

    async def run() -> None:
        sem = asyncio.Semaphore(4)

        async def guarded(text: str, path: Path) -> None:
            if path.exists() and path.stat().st_size > 1000:
                return
            async with sem:
                await one(text, path)
        await asyncio.gather(*(guarded(t, p) for t, p in lines))
    asyncio.run(run())


def wav_info(path: Path) -> tuple[float, tuple]:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate(), (w.getnchannels(), w.getsampwidth(), w.getframerate())


# ---------------------------------------------------------------------------
# 2. Chrome DevTools recorder
# ---------------------------------------------------------------------------

class CDP:
    def __init__(self, ws_url: str) -> None:
        self.ws = websocket.create_connection(ws_url, max_size=None, suppress_origin=True)
        self.lock = threading.Lock()
        self.next_id = 0
        self.pending: dict[int, queue.Queue] = {}
        self.frames: list[tuple[float, bytes]] | None = None
        self.loaded = threading.Event()
        threading.Thread(target=self._rx, daemon=True).start()

    def _rx(self) -> None:
        while True:
            try:
                msg = json.loads(self.ws.recv())
            except Exception:  # noqa: BLE001
                return
            if "id" in msg and msg["id"] in self.pending:
                self.pending.pop(msg["id"]).put(msg)
            elif msg.get("method") == "Page.screencastFrame":
                p = msg["params"]
                if self.frames is not None:
                    self.frames.append((time.monotonic(), base64.b64decode(p["data"])))
                self.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}, wait=False)
            elif msg.get("method") == "Page.loadEventFired":
                self.loaded.set()

    def send(self, method: str, params: dict | None = None, wait: bool = True, timeout: float = 30):
        with self.lock:
            self.next_id += 1
            mid = self.next_id
            q: queue.Queue = queue.Queue()
            if wait:
                self.pending[mid] = q
            self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        return q.get(timeout=timeout) if wait else None

    def js(self, expr: str, wait: bool = True):
        r = self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": False}, wait=wait)
        return (r or {}).get("result", {}).get("result", {}).get("value") if wait else None

    def goto(self, url: str) -> None:
        self.loaded.clear()
        self.send("Page.navigate", {"url": url})
        self.loaded.wait(20)

    def start(self) -> None:
        self.frames = []
        self.send("Page.startScreencast", {"format": "jpeg", "quality": 86, "maxWidth": W, "maxHeight": H, "everyNthFrame": 1})

    def stop(self) -> list[tuple[float, bytes]]:
        self.send("Page.stopScreencast")
        frames, self.frames = self.frames or [], None
        return frames


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def launch_chrome(profile: Path) -> tuple[subprocess.Popen, CDP]:
    exe = next(p for p in CHROME if Path(p).exists())
    port = free_port()
    proc = subprocess.Popen([exe, "--headless=new", f"--remote-debugging-port={port}", "--remote-allow-origins=*",
                             f"--user-data-dir={profile}", f"--window-size={W},{H}", "--hide-scrollbars",
                             "--mute-audio", "--force-device-scale-factor=1", "--no-first-run",
                             "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                             "--disable-backgrounding-occluded-windows", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1))
            page = next(t for t in targets if t["type"] == "page")
            break
        except Exception:  # noqa: BLE001
            time.sleep(0.2)
    cdp = CDP(page["webSocketDebuggerUrl"])
    cdp.send("Page.enable")
    cdp.send("Runtime.enable")
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False})
    return proc, cdp


HELPER_JS = r"""
(() => {
  if (window.__v) return;
  document.documentElement.style.scrollBehavior = 'auto';
  const st = document.createElement('style');   // keep hero chips clear of the burned-in captions
  st.textContent = '.hero-inner{padding-bottom:190px !important}';
  document.head.appendChild(st);
  const cur = document.createElement('div');
  cur.style.cssText = 'position:fixed;left:-80px;top:-80px;width:30px;height:30px;border-radius:50%;z-index:9999;pointer-events:none;' +
    'border:3px solid #fff;background:rgba(229,72,77,.35);box-shadow:0 0 0 6px rgba(229,72,77,.18),0 8px 24px rgba(0,0,0,.6);' +
    'transition:left .75s cubic-bezier(.16,1,.3,1),top .75s cubic-bezier(.16,1,.3,1),transform .18s ease';
  document.body.appendChild(cur);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const ease = (k) => k < .5 ? 4*k*k*k : 1 - Math.pow(-2*k + 2, 3) / 2;
  function anim(from, to, ms, fn) { const t0 = performance.now(); return new Promise((res) => { (function step(t) {
    const k = Math.min(1, (t - t0) / ms); fn(from + (to - from) * ease(k)); k < 1 ? requestAnimationFrame(step) : res(); })(t0); }); }
  const v = {
    top() { scrollTo(0, 0); },
    cursorIn() { cur.style.left = (innerWidth * .6) + 'px'; cur.style.top = (innerHeight * .62) + 'px'; },
    scrollTo(sel, ms = 1200, off = 0) { const el = document.querySelector(sel); if (!el || !el.getClientRects().length) return;
      const y = Math.max(0, el.getBoundingClientRect().top + scrollY + off); return anim(scrollY, y, ms, (y) => scrollTo(0, y)); },
    scrollBy(dy, ms = 1200) { return anim(scrollY, scrollY + dy, ms, (y) => scrollTo(0, y)); },
    async moveTo(x, y) { cur.style.left = (x - 15) + 'px'; cur.style.top = (y - 15) + 'px'; await sleep(800); },
    async pulse() { cur.style.transform = 'scale(.7)'; await sleep(170); cur.style.transform = 'scale(1)'; },
    async pointAt(sel) { const el = document.querySelector(sel); if (!el) return;
      const r = el.getBoundingClientRect(); await this.moveTo(r.left + r.width / 2, r.top + r.height / 2); await this.pulse(); },
    async clickAt(sel) { const el = document.querySelector(sel); if (!el) return;
      const r = el.getBoundingClientRect(); await this.moveTo(r.left + r.width / 2, r.top + r.height / 2); await this.pulse(); el.click(); },
    selectLang(val) { const s = document.getElementById('f-lang'); s.value = val; s.dispatchEvent(new Event('change', { bubbles: true })); },
    async hoverHottest(ms) {
      const g = window.GF_GRAPH; if (!g || !g.nodes.length) return;
      const spin = g.spin; g.spin = 0; g.vel = 0;
      const n = g.nodes.filter((x) => x.depth > 0).sort((a, b) => b.heat - a.heat)[1] || g.nodes[0];
      const rect = g.c.getBoundingClientRect();
      await this.moveTo(rect.left + n.s.x, rect.top + n.s.y);
      const t0 = performance.now();
      await new Promise((res) => { (function step() { g.mx = n.s.x; g.my = n.s.y;
        cur.style.transition = 'none'; cur.style.left = (rect.left + n.s.x - 15) + 'px'; cur.style.top = (rect.top + n.s.y - 15) + 'px';
        performance.now() - t0 < ms ? requestAnimationFrame(step) : res(); })(); });
      cur.style.transition = 'left .75s cubic-bezier(.16,1,.3,1),top .75s cubic-bezier(.16,1,.3,1),transform .18s ease';
      g.mx = g.my = -1; g.spin = spin;
    },
    spinCity(ms) { const p = document.getElementById('plane');
      anim(-38, 46, ms, (a) => p.style.setProperty('--rz', a + 'deg'));
      return anim(58, 50, ms, (a) => p.style.setProperty('--rx', a + 'deg')); },
  };
  window.__v = v;
})();
"""


def record_scene(cdp: CDP, scene: dict, duration: float, cue_times: list[float]) -> tuple[list, float]:
    kind = scene["kind"]
    if kind == "slide":
        page = (ROOT / "video" / "slides" / scene["page"]).as_uri()
        cues = ",".join(f"{c:.2f}" for c in cue_times)
        cdp.start()
        t0 = time.monotonic()
        cdp.goto(f"{page}?cues={cues}&lead=0")
        while time.monotonic() - t0 < duration:
            time.sleep(0.05)
        return [(ft - t0, b) for ft, b in cdp.stop()], duration

    on_site = str(cdp.js("location.href") or "").startswith(SITE)
    if scene.get("url") or not on_site:
        cdp.goto(SITE + scene.get("url", "/"))
        cdp.js("document.readyState")
        time.sleep(0.6)
    cdp.js(HELPER_JS)
    cdp.start()
    t0 = time.monotonic()

    def when(x) -> float:   # 3.5  or  "L2+0.4" = 0.4 s after narration line 2 starts
        if isinstance(x, (int, float)):
            return float(x)
        m = re.fullmatch(r"L(\d+)([+-][\d.]+)?", x.replace(" ", ""))
        return cue_times[int(m.group(1))] + float(m.group(2) or 0)

    pending = sorted(([when(a), js] for a, js in scene.get("actions", [])), key=lambda a: a[0])
    until = scene.get("realtime_until")
    while True:
        now = time.monotonic() - t0
        while pending and pending[0][0] <= now:
            cdp.js(pending.pop(0)[1], wait=False)
        if until:
            if not pending and now > 6 and cdp.js(f"!!document.querySelector({json.dumps(until)})"):
                break
            if now > scene.get("max_record", 150):
                break
        elif now >= duration:
            break
        time.sleep(0.05)
    if until:   # show the finished result for a moment
        if scene.get("after"):
            cdp.js(scene["after"], wait=False)
        end = time.monotonic() + 3.5
        while time.monotonic() < end:
            time.sleep(0.05)
    length = time.monotonic() - t0
    frames = cdp.stop()
    return [(ft - t0, b) for ft, b in frames], length


def frames_to_clip(frames: list[tuple[float, bytes]], rec_len: float, target: float, workdir: Path, out: Path) -> None:
    """Variable-rate captured frames -> constant 30 fps clip of exactly `target` seconds."""
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True)
    if not frames:
        raise RuntimeError(f"no frames captured for {out.name}")
    scale = target / max(rec_len, 1e-3)
    lines = []
    for i, (t, data) in enumerate(frames):
        name = f"f{i:05d}.jpg"
        (workdir / name).write_bytes(data)
        start = 0.0 if i == 0 else t
        nxt = frames[i + 1][0] if i + 1 < len(frames) else rec_len
        dur = max(0.001, (nxt - start) * scale)
        lines += [f"file '{name}'", f"duration {dur:.4f}"]
    lines.append(f"file 'f{len(frames) - 1:05d}.jpg'")
    (workdir / "list.txt").write_text("\n".join(lines), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
                    "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p", "-t", f"{target:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out)], cwd=workdir, check=True)


# ---------------------------------------------------------------------------
# 3. Audio, captions, final mix
# ---------------------------------------------------------------------------

def write_narration(plan: list[dict], fmt: tuple, path: Path) -> None:
    ch, sw, sr = fmt
    with wave.open(str(path), "wb") as out:
        out.setnchannels(ch); out.setsampwidth(sw); out.setframerate(sr)
        for sc in plan:
            pos = 0.0
            for ln in sc["lines"]:
                gap = ln["start"] - pos
                out.writeframes(b"\x00" * int(gap * sr) * sw * ch)
                with wave.open(str(ln["wav"])) as w:
                    out.writeframes(w.readframes(w.getnframes()))
                pos = ln["start"] + ln["dur"]
            out.writeframes(b"\x00" * int((sc["duration"] - pos) * sr) * sw * ch)


def write_music(path: Path, seconds: float, sr: int = 44100) -> None:
    """A quiet, slowly evolving minor pad, generated here so there are no licensing questions."""
    import numpy as np
    t = np.arange(int(seconds * sr)) / sr
    chords = [(110.0, 130.81, 164.81, 220.0), (98.0, 123.47, 146.83, 196.0),
              (87.31, 110.0, 130.81, 174.61), (98.0, 116.54, 146.83, 196.0)]
    bar = 8.0
    sig = np.zeros_like(t)
    for i, ch in enumerate(chords * int(math.ceil(seconds / (bar * len(chords))) + 1)):
        s, e = i * bar, i * bar + bar + 2.0
        if s >= seconds:
            break
        m = (t >= s) & (t < e)
        tt = t[m] - s
        env = np.clip(tt / 2.0, 0, 1) * np.clip((bar + 2.0 - tt) / 2.0, 0, 1)
        for f in ch:
            sig[m] += env * (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt + 0.3)) / 6
    sig *= 0.6 + 0.4 * np.sin(2 * np.pi * t / 11.0) ** 2
    fade = np.clip(t / 3.0, 0, 1) * np.clip((seconds - t) / 4.0, 0, 1)
    sig = (sig * fade) / (np.abs(sig).max() + 1e-9) * 0.9
    data = (sig * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(data.tobytes())


def ts_ass(s: float) -> str:
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{sec:05.2f}"


def ts_srt(s: float) -> str:
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def wrap(text: str, width: int = 58) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > 2:   # rebalance into two lines
        half = len(words) // 2
        lines = [" ".join(words[:half]), " ".join(words[half:])]
    return lines


def write_subs(plan: list[dict], ass: Path, srt: Path) -> None:
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Segoe UI Semibold,44,&H00FFFFFF,&H000000FF,&H38100A0A,&H00000000,0,0,0,0,100,100,0,0,3,16,0,2,300,300,84,1
Style: Tag,Cascadia Code,22,&H00F3F1F1,&H000000FF,&H404D48E5,&H00000000,1,0,0,0,100,100,1,0,3,9,0,1,40,40,26,1
Style: Speed,Cascadia Code,26,&H00160405,&H000000FF,&H004D48E5,&H00000000,1,0,0,0,100,100,1,0,3,10,0,9,60,60,110,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev, srt_lines, n = [], [], 1
    for sc in plan:
        t0 = sc["t0"]
        if sc["kind"] == "site":
            ev.append(f"Dialogue: 1,{ts_ass(t0)},{ts_ass(t0 + sc['duration'])},Tag,,0,0,0,,{TEAM.upper()}  /  LIVE DEMO")
        if sc.get("speed"):
            ev.append(f"Dialogue: 1,{ts_ass(t0)},{ts_ass(t0 + sc['duration'])},Speed,,0,0,0,,SPED UP {sc['speed']:.1f}x")
        for ln in sc["lines"]:
            a, b = t0 + ln["start"], t0 + ln["start"] + ln["dur"] + 0.15
            text = "\\N".join(wrap(ln["text"]))
            ev.append(f"Dialogue: 0,{ts_ass(a)},{ts_ass(b)},Cap,,0,0,0,,{text}")
            srt_lines += [str(n), f"{ts_srt(a)} --> {ts_srt(b)}", "\n".join(wrap(ln["text"])), ""]
            n += 1
    ass.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")
    srt.write_text("\n".join(srt_lines), encoding="utf-8")


# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma-separated scene ids")
    ap.add_argument("--voice", default="en-IN-PrabhatNeural",
                    help="neural voice (edge-tts) name, or a Windows voice like David with --tts sapi")
    ap.add_argument("--tts", default="edge", choices=["edge", "sapi"])
    ap.add_argument("--speed", default="+4%", help="neural voice rate, e.g. +4%% or -5%%")
    ap.add_argument("--redo", default="", help="with existing clips: re-record only these scene ids")
    ap.add_argument("--rate", type=int, default=172)
    ap.add_argument("--build", default=str(Path(os.environ.get("TEMP", ".")) / "grammaforge_video_build"))
    args = ap.parse_args()

    build = Path(args.build)
    (build / "audio").mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    scenes = [s for s in SCENES if not args.only or s["id"] in args.only.split(",")]

    try:
        urllib.request.urlopen(SITE + "/api/health", timeout=3)
    except Exception:  # noqa: BLE001
        if any(s["kind"] == "site" for s in scenes):
            raise SystemExit("Start the site first:  python -m grammaforge.web")

    # 1. narration: a recorded human take (video/voice, from the voice booth) wins;
    #    any line without one falls back to the computer voice
    print("narration ...")
    voice_dir = ROOT / "video" / "voice"
    jobs, human = [], 0
    for sc in scenes:
        for i, ln in enumerate(sc["lines"]):
            take = voice_dir / f"{sc['id']}_{i}.wav"
            if take.exists():
                ln["wav"] = take
                human += 1
                continue
            key = hashlib.md5(f"{ln.get('say') or ln['text']}|{args.tts}|{args.voice}|{args.rate}|{args.speed}".encode()).hexdigest()[:10]
            ln["wav"] = build / "audio" / f"{sc['id']}_{i}_{key}.{'mp3' if args.tts == 'edge' else 'wav'}"
            jobs.append((ln.get("say") or ln["text"], ln["wav"]))
    if args.tts == "edge":
        synthesize_edge(jobs, args.voice, args.speed)
    else:
        synthesize(jobs, args.voice, args.rate)
    for _, raw in jobs:   # level computer-voice lines like the booth takes
        norm = raw.with_name(raw.stem + "_norm.wav")
        if not norm.exists():
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                            "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", str(norm)], check=True)
    for sc in scenes:
        for ln in sc["lines"]:
            if ln["wav"].parent != voice_dir:
                ln["wav"] = ln["wav"].with_name(ln["wav"].stem + "_norm.wav")
    total_lines = sum(len(sc["lines"]) for sc in scenes)
    print(f"voice: {human} of {total_lines} lines are human recordings")

    plan, fmt, t = [], None, 0.0
    for sc in scenes:
        pos, lines = LEAD, []
        for ln in sc["lines"]:
            dur, fmt = wav_info(ln["wav"])
            lines.append({"text": ln["text"], "wav": ln["wav"], "start": pos, "dur": dur})
            pos += dur + GAP
        duration = pos - GAP + TAIL
        plan.append({"id": sc["id"], "kind": sc["kind"], "lines": lines, "duration": duration, "t0": t})
        t += duration
    total = t
    print(f"total length {total:.1f}s")

    # 2. footage
    proc, cdp = launch_chrome(build / "chrome-profile")
    clips = []
    try:
        for sc, p in zip(scenes, plan):
            clip = build / f"clip_{sc['id']}.mp4"
            meta = build / f"clip_{sc['id']}.json"
            if args.redo and sc["id"] not in args.redo.split(",") and clip.exists() and meta.exists():
                p.update(json.loads(meta.read_text()))
                print(f"reusing {sc['id']}")
                clips.append(clip)
                continue
            print(f"recording {sc['id']} ({p['duration']:.1f}s) ...")
            frames, rec_len = record_scene(cdp, sc, p["duration"], [ln["start"] for ln in p["lines"]])
            if sc.get("realtime_until"):
                p["speed"] = rec_len / p["duration"]
            frames_to_clip(frames, rec_len, p["duration"], build / f"frames_{sc['id']}", clip)
            meta.write_text(json.dumps({k: p[k] for k in ("speed",) if k in p}))
            print(f"   {len(frames)} frames over {rec_len:.1f}s" + (f", sped up {p['speed']:.1f}x" if p.get("speed") else ""))
            clips.append(clip)
    finally:
        try:
            cdp.ws.close()
        finally:
            proc.terminate()

    # 3. compose
    print("composing ...")
    (build / "clips.txt").write_text("\n".join(f"file '{c.as_posix()}'" for c in clips), encoding="utf-8")
    write_narration(plan, fmt, build / "narration.wav")
    write_music(build / "music.wav", total)
    write_subs(plan, build / "subs.ass", OUT / "GrammaForge_ChaosCartel_demo.srt")
    final = OUT / ("GrammaForge_ChaosCartel_demo.mp4" if not args.only else f"preview_{'_'.join(s['id'] for s in scenes)}.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", "clips.txt",
        "-i", "narration.wav", "-i", "music.wav",
        "-filter_complex",
        "[0:v]ass=subs.ass,fade=t=in:st=0:d=0.6,fade=t=out:st=" + f"{total - 0.8:.2f}" + ":d=0.8[v];"
        "[1:a]aresample=44100,volume=1.0[n];[2:a]volume=0.08[m];[n][m]amix=inputs=2:duration=first:normalize=0,"
        "afade=t=out:st=" + f"{total - 1.0:.2f}" + ":d=1.0[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.3f}", str(final),
    ], cwd=build, check=True)

    script = OUT / "narration_script.txt"
    script.write_text("\n\n".join(f"[{p['id']}  {p['t0']:.1f}s]\n" + "\n".join(l["text"] for l in p["lines"]) for p in plan), encoding="utf-8")
    print(f"done: {final}  ({total:.1f}s)")


if __name__ == "__main__":
    main()

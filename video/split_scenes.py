"""
video/split_scenes.py - cut one-take scene narrations into per-caption-line clips.

Each scene was voiced in a single take (video/elevenlabs/<scene>.mp3) so the
delivery flows naturally. This cuts every take at the pause closest to where
each caption line should end (estimated from its character share), and writes
video/voice/<scene>_<i>.wav, which make_video.py uses instead of the computer voice.

    python video/split_scenes.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "video" / "elevenlabs"
OUT = ROOT / "video" / "voice"


def duration(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def silences(path: Path) -> list[tuple[float, float]]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "silencedetect=noise=-38dB:d=0.09",
                        "-f", "null", "-"], capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends))


def main() -> None:
    script = json.loads((ROOT / "video" / "elevenlabs_script.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    report = []
    for sc in script:
        src = SRC / f"{sc['id']}.mp3"
        total = duration(src)
        gaps = [g for g in silences(src) if 0.3 < (g[0] + g[1]) / 2 < total - 0.3]
        lens = [len(t) for t in sc["lines"]]
        cuts, used, acc = [], set(), 0
        for k in range(len(lens) - 1):
            acc += lens[k]
            want = total * acc / sum(lens)
            prev = cuts[-1] if cuts else 0.0
            cands = [(abs((a + b) / 2 - want), i) for i, (a, b) in enumerate(gaps)
                     if i not in used and (a + b) / 2 > prev + 0.4]
            if not cands:
                sys.exit(f"{sc['id']}: no pause found for line boundary {k}")
            _, i = min(cands)
            used.add(i)
            cuts.append((gaps[i][0] + gaps[i][1]) / 2)
        bounds = [0.0] + cuts + [total]
        for i in range(len(lens)):
            a, b = bounds[i], bounds[i + 1]
            wav = OUT / f"{sc['id']}_{i}.wav"
            trim = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05"
            chain = ",".join([trim, "areverse", trim, "areverse", "loudnorm=I=-16:TP=-1.5:LRA=11", "aresample=44100"])
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(src),
                            "-af", chain, "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", str(wav)], check=True)
            share = lens[i] / sum(lens)
            report.append((sc["id"], i, round(b - a, 2), round((b - a) / total / share, 2), sc["lines"][i][:48]))
    for r in report:
        flag = "  <-- check" if not 0.6 <= r[3] <= 1.5 else ""
        print(f"{r[0]:9s} {r[1]}  {r[2]:5.2f}s  ratio {r[3]:4.2f}  {r[4]}{flag}")


if __name__ == "__main__":
    main()

"""Rebuild the film's sound stems, subtitle cues, and source-data snapshot."""
from pathlib import Path
import json
import math
import wave
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
import subprocess

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
VIDEO = HERE.parent
RATE = 44100
parts = [
    ("opening", ["outro_0"]),
    ("inputs", ["solution_0", "solution_1"]),
    ("verified", ["solution_2", "solution_3"]),
    ("run", ["live_1", "live_2", "live_3"]),
    ("coverage", ["coverage_0", "coverage_1"]),
    ("export", ["export_0", "export_1", "export_2"]),
    ("result", ["pipeline_0"]),
]
takes = {x["id"]: x["lines"] for x in json.loads((VIDEO / "elevenlabs_script.json").read_text())}
narration, cues, shots = [], [], []
position = 0

def silence(seconds):
    global position
    n = round(seconds * RATE)
    narration.append(np.zeros(n, dtype=np.float32))
    position += n

def stamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

for name, lines in parts:
    start = position / RATE
    silence(0.36)
    for key in lines:
        prefix, i = key.rsplit("_", 1)
        sr, raw = wavfile.read(VIDEO / "voice" / (key + ".wav"))
        audio = raw.astype(float) / 32768
        if audio.ndim == 2:
            audio = audio.mean(axis=1)
        if sr != RATE:
            divisor = math.gcd(sr, RATE)
            audio = resample_poly(audio, RATE // divisor, sr // divisor)
        cues.append({"start": position / RATE, "end": (position + len(audio)) / RATE, "text": takes[prefix][int(i)]})
        narration.append(audio)
        position += len(audio)
        silence(0.12)
    silence(1.6 if name == "result" else 0.35)
    frames = math.ceil(position / RATE * 30)
    silence(frames / 30 - position / RATE)
    shots.append({"name": name, "start": start, "length": round(position / RATE - start, 6)})
voice = np.concatenate(narration)
duration = len(voice) / RATE
timeline = {"duration": duration, "shots": shots}
(ASSETS / "timing.js").write_text("window.FILM = " + json.dumps(timeline, indent=2) + ";\n")
(HERE / "transcript.json").write_text(json.dumps(cues, indent=2))
(HERE / "renders" / "GrammaForge.srt").write_text("\n\n".join(f"{i+1}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(cues)) + "\n", encoding="utf8")
(HERE / "SCRIPT.md").write_text("# Narration\n\n" + "\n\n".join(c["text"] for c in cues) + "\n")
(HERE / "STORYBOARD.md").write_text("# Shot list\n\n" + "\n".join(f"- {s['start']:.2f}–{s['start']+s['length']:.2f} s · {s['name']}" for s in shots) + "\n\nThe SQL console is cropped from the existing website recording at 145.6 s. Geometry, program text, coverage and totals come from site/data.js. The export list comes from the SQL archive.\n", encoding="utf8")

# Original instrumental underlay with glass plucks and a soft bass ostinato.
bed = np.zeros(len(voice))
def note(start, length, hz, amplitude, kind):
    left = round(start * RATE)
    n = min(round(length * RATE), len(bed)-left)
    if n <= 0:
        return
    t = np.arange(n)/RATE
    if kind == "pad":
        env = np.minimum(1,t/0.9) * np.minimum(1,(n/RATE-t)/1.1)
        sig = np.sin(2*np.pi*t*hz)+0.3*np.sin(2*np.pi*t*(hz*1.004))
    else:
        env = np.minimum(1,t/.014)*np.exp(-t*(4 if kind=="pluck" else 7))
        sig = np.sin(2*np.pi*hz*t)+0.32*np.sin(2*np.pi*2*hz*t)
    bed[left:left+n] += amplitude*env*sig
roots = [130.8128, 103.826, 155.563, 116.541]
for k, start in enumerate(np.arange(0,duration,3.2)):
    root = roots[k%4]
    for ratio in (0.5,1.1892,1.4983):
        note(start, 4.0, root*ratio, .013, "pad")
    for j, ratio in enumerate((2, 2.9966, 2.3784, 1.4983)):
        note(start+.22+j*.8, 1.15, root*ratio, .023 if j==0 else .016, "pluck")
for s in shots:
    note(s["start"]+.11, .9, 98, .042, "hit")
    note(s["start"]+.15, 1.05, 783.99, .017, "pluck")
t = np.arange(len(bed))/RATE
bed *= np.minimum(1,t/.25)*np.minimum(1,(duration-t)/1.6)
for filename, signal in (("voice",voice),("score",bed)):
    wavfile.write(ASSETS / (filename+".wav"),RATE,np.int16(32767*np.clip(signal,-.99,.99)))
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(ASSETS/(filename+".wav")),"-c:a","aac","-b:a","192k",str(ASSETS/(filename+".m4a"))],check=True)
    (ASSETS/(filename+".wav")).unlink()
site = (VIDEO.parent / "site/data.js").read_text(encoding="utf8")
langs = json.loads(site[site.index("{"):site.rindex("}")+1])["languages"]
data = dict(graph=langs[0]["graph"], constructs=langs[0]["constructs"], totals={x["name"]:x["metrics"]["pairs"] for x in langs})
(ASSETS/"evidence.js").write_text("window.EVIDENCE = "+json.dumps(data)+";\n")
print(json.dumps(timeline))


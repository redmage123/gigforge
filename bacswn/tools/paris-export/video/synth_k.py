"""Synthesize every narration line with Kokoro (local neural voice); write lines.json and extra.json."""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro import KPipeline
S = Path(sys.argv[1]); T = S / "tts"; RATE = 24000
sc = json.loads((T / "script.json").read_text())
pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
out = T / "klines"; out.mkdir(exist_ok=True)
n = 0


def trim(a, pad=0.06):
    """Drop silence at both ends (keeping a little), so pauses come from the timeline, not the voice."""
    loud = np.flatnonzero(np.abs(a) > 0.01)
    return a[max(0, loud[0] - int(pad * RATE)): loud[-1] + int(pad * RATE)] if len(loud) else a


def synth(line, name=None):
    global n
    text, say = (line, line) if isinstance(line, str) else (line["text"], line.get("say", line["text"]))
    for a, b in sc["say"].items():      # whole words only ("Bahama" must not match inside "Bahamas")
        say = re.sub(rf"\b{re.escape(a)}\b", b, say)
    f = out / (name or f"{n:03d}.wav"); n += 0 if name else 1
    audio = trim(np.concatenate([r.audio.numpy() for r in pipe(say, voice=sc["voice"], speed=1.0)]))
    sf.write(str(f), audio, RATE, subtype="PCM_16")
    return {"text": text, "say": say, "file": str(f), "dur": round(len(audio) / RATE, 3)}


meta = {}
for seg in sc["segments"]:
    m = {"lines": [synth(l) for l in seg["lines"]]}
    if "story" in seg: m["story"] = [[synth(l) for l in step] for step in seg["story"]]
    if "replay" in seg: m["replay"] = [synth(l) for l in seg["replay"]]
    meta[seg["id"]] = m
    print(seg["id"], round(sum(l["dur"] for l in m["lines"]), 1), "s", flush=True)
(T / "lines.json").write_text(json.dumps(meta, indent=1))
old = json.loads((T / "extra.json").read_text())
extra = [{"where": x["where"], "at": x["at"], **synth(x["text"], f"x{i:02d}.wav")} for i, x in enumerate(old)]
(T / "extra.json").write_text(json.dumps(extra, indent=1))
for x in extra:
    print(f"{x['where']} @{x['at']} {x['dur']}s ends {x['at'] + x['dur']:.1f}")
tot = sum(l["dur"] for m in meta.values() for k in ("lines", "replay") for l in m.get(k, [])) + sum(l["dur"] for m in meta.values() for st in m.get("story", []) for l in st)
print(n, "lines,", round(tot / 60, 1), "min of speech; story", [round(sum(l["dur"] for l in st), 1) for st in meta["demo-1"]["story"]], "replay", round(sum(l["dur"] for l in meta["demo-2"]["replay"]), 1))

"""Synthesize every narration line with Kokoro (local neural voice); write lines.json and extra.json."""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro import KPipeline
import gaps, hear
S = Path(sys.argv[1]); T = S / "tts"; RATE = 24000
sc = json.loads((T / "script.json").read_text())
pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
out = T / "klines"; out.mkdir(exist_ok=True)
n = 0


def trim(a, pad=0.06):
    """Drop silence at both ends (keeping a little), so pauses come from the timeline, not the voice."""
    loud = np.flatnonzero(np.abs(a) > 0.01)
    return a[max(0, loud[0] - int(pad * RATE)): loud[-1] + int(pad * RATE)] if len(loud) else a


def speak(say):
    return trim(np.concatenate([r.audio.numpy() for r in pipe(say, voice=sc["voice"], speed=1.0)]))


def synth(line, name=None):
    global n
    text, say = (line, line) if isinstance(line, str) else (line["text"], line.get("say", line["text"]))
    for a, b in sc["say"].items():      # whole words only
        say = re.sub(rf"\b{re.escape(a)}\b", b, say)
    f = out / (name or f"{n:03d}.wav"); n += 0 if name else 1
    B = sc["bahamas"]
    if re.search(r"\bBaham", say):
        # "Bahamas" with no stress on "Ba": keep the first spelling whose first vowel is not heard as "ih/ee"
        # (weak vowels first, then full ones), then turn that syllable down until it is quieter than the "HA".
        best = None
        for first, stressed in B["tries"]:
            cand = say
            for w, ph in B["words"].items():
                cand = re.sub(rf"\b{w}\b", f"[{w}](/{ph.format(first, stressed)}/)", cand)
            audio = speak(cand); heard = hear.bah(audio, RATE)
            wrong = sum(h[0] in hear.BAD_FIRST for h in heard) + (0 if len(heard) == len(re.findall(r"\bBaham", say)) else 1)
            if best is None or wrong < best[0]:
                best = (wrong, cand, audio, heard, first + "h" + stressed)
            if wrong == 0:
                break
        wrong, say, audio, heard, picked = best
        audio = audio.copy(); cuts = []
        for _v, d, t0, t1 in heard:
            cut = min(B["max_cut_db"], max(0.0, d - B["target_db"]))
            if cut > 0.5:
                a0, a1 = max(0, int((t0 - 0.01) * RATE)), int(t1 * RATE); ramp = int(0.012 * RATE)
                g = np.full(a1 - a0, 10 ** (-cut / 20), np.float32)
                g[:ramp] = np.linspace(1, g[0], ramp); g[-ramp:] = np.linspace(g[0], 1, ramp)
                audio[a0:a1] *= g
            cuts.append(round(cut, 1))
        after = hear.bah(audio, RATE)
        print(f"  b{picked}: heard {[(h[0], h[1]) for h in heard]} cut {cuts} dB -> {[(h[0], h[1]) for h in after]}"
              f"{'  ** still heard wrong **' if wrong else ''} | {text[:42]}", flush=True)
    else:
        audio = speak(say)
    if re.match(r"(One|Two|Three): ", text) and sc.get("pause_after_number"):
        # a clear pause after the number, so "Two: trust" is not heard as "to trust"
        g = gaps.first_gap(audio, RATE); want = int(sc["pause_after_number"] * RATE)
        if g and g[1] - g[0] < want:
            mid = (g[0] + g[1]) // 2
            audio = np.concatenate([audio[:mid], np.zeros(want - (g[1] - g[0]), audio.dtype), audio[mid:]])
            print(f"  pause after {text.split(':')[0]!r}: {1000 * (g[1] - g[0]) / RATE:.0f} -> {1000 * want / RATE:.0f} ms", flush=True)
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

"""Check the finished video: opening words, speech against captions, and how "Bahama(s)/Bahamian" is said."""
import json, re, subprocess, sys, numpy as np, torch
from faster_whisper import WhisperModel
from transformers import AutoProcessor, AutoModelForCTC
S = sys.argv[1]; mp4 = sys.argv[2]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-ar", "16000", "-ac", "1", "-f", "s16le", "-"], capture_output=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
tl = json.load(open(f"{S}/video/final.json"))
segs = list(WhisperModel("base.en", device="cpu", compute_type="int8").transcribe(a, language="en", vad_filter=True)[0])
norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower())
print("first words heard:", segs[0].text.strip()[:70], "@ %.1f s" % segs[0].start)
print("AI line present:", any("narrated by an ai" in norm(s.text) for s in segs))
worst = n = 0
for l in tl["lines"]:
    key = " ".join(norm(l["text"]).split()[:3]); hit = [s for s in segs if norm(s.text).strip().startswith(key)]
    if hit:
        n += 1; worst = max(worst, abs(min(hit, key=lambda s: abs(s.start - l["t"])).start - l["t"]))
print("lines matched:", n, "of", len(tl["lines"]), "| worst offset %.2f s" % worst, "| speech ends %.1f of %.1f s" % (segs[-1].end, tl["length"]))
proc = AutoProcessor.from_pretrained("facebook/wav2vec2-lv-60-espeak-cv-ft"); model = AutoModelForCTC.from_pretrained("facebook/wav2vec2-lv-60-espeak-cv-ft")
tally = {}
for l in tl["lines"]:
    if "Baham" not in l["text"] and "BACSWN" not in l["text"]:
        continue
    x = a[int(l["t"] * 16000): int((l["t"] + l["dur"]) * 16000)]
    with torch.no_grad():
        ph = proc.batch_decode(model(**proc(x, sampling_rate=16000, return_tensors="pt")).logits.argmax(-1))[0]
    for h in re.findall(r"b (\S+) h (\S+) m", ph):
        tally[h] = tally.get(h, 0) + 1
print("Bahama* first two vowels heard:", tally)

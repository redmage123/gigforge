"""Turn the screen capture and the narration lines into the finished video, captions and audio.

    python assemble.py <scratch dir>

Reads video/raw.mp4 and video/timeline.json (from record.py). Writes, in video/out/:
  Paris_From_Bottleneck_to_Bankable_video.mp4   H.264 + AAC, captions embedded as a subtitle track
  Paris_From_Bottleneck_to_Bankable_video.vtt   the captions (WebVTT)
  Paris_From_Bottleneck_to_Bankable_audio.mp3   the narration alone
"""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np

S = Path(sys.argv[1]); V = S / "video"; OUT = V / "out"; OUT.mkdir(exist_ok=True)
NAME = "Paris_From_Bottleneck_to_Bankable"
tl = json.loads((V / "timeline.json").read_text())
LETTER = S / "oldclips" / "ppt" / "media" / "media5.mp4"     # screencast: a letter of authorisation read by AI
CL = 27.5                                                    # seconds of it used

# 0. splice the letter screencast into demo 1: after the slide's first line, in place of the two lines
#    that only described it; everything from the tour onwards moves later by .
extra = json.loads((S / "tts" / "extra.json").read_text())
ev = {e["event"].split(":")[0]: e["t"] for e in tl["events"]}
d1 = next(e["t"] for e in tl["events"] if e["event"].startswith("slide 5 of"))
first = next(k for k, l in enumerate(tl["lines"]) if l["t"] > d1)
A = round(tl["lines"][first + 1]["t"] - 0.1, 3); Bt = ev["tour opened"]; shift = A + CL - Bt
lines = tl["lines"][:first + 1]
lines += [{"t": round(A + x["at"], 3), "dur": x["dur"], "text": x["text"], "file": x["file"]} for x in extra if x["where"] == "letter"]
lines += [{"t": round(A + CL + x["at"], 3), "dur": x["dur"], "text": x["text"], "file": x["file"]} for x in extra if x["where"] == "tour"]
lines += [{**l, "t": round(l["t"] + shift, 3)} for l in tl["lines"][first + 3:]]
assert all(b["t"] >= a["t"] + a["dur"] for a, b in zip(lines, lines[1:])), "narration lines overlap"
events = [{**e, "t": round(e["t"] + (shift if e["t"] >= Bt else 0), 3)} for e in tl["events"]]
raw_length = tl["length"]; length = round(raw_length + shift, 3)
slides = [(e["t"], int(e["event"].split("slide ")[1].split(" of")[0]) - 1) for e in events if "slide " in e["event"]]
for l in lines:
    l["slide"] = [i for t, i in slides if t <= l["t"]][-1]
tl = {"length": length, "lines": lines, "events": events, "click_after_capture_start": tl["click_after_capture_start"]}
(V / "final.json").write_text(json.dumps(tl, indent=1))
print(f"letter screencast at {A:.1f} s for {CL} s; later parts move by {shift:+.1f} s; total {length:.1f} s")

# 1. where the show starts in the capture: the frame on which the Start button disappears
guess = tl["click_after_capture_start"]; w0 = max(0, guess - 2.0); X, Y, W, H = 1288, 502, 420, 76
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{w0}", "-t", "5", "-i", str(V / "raw.mp4"), "-vf", f"crop={W}:{H}:{X}:{Y},format=gray",
                      "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.int16)
diff = np.abs(fr - fr[0]).mean(axis=(1, 2))
first = int(np.argmax(diff > 12))
assert diff[first] > 12, "start button never disappeared in the capture"
cut = w0 + first / 30
print(f"cut at {cut:.3f} s (click logged at {guess:.3f} s after capture start)")

# 2. the narration, each line at its logged time
with wave.open(tl["lines"][0]["file"]) as w:
    RATE = w.getframerate()
track = np.zeros(int((length + 1) * RATE), np.float32)
for ln in tl["lines"]:
    with wave.open(ln["file"]) as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    i = int(ln["t"] * RATE); track[i:i + len(a)] += a[:len(track) - i]
with wave.open(str(V / "narration.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
    w.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())


# 3. captions: each line in chunks of at most ~80 characters, timed in proportion to their length
def chunks(text, limit=80):
    out, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > limit:
            out.append(cur); cur = word
        else:
            cur = f"{cur} {word}".strip()
    return out + [cur]


def stamp(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


cues = []
for k, ln in enumerate(tl["lines"]):
    nxt = tl["lines"][k + 1]["t"] if k + 1 < len(tl["lines"]) else length
    parts = chunks(ln["text"]); total = sum(len(p) for p in parts); t = ln["t"]
    for j, part in enumerate(parts):
        d = ln["dur"] * len(part) / total
        end = t + d if j < len(parts) - 1 else min(ln["t"] + ln["dur"] + 0.25, nxt - 0.02)
        cues.append((t, end, part)); t += d
vtt = OUT / f"{NAME}_video.vtt"
vtt.write_text("WEBVTT\n\n" + "\n".join(f"{i + 1}\n{stamp(a)} --> {stamp(b)}\n{txt}\n" for i, (a, b, txt) in enumerate(cues)))
print(len(cues), "caption cues")

# 4. the video: capture from the cut, narration (loudness-normalised), captions as a subtitle track
mp4 = OUT / f"{NAME}_video.mp4"
AF = "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000"
FC = (f"[0:v]trim=start={cut:.3f}:end={cut + A:.3f},setpts=PTS-STARTPTS,fps=30,format=yuv420p[a];"
      f"[3:v]trim=start=0:end={CL},setpts=PTS-STARTPTS,fps=30,scale=1920:1080,format=yuv420p[b];"
      f"[0:v]trim=start={cut + Bt:.3f}:end={cut + raw_length:.3f},setpts=PTS-STARTPTS,fps=30,format=yuv420p[c];"
      f"[a][b][c]concat=n=3:v=1:a=0,fade=t=in:st=0:d=0.4,fade=t=out:st={length - 0.8:.3f}:d=0.8[v]")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(V / "raw.mp4"), "-i", str(V / "narration.wav"), "-i", str(vtt), "-i", str(LETTER),
                "-filter_complex", FC, "-map", "[v]", "-map", "1:a", "-map", "2:s", "-t", f"{length:.3f}", "-r", "30",
                "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-profile:v", "high",
                "-af", AF, "-c:a", "aac", "-b:a", "128k", "-ac", "2",
                "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-metadata:s:a:0", "language=eng",
                "-metadata", "title=From bottleneck to bankable", "-metadata", "comment=Narrated by an AI voice",
                "-movflags", "+faststart", str(mp4)], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(V / "narration.wav"), "-t", f"{length:.3f}", "-af", AF, "-c:a", "libmp3lame", "-b:a", "128k",
                "-metadata", "title=From bottleneck to bankable (narration)", str(OUT / f"{NAME}_audio.mp3")], check=True)
for f in sorted(OUT.iterdir()):
    print(f.name, round(f.stat().st_size / 1e6, 1), "MB")

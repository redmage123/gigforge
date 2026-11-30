"""Write the watch page (watch.html) for the narrated video: player with captions, downloads and a transcript.

    python page.py <scratch dir> <output html>

The transcript is the narration script, one paragraph per slide, with the time each part starts.
"""
import html, json, sys
from pathlib import Path

S = Path(sys.argv[1]); out = Path(sys.argv[2])
tl = json.loads((S / "video" / "final.json").read_text())
deck = json.loads(Path("/home/bbrelin/gigforge-repo/bacswn/frontend/src/present/paris-deck.json").read_text())
NAME = "Paris_From_Bottleneck_to_Bankable"
mins = round(tl["length"] / 60)

# transcript: the lines in order, one paragraph per slide
parts = []
for i, slide in enumerate(deck["slides"]):
    ls = [l for l in tl["lines"] if l["slide"] == i]
    if ls:
        t = ls[0]["t"]
        parts.append(f'<h3><span class="t">{int(t // 60)}:{int(t % 60):02d}</span> {html.escape(slide["headline"])}</h3>\n'
                     f'<p>{html.escape(" ".join(l["text"] for l in ls))}</p>')

out.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>From bottleneck to bankable: the talk on video</title>
<meta name="description" content="{html.escape(deck['speaker'])}: the Paris carbon-markets talk as a {mins}-minute narrated video, with captions and a transcript.">
<style>
  :root {{ --bg: #060b17; --card: #111a2e; --line: #26324d; --ink: #f1f5f9; --dim: #a8b3c7; --accent: #38bdf8; --gold: #facc15; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink); font: 18px/1.55 Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 28px 16px 56px; }}
  h1 {{ font-size: clamp(28px, 4.2vw, 44px); line-height: 1.15; margin: 0 0 6px; letter-spacing: -.5px; }}
  .by {{ margin: 0 0 20px; color: var(--gold); font-weight: 700; }}
  video {{ display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; background: #000; border: 1px solid var(--line); border-radius: 12px; }}
  .note {{ color: var(--dim); font-size: 16px; margin: 12px 0 0; }}
  .links {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 22px 0 0; padding: 0; list-style: none; }}
  .links a {{ display: inline-block; padding: 10px 18px; border: 2px solid var(--accent); border-radius: 999px; color: var(--accent);
              background: var(--card); font-weight: 700; text-decoration: none; }}
  .links a:hover, .links a:focus-visible {{ background: var(--accent); color: #04111f; outline: 3px solid #fff; outline-offset: 2px; }}
  details {{ margin-top: 30px; border: 1px solid var(--line); border-radius: 12px; background: var(--card); padding: 4px 20px; }}
  summary {{ cursor: pointer; font-weight: 700; padding: 12px 0; }}
  summary:focus-visible {{ outline: 3px solid var(--accent); outline-offset: 4px; border-radius: 4px; }}
  h2 {{ font-size: 20px; margin: 0; display: inline; }}
  h3 {{ font-size: 18px; margin: 18px 0 4px; }}
  h3 .t {{ color: var(--dim); font-weight: 400; font-variant-numeric: tabular-nums; margin-right: 8px; }}
  details p {{ margin: 0 0 14px; color: #dbe3ee; }}
</style>
</head>
<body>
<main>
  <h1>{html.escape(deck['title'])}</h1>
  <p class="by">{html.escape(deck['speaker'])} · {html.escape(deck['event'])}</p>
  <video controls preload="metadata" poster="/media/{NAME}_poster.jpg" aria-describedby="about">
    <source src="/media/{NAME}_video.mp4" type="video/mp4">
    <track kind="captions" srclang="en" label="English" src="/media/{NAME}_video.vtt" default>
    Your browser can't play this video. <a href="/media/{NAME}_video.mp4">Download the video</a>.
  </video>
  <p class="note" id="about">The talk in {mins} minutes, including the two demos. Narrated by an AI voice, not by the speaker. Captions are on; the full transcript is below.</p>
  <ul class="links">
    <li><a href="/present/paris">Open the slides and live demos</a></li>
    <li><a href="/media/{NAME}_video.mp4" download>Download the video (MP4)</a></li>
    <li><a href="/media/{NAME}_audio.mp3" download>Download the audio (MP3)</a></li>
    <li><a href="{deck['download']['path']}" download>{html.escape(deck['download']['label'])}</a></li>
  </ul>
  <details>
    <summary><h2>Transcript</h2></summary>
    {chr(10).join(parts)}
  </details>
</main>
</body>
</html>
""")
print("wrote", out, out.stat().st_size, "bytes")

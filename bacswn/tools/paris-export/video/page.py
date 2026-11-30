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
  /* The player: the video, then the captions, then the controls, all under the picture so nothing covers the slide. */
  .player {{ border: 1px solid var(--line); border-radius: 12px; overflow: hidden; background: #000; }}
  video {{ display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; background: #000; }}
  .capbar {{ padding: 10px 14px 0; background: #000; border-top: 1px solid var(--line); }}
  #cap {{ margin: 0; min-height: 2.7em; display: flex; align-items: center; justify-content: center; text-align: center;
          color: #fff; font-size: clamp(16px, 2.1vw, 22px); line-height: 1.35; }}
  .controls {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px 12px; padding: 10px 14px 12px; background: #000; }}
  .controls button {{ flex: none; min-height: 40px; padding: 8px 14px; border: 2px solid var(--accent); border-radius: 999px; background: var(--card);
                      color: var(--accent); font: inherit; font-size: 15px; font-weight: 700; cursor: pointer; }}
  .controls button[aria-pressed="true"] {{ background: var(--accent); color: #04111f; }}
  .controls button:hover, .controls button:focus-visible {{ outline: 3px solid #fff; outline-offset: 2px; }}
  .controls [hidden] {{ display: none; }}
  #playpause {{ min-width: 84px; }}
  .seek {{ flex: 1 1 260px; display: flex; align-items: center; gap: 10px; min-width: 0; }}
  #seek {{ flex: 1; min-width: 0; height: 28px; margin: 0; accent-color: var(--accent); cursor: pointer; }}
  #seek:focus-visible {{ outline: 3px solid #fff; outline-offset: 2px; border-radius: 6px; }}
  #time {{ flex: none; color: #fff; font-size: 15px; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .player:fullscreen {{ display: flex; flex-direction: column; border: 0; border-radius: 0; width: 100vw; height: 100vh; }}
  .player:fullscreen video {{ flex: 1; min-height: 0; height: auto; aspect-ratio: auto; object-fit: contain; }}
  .player:fullscreen #cap {{ font-size: clamp(20px, 2.4vw, 34px); }}
  @media (max-width: 600px) {{ #cap {{ min-height: 4.05em; }} .seek {{ flex-basis: 100%; order: -1; }} .controls {{ justify-content: center; }} }}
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
  <div class="player" id="player">
    <video id="video" controls playsinline loop preload="metadata" poster="/media/{NAME}_poster.jpg" aria-describedby="about">
      <source src="/media/{NAME}_video.mp4" type="video/mp4">
      <track kind="captions" srclang="en" label="English" src="/media/{NAME}_video.vtt" default>
      Your browser can't play this video. <a href="/media/{NAME}_video.mp4">Download the video</a>.
    </video>
    <div class="capbar" id="capbar" hidden><p id="cap" aria-hidden="true"></p></div>
    <div class="controls" id="controls" role="group" aria-label="Video controls" hidden>
      <button type="button" id="playpause">Play</button>
      <div class="seek">
        <input type="range" id="seek" min="0" max="{round(tl['length'])}" step="1" value="0" aria-label="Position in the video">
        <span id="time" aria-hidden="true">0:00 / {int(tl['length'] // 60)}:{int(tl['length'] % 60):02d}</span>
      </div>
      <button type="button" id="mute" aria-pressed="false">Mute</button>
      <button type="button" id="loop" aria-pressed="true">Loop</button>
      <button type="button" id="cc" aria-pressed="true">Captions</button>
      <button type="button" id="fs" aria-pressed="false">Full screen</button>
    </div>
  </div>
  </div>
  <p class="note" id="about">The talk in {mins} minutes, including the two demos. Captions show under the video; the full transcript is below.</p>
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
<script>
// The player's own controls, under the picture: play, a slider to move through the video, mute, loop, captions, full screen.
// Captions go in the bar under the video, not over the slide. Without this script the browser's controls and captions show.
(function () {{
  var $ = function (id) {{ return document.getElementById(id); }};
  var v = $('video'), player = $('player'), cap = $('cap'), cc = $('cc'), fs = $('fs'), pp = $('playpause'), seek = $('seek'), time = $('time'), mute = $('mute'), loop = $('loop');
  var track = v.textTracks && v.textTracks[0];
  var on = true, dragging = false;
  function mmss(t) {{ t = Math.max(0, Math.floor(t || 0)); return Math.floor(t / 60) + ':' + ('0' + (t % 60)).slice(-2); }}
  function words(t) {{ t = Math.max(0, Math.floor(t || 0)); var m = Math.floor(t / 60), s = t % 60; return (m ? m + (m === 1 ? ' minute ' : ' minutes ') : '') + s + (s === 1 ? ' second' : ' seconds'); }}
  function length() {{ return isFinite(v.duration) && v.duration > 0 ? v.duration : Number(seek.max); }}
  function videoOnlyFullscreen() {{ return document.fullscreenElement === v || v.webkitDisplayingFullscreen === true; }}

  // play / pause
  function playState() {{ pp.textContent = v.paused ? 'Play' : 'Pause'; }}
  pp.addEventListener('click', function () {{ if (v.paused) v.play(); else v.pause(); }});
  v.addEventListener('click', function () {{ if (!v.controls) {{ if (v.paused) v.play(); else v.pause(); }} }});
  v.addEventListener('play', playState); v.addEventListener('pause', playState); v.addEventListener('ended', playState);

  // the slider
  function showTime(t) {{
    time.textContent = mmss(t) + ' / ' + mmss(length());
    seek.setAttribute('aria-valuetext', words(t) + ' of ' + words(length()));
  }}
  v.addEventListener('loadedmetadata', function () {{ seek.max = Math.floor(v.duration); showTime(v.currentTime); }});
  v.addEventListener('timeupdate', function () {{ if (!dragging) {{ seek.value = Math.floor(v.currentTime); showTime(v.currentTime); }} }});
  seek.addEventListener('input', function () {{ dragging = true; showTime(Number(seek.value)); }});
  seek.addEventListener('change', function () {{ v.currentTime = Number(seek.value); dragging = false; }});

  // sound
  mute.addEventListener('click', function () {{ v.muted = !v.muted; mute.setAttribute('aria-pressed', String(v.muted)); }});
  v.addEventListener('volumechange', function () {{ mute.setAttribute('aria-pressed', String(v.muted)); }});

  // loop: start again from the beginning each time the end is reached (on unless the viewer turns it off)
  loop.setAttribute('aria-pressed', String(v.loop));
  loop.addEventListener('click', function () {{ v.loop = !v.loop; loop.setAttribute('aria-pressed', String(v.loop)); }});

  // captions, in the bar under the video
  function showCaption() {{
    var cues = track ? track.activeCues : null, text = [];
    for (var i = 0; cues && i < cues.length; i++) text.push(cues[i].text);
    cap.textContent = on ? text.join(' ') : '';
  }}
  function sync() {{
    if (!track) return;
    // The bar is not visible when the browser puts the video alone full screen: its own captions take over there.
    var want = videoOnlyFullscreen() && on ? 'showing' : 'hidden';
    if (track.mode !== want) track.mode = want;
    showCaption();
  }}
  if (track) {{
    track.addEventListener('cuechange', showCaption);
    v.textTracks.addEventListener('change', sync);
    cc.addEventListener('click', function () {{ on = !on; cc.setAttribute('aria-pressed', String(on)); sync(); }});
  }} else {{ cc.hidden = true; }}

  // full screen: the whole player (picture, captions, controls); where only the video can go full screen (iPhone), that
  function nativeControls() {{ v.controls = videoOnlyFullscreen(); }}
  if (player.requestFullscreen) {{
    fs.addEventListener('click', function () {{ if (document.fullscreenElement) document.exitFullscreen(); else player.requestFullscreen().catch(function () {{}}); }});
  }} else if (v.webkitEnterFullscreen) {{
    fs.addEventListener('click', function () {{ v.webkitEnterFullscreen(); }});
  }} else {{ fs.hidden = true; }}
  document.addEventListener('fullscreenchange', function () {{ fs.setAttribute('aria-pressed', String(document.fullscreenElement === player)); nativeControls(); sync(); }});
  v.addEventListener('webkitbeginfullscreen', function () {{ nativeControls(); sync(); }});
  v.addEventListener('webkitendfullscreen', function () {{ nativeControls(); sync(); }});

  v.controls = false; v.removeAttribute('controlslist');
  $('capbar').hidden = false; $('controls').hidden = false;
  playState(); showTime(0); sync();
  // opened from a "Watch the video" button on the slides: start playing (if the browser refuses, Play is one click away)
  if (/[?&]play=1/.test(location.search)) {{ var p = v.play(); if (p && p.catch) p.catch(function () {{}}); }}
}})();
</script>
</body>
</html>
""")
print("wrote", out, out.stat().st_size, "bytes")

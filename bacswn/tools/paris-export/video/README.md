# Narrated video of the Paris talk

Makes `Paris_From_Bottleneck_to_Bankable_video.mp4` (with captions and an audio-only MP3) and the
watch page `frontend/public/watch.html`. The video itself is not in git (`*.mp4` is ignored): it lives
in `frontend/public/media/` on the server and in the deliverables folder.

Steps, each given a work folder `W` (it must hold `tts/script.json`, `tts/extra.json`, a Python
environment with `kokoro`, `soundfile`, `playwright`, `numpy`, and the preview server's log at
`W/run/server.log`; the deck must be running at http://127.0.0.1:8199):

1. `python synth_k.py W`: the narration, one WAV per sentence (Kokoro voice `af_heart`, local).
   `script.json` is the narration; `say` gives the spoken form where the written one is read badly.
2. `python record.py W`: drives the deck in a browser on a virtual display (Xvfb) and records the
   screen with ffmpeg, each slide and demo step held for as long as its narration.
3. `python assemble.py W`: splices in the letter-reading screencast, lays the narration and captions
   over the recording and writes `W/video/out/`.
4. `python page.py W frontend/public/watch.html`: the watch page with the transcript.

The narration is in the third person: it does not imitate the speaker. `script.json` holds spoken forms
for words the voice reads badly ("Bahamas" with a clear "bah", "Strachan" as "Strawn", "CORSIA").
`python verify.py W video.mp4` checks the result: speech against captions, and how "Bahamas" is said.

"""Drive the Paris deck in a real browser on a virtual display and record the screen, paced to the narration.

    python record.py <scratch dir>

Writes video/raw.mp4 (screen capture, no sound) and video/timeline.json (when each narration line starts,
in seconds after the "Start" click). assemble.py turns the two into the finished video.
"""
import json, os, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

S = sys.argv[1]; B = "http://127.0.0.1:8199"; D = ":97"; OUT = f"{S}/video"
meta = json.load(open(f"{S}/tts/lines.json"))
GAP = 0.35            # pause between sentences
pw = open(f"{S}/run/server.log").read().split("PASSWORD: ")[1].split()[0]
tok = json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api/auth/login", json.dumps({"username": "admin", "password": pw}).encode(), {"Content-Type": "application/json"})).read())["token"]
INIT = (f"localStorage.setItem('token', {json.dumps(tok)}); localStorage.setItem('user', JSON.stringify({{username:'admin',role:'admin'}}));"
        "Element.prototype.requestFullscreen = () => Promise.resolve();")       # no "press Esc" bubble in the recording
HIDE = ".pd-nav, .pd-chrome, .pd-frame-close, .pd-start-hint { opacity: 0 !important; }"

t0 = None
lines, events = [], []
now = lambda: time.monotonic() - t0


def say(line, gap=GAP):
    lines.append({"t": round(now(), 3), "dur": line["dur"], "text": line["text"], "file": line["file"]})
    time.sleep(line["dur"] + gap)


def mark(name):
    events.append({"t": round(now(), 3), "event": name}); print(f"{now():7.1f}  {name}", flush=True)


xvfb = subprocess.Popen(["Xvfb", D, "-screen", "0", "1940x1200x24", "-nolisten", "tcp"], stderr=subprocess.DEVNULL)
time.sleep(1.5)
os.environ["DISPLAY"] = D
ff = None
try:
    with sync_playwright() as p:
        b = p.chromium.launch(headless=False, ignore_default_args=["--enable-automation"],
                              args=["--window-position=0,0", "--window-size=1920,1167", "--hide-scrollbars", "--force-device-scale-factor=1",
                                    "--disable-infobars", "--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(no_viewport=True); ctx.add_init_script(INIT)
        pg = ctx.new_page(); pg.goto(B + "/present/paris?self=1"); pg.wait_for_timeout(4000)
        assert pg.evaluate("[innerWidth, innerHeight]") == [1920, 1080], pg.evaluate("[innerWidth, innerHeight]")
        pg.add_style_tag(content=HIDE)
        label = lambda: pg.evaluate("document.querySelector('.pd-slide').getAttribute('aria-label')")

        def next_slide():
            before = label()
            for _ in range(8):
                pg.evaluate("document.querySelector('.pd-nav button[aria-label=\"Next\"]').click()")
                time.sleep(0.12)
                if label() != before:
                    break
            mark("slide " + label())

        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "x11grab", "-draw_mouse", "0", "-framerate", "30", "-video_size", "1920x1080",
                               "-i", D + "+0,87", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", f"{OUT}/raw.mp4"],
                              stdin=subprocess.PIPE)
        ff_started = time.monotonic()
        time.sleep(3.0)                                   # a few seconds of the start screen: the cut point is found in it
        pg.evaluate("document.querySelector('.pd-start').click()")
        t0 = time.monotonic(); mark("start: slide " + label())
        time.sleep(1.2)

        for sid in ("intro", "bluecarbon", "system", "problems", "solution"):
            for ln in meta[sid]["lines"]:
                say(ln)
            time.sleep(0.6); next_slide(); time.sleep(1.0)

        # demo 1: the register on the slide, then its guided tour full screen
        for ln in meta["demo-1"]["lines"]:
            say(ln)
        pg.evaluate("document.querySelectorAll('.pd-demo-btn')[1].click()"); time.sleep(0.4)
        pg.evaluate("document.querySelector('.pd-embed-max').click()"); mark("tour opened")
        fr = pg.frame_locator(".pd-frame iframe")
        fr.locator(".tour-panel").wait_for(timeout=20000); time.sleep(2.5)
        steps = meta["demo-1"]["story"]
        for i, step in enumerate(steps):
            mark(f"tour step {i + 1}: " + fr.locator("#tour-h").inner_text())
            for ln in step:
                say(ln)
            if i < len(steps) - 1:
                time.sleep(0.4); fr.locator(".tour-controls .btn-primary").click(); time.sleep(2.2)
        time.sleep(1.2)
        pg.evaluate("document.querySelector('.pd-frame-close').click()"); mark("tour closed"); time.sleep(0.9)
        next_slide(); time.sleep(1.0)

        # demo 2: the hurricane replay full screen, at 3 storm-hours a second (38 s), the narration spread over it
        for ln in meta["demo-2"]["lines"]:
            say(ln)
        time.sleep(2.6)
        pg.evaluate("document.querySelector('.pd-embed-max').click()"); mark("replay opened")
        fr = pg.frame_locator(".pd-frame iframe")
        play = fr.get_by_role("button", name="▶ Play"); play.wait_for(timeout=20000); time.sleep(3.0)
        rp = meta["demo-2"]["replay"]; span = 38.5
        pause = max(GAP, (span - sum(l["dur"] for l in rp)) / (len(rp) - 1))
        play.click(); t_play = now(); mark("replay playing")
        for i, ln in enumerate(rp):
            say(ln, gap=pause if i < len(rp) - 1 else 0)
        time.sleep(max(0, t_play + span - now()) + 2.5)
        mark("replay end: " + fr.locator(".cp-clock, h2, time").first.inner_text()[:40])
        pg.evaluate("document.querySelector('.pd-frame-close').click()"); mark("replay closed"); time.sleep(0.9)
        next_slide(); time.sleep(1.0)

        for ln in meta["recap"]["lines"]:
            say(ln)
        time.sleep(0.6); next_slide(); time.sleep(1.0)
        for ln in meta["questions"]["lines"]:
            say(ln)
        time.sleep(4.0); mark("end")
        ff.stdin.write(b"q"); ff.stdin.flush(); ff.wait(timeout=60); ff = None
        b.close()
    json.dump({"click_after_capture_start": round(t0 - ff_started, 3), "length": events[-1]["t"], "lines": lines, "events": events},
              open(f"{OUT}/timeline.json", "w"), indent=1)
    print("done", events[-1]["t"], "s;", len(lines), "lines")
finally:
    if ff:
        ff.kill()
    xvfb.terminate()

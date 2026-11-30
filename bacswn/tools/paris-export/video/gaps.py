"""First pause in each numbered line ("One: …", "Two: …", "Three: …"): where it is and how long."""
import json, sys, numpy as np, soundfile as sf


def first_gap(a, r, floor=0.012, min_ms=25):
    """(start, end) in samples of the first quiet stretch after speech has begun, or None."""
    win = int(0.005 * r); e = np.sqrt(np.convolve(a ** 2, np.ones(win) / win, "same")); quiet = e < floor
    i = int(np.argmax(~quiet))                      # speech onset
    while i < len(a):
        if quiet[i]:
            j = i
            while j < len(a) and quiet[j]: j += 1
            if (j - i) >= min_ms / 1000 * r and j < len(a) - win: return i, j
            i = j
        else:
            i += 1
    return None
if __name__ == "__main__":
    S = sys.argv[1]
    m = json.load(open(f"{S}/tts/lines.json"))
    for l in [l for v in m.values() for l in v["lines"]]:
        if l["text"].split(":")[0] in ("One", "Two", "Three"):
            a, r = sf.read(l["file"]); g = first_gap(a, r)
            print(f"{l['text'][:44]:46} first pause at {g[0]/r:.2f} s, {1000*(g[1]-g[0])/r:.0f} ms" if g else f"{l['text'][:44]:46} no pause found")

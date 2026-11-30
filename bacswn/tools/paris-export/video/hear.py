"""What a phoneme recogniser hears in a clip, for checking how "Bahamas" is said.

`bah(audio, rate)` returns, for each "b-vowel-h-vowel-m" it finds: the first vowel as heard, how loud the first
syllable is next to the stressed one (dB; negative = weaker, which is what an unstressed "Ba" should be), and
where that first syllable starts and ends in the clip (seconds).
"""
import numpy as np, torch
from transformers import AutoProcessor, AutoModelForCTC

_M = "facebook/wav2vec2-lv-60-espeak-cv-ft"
_proc = _model = None
BAD_FIRST = {"ɪ", "ᵻ", "i", "iː", "ɛ", "e", "eɪ", "iə"}       # "bih-/bee-hamas"


def bah(audio, rate):
    global _proc, _model
    if _model is None:
        _proc = AutoProcessor.from_pretrained(_M); _model = AutoModelForCTC.from_pretrained(_M)
    n = int(len(audio) * 16000 / rate)
    x = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
    with torch.no_grad():
        ids = _model(**_proc(x, sampling_rate=16000, return_tensors="pt")).logits.argmax(-1)[0]
    toks = _proc.tokenizer.convert_ids_to_tokens(ids.tolist()); pad = _proc.tokenizer.pad_token; seq = []
    for i, t in enumerate(toks):
        if t != pad and (not seq or seq[-1][0] != t or toks[i - 1] == pad):
            seq.append([t, i, i])
        elif t != pad:
            seq[-1][2] = i
    out = []
    for k in range(len(seq) - 4):
        if seq[k][0] == "b" and seq[k + 2][0] == "h" and seq[k + 4][0] == "m":
            v1, v2 = seq[k + 1], seq[k + 3]
            db = lambda v: 20 * np.log10(np.sqrt((x[max(0, v[1] - 1) * 320:(v[2] + 2) * 320] ** 2).mean()) + 1e-9)
            out.append((v1[0], round(float(db(v1) - db(v2)), 1), seq[k][1] * 0.02, seq[k + 2][1] * 0.02))   # + the syllable's span, s
    return out

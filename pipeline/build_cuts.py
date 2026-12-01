"""Step 4: build the cut list (segments to keep) for each language.
usage: python pipeline/build_cuts.py "<MONTH YEAR>"
reads  EDITS/<month>/words.json, silences.txt, cuts_spec.json
writes EDITS/<month>/cuts.json   {lang: [{src_in, src_out, tight, cut_after}, ...]}  (frames in the raw file)

Rules (see PLAYBOOK.md / PREFERENCES.md):
- retakes listed in cuts_spec.json are removed (keep the LAST clean take)
- every pause >= 0.30 s is tightened to about 0.2 s, but a cut never eats into a transcribed word
- framing alternates wide (100%) / tight (112%), switching after >= 2.2 s or on every retake join
- NEVER CUT THROUGH SOUND (2026-12-01): every cut edge is checked against the real audio level. If the voice is
  still audible on both sides of an edge (> -35 dB), a segment end is extended until the sound fades (< -40 dB,
  max 0.30 s) and a start is moved earlier the same way. The very last cut of a video (crew's end word) is pulled
  BACK to the quietest point in the last 0.15 s instead, so the next word never leaks in.
  (Word timings from transcription can be ~0.1 s off; the audio is the truth.)
"""
import json, math, os, re, struct, subprocess, sys
import config as C

month = sys.argv[1]
W = C.load(month, "words.json")
SPEC = C.load(month, "cuts_spec.json")
SIL = [tuple(map(float, l.split())) for l in open(os.path.join(C.EDITS_DIR, month, "silences.txt"))
       if len(l.split()) == 2]

PAUSE_MIN, KEEP_BEFORE, KEEP_AFTER = 0.30, 0.12, 0.10   # tighten pauses >= 0.3 s, leave ~0.22 s
ZOOM_MIN_HOLD = 2.2


def norm(t):
    return re.sub(r"[^\wáéíóúñü]", "", t.lower())


def find(lang, word, approx):
    cands = [w for w in W[lang] if norm(w[2]) == norm(word)]
    if not cands:
        raise SystemExit(f"{lang}: word '{word}' not in transcript")
    w = min(cands, key=lambda w: abs(w[0] - approx))
    if abs(w[0] - approx) > 4:
        raise SystemExit(f"{lang}: '{word}' nearest match at {w[0]:.1f}s, expected ~{approx}s")
    return w


_ENV = {}
def _audio():
    if "s" not in _ENV:
        d = subprocess.run(["ffmpeg", "-v", "error", "-i", C.raw_file(month), "-vn", "-ac", "1", "-ar", "8000",
                            "-f", "s16le", "-"], capture_output=True).stdout
        _ENV["s"] = struct.unpack(f"<{len(d) // 2}h", d)
    return _ENV["s"]


def level(t0, t1, SR=8000):
    s = _audio(); a, b = max(0, int(t0 * SR)), int(t1 * SR); w = s[a:b]
    if not w: return -120.0
    return 20 * math.log10(max(math.sqrt(sum(x * x for x in w) / len(w)), 1) / 32768)


LOUD, QUIET, MAX_SNAP = -35.0, -40.0, 0.30


def snap_edges(keeps):
    """keeps: [[start_s, end_s, kind], ...] -> same, with edges moved off audible sound. Returns (keeps, changes)."""
    changes = []
    for i, k in enumerate(keeps):
        a, b = k[0], k[1]
        last = i == len(keeps) - 1
        if level(b - 0.03, b) > LOUD and level(b, b + 0.04) > LOUD:
            if last:   # final end: pull back to the quietest 10 ms in the last 0.15 s
                cands = [b - j * 0.01 for j in range(0, 16)]
                nb = min(cands, key=lambda t: level(t - 0.01, t))
            else:
                lim = min(b + MAX_SNAP, keeps[i + 1][0] - 0.05)
                nb = b
                while nb < lim and level(nb, nb + 0.01) > QUIET: nb += 0.01
                nb = min(nb + 0.02, lim)   # small safety margin so frame rounding never lands back in the sound
            changes.append((i, "end", round(b, 3), round(nb, 3))); k[1] = nb
        if level(a - 0.04, a) > LOUD and level(a, a + 0.03) > LOUD:
            lim = max(a - MAX_SNAP, (keeps[i - 1][1] + 0.05) if i else a - MAX_SNAP)
            na = a
            while na > lim and level(na - 0.01, na) > QUIET: na -= 0.01
            na = max(na - 0.02, lim)
            changes.append((i, "start", round(a, 3), round(na, 3))); k[0] = na
    return keeps, changes


def build(lang):
    sp = SPEC[lang]
    t0 = find(lang, *sp["start"])[0] - 0.20
    t1 = find(lang, *sp["end"])[1] + sp.get("end_pad", 0.0)
    rem = []
    for (a, ta), (b, tb), _why in sp["cuts"]:
        wa, wb = find(lang, a, ta), find(lang, b, tb)
        rem.append((wa[0] - 0.04, wb[0] - 0.10, "retake"))
    words = [w for w in W[lang] if "(" not in w[2]]
    for s, e in SIL:
        if e - s >= PAUSE_MIN and e > t0 and s < t1:
            a, b = s + KEEP_BEFORE, e - KEEP_AFTER
            for ws, we, _ in words:                       # never eat into a word
                if min(b, we) - max(a, ws) > 0.04:
                    if (ws + we) / 2 < (a + b) / 2: a = max(a, we + 0.04)
                    else: b = min(b, ws - 0.06)
            if b - a >= 0.12:
                rem.append((a, b, "pause"))
    rem.sort()
    keeps, cur = [], t0
    for s, e, k in rem:
        s, e = max(s, t0), min(e, t1)
        if e <= cur: continue
        if s > cur:
            keeps.append([cur, s, k]); cur = e
        else:
            cur = max(cur, e)
            if keeps: keeps[-1][2] = "retake" if "retake" in (k, keeps[-1][2]) else k
    keeps.append([cur, t1, "end"])
    keeps = [k for k in keeps if k[1] - k[0] >= 0.20]
    keeps, changes = snap_edges(keeps)
    for ch in changes:
        print(f"  {lang}: segment {ch[0]} {ch[1]} moved {ch[2]:.3f}s -> {ch[3]:.3f}s (was cutting through sound)")
    out, zoom, since = [], 0, 0.0
    for i, (s, e, kind) in enumerate(keeps):
        if i > 0 and (since >= ZOOM_MIN_HOLD or keeps[i - 1][2] == "retake"):
            zoom ^= 1; since = 0.0
        since += e - s
        out.append(dict(src_in=round(s * C.FPS), src_out=round(e * C.FPS), tight=zoom, cut_after=kind))
    return out, t1 - t0


res = {}
for lang in SPEC:
    if lang.startswith("_"): continue
    segs, raw_len = build(lang)
    dur = sum(x["src_out"] - x["src_in"] for x in segs) / C.FPS
    res[lang] = segs
    print(f"{lang}: raw {raw_len:.1f}s -> {dur:.1f}s ({int(dur // 60)}:{dur % 60:04.1f}), {len(segs)} segments")
C.save(month, "cuts.json", res)

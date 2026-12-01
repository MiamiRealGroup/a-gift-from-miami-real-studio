"""QC B1/B2/B4: measure every B-roll shot in the plan, frame by frame. (rule zero)
usage: python pipeline/broll_check.py "<MONTH YEAR>"            -> every shot used in broll_plan.json "plan"
       python pipeline/broll_check.py "<MONTH YEAR>" SHOT ...    -> only these shots (e.g. new candidates)
reads  EDITS/<month>/broll_plan.json, key_numbers.json, ROLL B/
writes EDITS/<month>/qc_broll.json and contact strips in _work/<month>/broll_check/

Per shot, three independent measurements (the 1 frame/s check used before 2026-12-01 missed cuts):
 1. LENGTH  2.5-4.0 s.
 2. HARD CUTS  ffmpeg scdet on EVERY frame of the window (score >= 8 = a cut).
 3. DISSOLVES / WIPES / FLASHES  scdet does not see these. On every native source frame: the brightness histogram
    0.3 s apart (a scene change moves it, camera motion does not) and 1-2 frame flashes.
Then strips are written for the eye: 12 frames across the shot, plus 0.1 s at each end (catches 1-2 frame flashes).
Every flag must be looked at; a strip with burned-in text, prices, addresses or another brand's logo also fails
(your own channel logo can be allowed: record that in PREFERENCES.md).
Plan checks: no shot overlaps another shot or a key number on screen (key numbers stay on the host's face).
"""
import json, os, re, subprocess, sys
import config as C

month = sys.argv[1]
P = C.load(month, "broll_plan.json")
SHOTS = P["shots"]
only = sys.argv[2:]
used = sorted({n for plan in P["plan"].values() for _, n in plan})
names = only or used
OUT = C.work_dir(month, "broll_check")
MIN_LEN, MAX_LEN, SCDET = 2.5, 4.0, 8.0


def src(f): return os.path.join(C.BROLL_DIR, f)


def hard_cuts(f, a, d):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", src(f), "-vf",
                        "scale=320:-2,scdet=threshold=6:sc_pass=0", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    hits = re.findall(r"lavfi\.scd\.score:\s*([\d.]+),\s*lavfi\.scd\.time:\s*([\d.]+)", o)
    return [(round(a + float(t), 2), round(float(s), 1)) for s, t in hits if float(s) >= SCDET]


def frames(f, a, d, w=64, h=36):
    """Every source frame (native fps, so 25 fps footage has no duplicated frames) as small grey images."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0",
                        src(f)], capture_output=True, text=True).stdout.strip().split("/")
    fps = int(r[0]) / int(r[1] if len(r) > 1 else 1)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", src(f), "-vf",
                          f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = w * h
    return fps, [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]


def hist(fr):
    h = [0] * 16
    for x in fr: h[x >> 4] += 1
    return [v / len(fr) for v in h]


def diff(x, y): return sum(abs(p - q) for p, q in zip(x, y)) / len(x)


# Calibrated on Nov 2026 (20 approved + 12 rejected shots): clean shots incl. fast drone moves <= 0.17, a pan that
# reveals the sky (CG_EXT) 0.27; every dissolve/wipe/scene change >= 0.37.  0.25-0.33 = "LOOK" (listed, not failed).
HIST_JUMP, HIST_LOOK = 0.33, 0.25


def soft_cuts(f, a, d):
    """Dissolves, wipes and flashes that scdet misses.
    - scene change: the brightness histogram 0.3 s apart changes > HIST_JUMP (camera motion keeps the histogram;
      a dissolve or wipe to another scene does not).
    - flash: one or two frames that differ hugely from the frame before and then the picture comes back."""
    fps, fr = frames(f, a, d)
    if len(fr) < 4: return []
    flags, H, gap = [], [hist(x) for x in fr], max(2, round(fps * 0.3))
    j = [(i, sum(abs(p - q) for p, q in zip(H[i - gap], H[i]))) for i in range(gap, len(fr))]
    i, v = max(j, key=lambda x: x[1])
    if v > HIST_LOOK:
        kind = "scene change (dissolve/wipe/cut)" if v > HIST_JUMP else "LOOK: big brightness change (camera move?)"
        flags.append((kind, round(a + (i - gap) / fps, 2), round(a + i / fps, 2), round(v, 2)))
    ch = [diff(fr[i - 1], fr[i]) for i in range(1, len(fr))]
    med = max(sorted(ch)[len(ch) // 2], 0.5)
    for i in range(1, len(fr) - 3):
        jump = diff(fr[i - 1], fr[i])
        if jump > max(10, 4 * med) and min(diff(fr[i - 1], fr[i + k]) for k in (2, 3)) < 0.5 * jump:
            flags.append(("flash", round(a + i / fps, 2), round(a + (i + 1) / fps, 2), round(jump, 1)))
    return flags


def strips(name, f, a, d):
    ts = [a + 0.02 + k * (d - 0.06) / 11 for k in range(12)]
    ins = sum([["-ss", f"{t:.3f}", "-i", src(f)] for t in ts], [])
    fc = "".join(f"[{i}:v]scale=240:135,setsar=1[v{i}];" for i in range(12)) + "".join(f"[v{i}]" for i in range(12)) + "xstack=inputs=12:layout=" + \
         "|".join(f"{(i % 6) * 240}_{(i // 6) * 135}" for i in range(12)) + "[o]"
    p1 = os.path.join(OUT, f"{name}_12.jpg")
    C.ffmpeg(*ins, "-filter_complex", fc, "-map", "[o]", "-frames:v", "1", p1)
    p2 = os.path.join(OUT, f"{name}_ends.jpg")   # first 0.1 s and last 0.1 s, every frame
    C.ffmpeg("-ss", f"{a:.3f}", "-t", "0.1", "-i", src(f), "-ss", f"{a + d - 0.1:.3f}", "-t", "0.1", "-i", src(f), "-filter_complex",
             "[0:v]fps=30,scale=240:135,tile=3x1[s];[1:v]fps=30,scale=240:135,tile=3x1[e];[s][e]vstack[o]", "-map", "[o]",
             "-frames:v", "1", p2)
    return p1, p2


rep, fails = {"shots": {}, "plan": {}}, 0
for name in names:
    f, a, d = SHOTS[name][:3]
    hc = hard_cuts(f, a, d); sc = soft_cuts(f, a, d); s12, se = strips(name, f, a, d)
    ok_len = MIN_LEN - 0.01 <= d <= MAX_LEN + 0.01
    real = [x for x in sc if not x[0].startswith("LOOK")]
    status = "PASS" if ok_len and not hc and not real else "FAIL"
    if status == "PASS" and sc: status = "PASS (look at strip)"
    fails += status == "FAIL"
    rep["shots"][name] = dict(file=f, src_in=a, dur=d, length_ok=ok_len, hard_cuts=hc, soft_cuts=sc, strips=[s12, se], status=status)
    print(f"{name:12s} {d:4.1f}s  len {'ok' if ok_len else 'BAD'}  hard cuts {len(hc)}  dissolves/flashes {len(real)}  -> {status}"
          + (f"   {hc} {sc}" if hc or sc else ""))

if not only:
    kn = C.load(month, "key_numbers.json")
    for lang, plan in P["plan"].items():
        wins = sorted((t, t + SHOTS[n][2], n) for t, n in plan)
        nums = [(x[0], x[3] if len(x) > 3 else x[0] + 4.0, x[1]) for x in kn.get(lang, [])]
        prob = [f"{w1[2]} overlaps {w2[2]}" for w1, w2 in zip(wins, wins[1:]) if w2[0] < w1[1]]
        prob += [f"{n} covers key number {k[2]} at {C.tc(k[0])}" for s, e, n in wins for k in nums if s < k[1] and k[0] < e]
        rep["plan"][lang] = prob; fails += len(prob)
        print(f"{lang.upper()} plan: {len(wins)} shots, overlaps / shots over a key number: {len(prob)} {prob if prob else ''}")

C.save(month, "qc_broll.json", rep)
print(f"\nStrips to LOOK at (text, logos, flashes): {OUT}")
print("ALL PASS (measured) - still look at the strips" if not fails else f"{fails} FAIL(S): fix or replace, then re-run")
sys.exit(1 if fails else 0)

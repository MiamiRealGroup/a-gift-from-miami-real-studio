"""QC E7b: does any cut go through sound?  (rule zero: measure every edge, every language)
usage: python pipeline/cut_edges.py "<MONTH YEAR>"
reads  EDITS/<month>/cuts.json + the raw recording
writes EDITS/<month>/qc_cut_edges.json

For every kept segment it measures the raw audio level just inside and just outside both edges.
An edge FAILS when the sound is above -35 dB on BOTH sides: the cut chops a word (or lets the next one leak in),
unless the cut itself lands in a quiet dip (the 20 ms around it < -35 dB), e.g. between two words said with no pause.
build_cuts.py already moves edges off sound; this is the independent re-measure after ANY cut change.
Pass: 0 failing edges. (On its first real use it found a clipped word and an ending that leaked into the next word.)
"""
import json, math, os, struct, subprocess, sys
import config as C

LOUD = -35.0
month = sys.argv[1]
cuts = C.load(month, "cuts.json")
d = subprocess.run(["ffmpeg", "-v", "error", "-i", C.raw_file(month), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                   capture_output=True).stdout
S, SR = struct.unpack(f"<{len(d) // 2}h", d), 8000


def lvl(t0, t1):
    w = S[max(0, int(t0 * SR)):int(t1 * SR)]
    if not w: return -120.0
    return 20 * math.log10(max(math.sqrt(sum(x * x for x in w) / len(w)), 1) / 32768)


rep, total_bad = {}, 0
for lang, segs in cuts.items():
    if lang.startswith("_"): continue
    flags, tl = [], 0.0
    for i, c in enumerate(segs):
        a, b = c["src_in"] / C.FPS, c["src_out"] / C.FPS
        in_end, out_end = lvl(b - 0.03, b), lvl(b, b + 0.04)
        out_start, in_start = lvl(a - 0.04, a), lvl(a, a + 0.03)
        if in_end > LOUD and out_end > LOUD and lvl(b - 0.01, b + 0.01) > LOUD:
            flags.append(dict(edge="END", seg=i, src_s=round(b, 3), inside_db=round(in_end, 1), outside_db=round(out_end, 1),
                              tc=C.tc(tl + b - a)))
        if in_start > LOUD and out_start > LOUD and lvl(a - 0.01, a + 0.01) > LOUD:
            flags.append(dict(edge="START", seg=i, src_s=round(a, 3), inside_db=round(in_start, 1), outside_db=round(out_start, 1),
                              tc=C.tc(tl)))
        tl += b - a
    rep[lang] = flags; total_bad += len(flags)
    print(f"{lang.upper()}: {len(segs)} segments, {2 * len(segs)} cut edges -> cutting through sound: {len(flags)}"
          f"  {'PASS' if not flags else 'FAIL'}")
    for f in flags:
        print(f"   {f['edge']:5s} seg {f['seg']:3d} at {f['tc']}  inside {f['inside_db']} dB / outside {f['outside_db']} dB")
C.save(month, "qc_cut_edges.json", rep)
sys.exit(1 if total_bad else 0)

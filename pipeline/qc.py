"""Audio quality check with PASS/FAIL against the acceptance criteria (QC CHECKLIST.md).
usage: python pipeline/qc.py <audio or video file> [--offset SECONDS_TO_PRINT_AS_TIMECODE]

Checks
  integrated loudness   -14.0 +/- 0.5 LUFS
  true/sample peak      <= -1.0 dBFS
  loud moments          0 moments > +4 LU above the speech median (400 ms momentary)
  short bursts          0 bursts  > +9 dB above the median 50 ms RMS
  phrase evenness       phrase loudness spread p10-p90 <= 2.0 dB, 0 phrase-to-phrase jumps > 3 dB
Timestamps are printed as Resolve timecode (01:00:00:00 = start of the timeline).
"""
import array, math, re, subprocess, sys
import config as C

f = sys.argv[1]
err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vn", "-af", "ebur128=peak=sample:metadata=1,ametadata=print",
                      "-f", "null", "-"], capture_output=True, text=True, errors="ignore").stderr
I = float(re.search(r"Integrated loudness:\s+I:\s+(-?[\d.]+)", err).group(1))
peak = float(re.search(r"Sample peak:\s+Peak:\s+(-?[\d.]+|-inf)", err).group(1))
rows, cur = [], None
for l in err.splitlines():
    m = re.search(r"pts_time:([\d.]+)", l)
    if m: cur = float(m.group(1)); continue
    m = re.search(r"r128\.M=(-?[\d.]+)", l)
    if m and cur is not None: rows.append((cur, float(m.group(1)))); cur = None
speech = sorted(v for _, v in rows if v > -35)
med = speech[len(speech) // 2]


def pcm(sr, af):
    return array.array("h", subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", f, "-vn", "-ac", "1", "-ar", str(sr),
                                            "-af", af, "-f", "s16le", "-"], capture_output=True).stdout)


def merge(v, gap):
    out = []
    for t, x in v:
        if out and t - out[-1][0] < gap: out[-1] = (out[-1][0], max(out[-1][1], x))
        else: out.append((t, x))
    return out


hot = merge([(t, v - med) for t, v in rows if v - med > 4], 1.0)
a = pcm(16000, "highpass=f=100"); w = 800
r = [(i / 16000, 10 * math.log10(sum(x * x for x in a[i:i + w]) / w / 32768 ** 2 + 1e-12)) for i in range(0, len(a) - w, w)]
rs = sorted(d for _, d in r if d > -45); rmed = rs[len(rs) // 2]
bursts = merge([(t, d - rmed) for t, d in r if d - rmed > 9], 0.5)

a = pcm(8000, "highpass=f=100,treble=g=4:f=1700:t=s"); w = 160
db = [10 * math.log10(sum(x * x for x in a[i:i + w]) / w / 32768 ** 2 + 1e-12) for i in range(0, len(a) - w, w)]
top = sorted(db)[int(.98 * len(db))]
phr, cur_p, gap = [], [], 0
for d in db:
    if d > top - 30: cur_p.append(d); gap = 0
    else:
        gap += 1
        if gap >= 8 and cur_p:
            if len(cur_p) >= 25: phr.append(cur_p)
            cur_p = []
if len(cur_p) >= 25: phr.append(cur_p)
L = [10 * math.log10(sum(10 ** (d / 10) for d in p) / len(p)) for p in phr]
q = lambda v, p: sorted(v)[int(p * (len(v) - 1))]
spread = q(L, .9) - q(L, .1)
jumps = [abs(L[i + 1] - L[i]) for i in range(len(L) - 1)]
big = sum(j > 3 for j in jumps)

ok = lambda b: "PASS" if b else "FAIL"
checks = [
    ("Integrated loudness", f"{I:.1f} LUFS (target -14.0)", abs(I + 14) <= 0.5),
    ("Peak", f"{peak:.1f} dBFS (max -1.0)", peak <= -1.0),
    ("Loud moments >+4 LU", f"{len(hot)}" + (f"  at {', '.join(C.tc(t) for t, _ in hot[:8])}" if hot else ""), not hot),
    ("Short bursts >+9 dB", f"{len(bursts)}" + (f"  at {', '.join(C.tc(t) for t, _ in bursts[:8])}" if bursts else ""), not bursts),
    ("Phrase spread p10-p90", f"{spread:.1f} dB (max 2.0)", spread <= 2.0),
    ("Phrase jumps >3 dB", f"{big} (max jump {max(jumps):.1f} dB)", big == 0),
]
print(f"QC  {f}")
for name, val, good in checks:
    print(f"  [{ok(good)}] {name:24s} {val}")
print("RESULT:", "ALL PASS" if all(g for *_, g in checks) else "NEEDS WORK")
sys.exit(0 if all(g for *_, g in checks) else 1)

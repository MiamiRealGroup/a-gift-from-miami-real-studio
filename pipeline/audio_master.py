"""Step 6: build the final dialogue audio master for one language, straight from the RAW file.
usage: python pipeline/audio_master.py "<MONTH YEAR>" <en|es>
writes AUDIO MASTERS/<month>/<month> - <LANG> - DIALOGUE MASTER.wav  (48 kHz, 24-bit, stereo)

Why it exists (see PREFERENCES.md): Resolve's Dialogue Leveler / Voice Isolation reset at every
jump cut and blast the first syllable (+8-10 LU spikes). So the dialogue is rebuilt outside Resolve:
  sample-exact cut (same segments as the timeline) -> highpass + de-ess + gentle comp
  -> 3 leveling passes (per-phrase gain toward the median + per-word ceiling, perceptually weighted,
     50 ms look-ahead, smooth gain map) -> fast comp -> fixed gain to -14 LUFS -> 2 limiters.
The result goes on track A2 in Resolve; A1 (camera audio) is disabled.
"""
import json, math, os, struct, subprocess, sys, wave, array
import config as C

month, lang = sys.argv[1], sys.argv[2]
RAW = C.raw_file(month)
segs = C.load(month, "cuts.json")[lang]
W = C.work_dir(month, "audio")
tmp = lambda n: os.path.join(W, f"{lang}_{n}")
out_dir = os.path.join(C.MASTERS_DIR, month); os.makedirs(out_dir, exist_ok=True)
OUT = os.path.join(out_dir, f"{month} - {C.LANGS[lang]} - DIALOGUE MASTER.wav")
TARGET_LUFS = -14.0

# 1) sample-exact cut from RAW: atrim per segment + concat, mono
n = len(segs)
fc = f"[0:a]pan=mono|c0=0.5*c0+0.5*c1,asplit={n}" + "".join(f"[s{i}]" for i in range(n)) + ";"
fc += "".join(f"[s{i}]atrim=start_sample={s['src_in'] * C.SPF}:end_sample={s['src_out'] * C.SPF},asetpts=N/SR/TB[t{i}];"
              for i, s in enumerate(segs))
fc += "".join(f"[t{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[o]"
open(tmp("sel.txt"), "w").write(fc)
C.ffmpeg("-i", RAW, "-vn", "-/filter_complex", tmp("sel.txt"), "-map", "[o]", "-ar", str(C.SR), "-c:a", "pcm_f32le", tmp("cut.wav"))
exp = sum(s["src_out"] - s["src_in"] for s in segs) * C.SPF
got = int(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=duration_ts", "-of", "csv=p=0", tmp("cut.wav")],
                               capture_output=True, text=True).stdout.strip() or 0))
assert got == exp, f"cut audio is {got} samples, timeline needs {exp}"

# 2) pre-chain
C.ffmpeg("-i", tmp("cut.wav"), "-af", "highpass=f=70,deesser=i=0.35:m=0.5:f=0.5,"
         "acompressor=threshold=-30dB:ratio=2:attack=15:release=200:knee=6", "-c:a", "pcm_f32le", tmp("pre.wav"))


# 3) leveling pass: phrase gain + word ceiling as a smooth gain map
def level_pass(inp, outp, strength, ceil, pause_db, tag):
    sr = 16000; w = sr // 100
    a = array.array("h", subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", inp, "-ac", "1", "-ar", str(sr),
                                         "-af", "highpass=f=100,treble=g=4:f=1700:t=s,volume=-6dB", "-f", "s16le", "-"],
                                        capture_output=True).stdout)
    p = [sum(x * x for x in a[i:i + w]) / w / 32768 ** 2 + 1e-12 for i in range(0, len(a) - w + 1, w)]
    db = [10 * math.log10(v) for v in p]
    N = len(db)
    top = sorted(db)[int(.98 * N)]
    voiced = [d > top - 30 for d in db]
    phr, st, gap, last = [], None, 0, 0
    for i, v in enumerate(voiced):
        if v:
            if st is None: st = i
            gap = 0; last = i
        elif st is not None:
            gap += 1
            if gap >= 16: phr.append((st, last)); st = None
    if st is not None: phr.append((st, last))
    phr = [(s, e) for s, e in phr if e - s >= 20]
    pl = [10 * math.log10(sum(p[s:e + 1]) / (e - s + 1)) for s, e in phr]
    T = sorted(pl)[len(pl) // 2]
    g = [pause_db] * N
    for (s, e), l in zip(phr, pl):
        gp = max(-6, min(6, (T - l) * strength))
        for i in range(max(0, s - 8), min(N, e + 9)): g[i] = gp
    pg = [p[i] * 10 ** (g[i] / 10) for i in range(N)]
    H = 7; L150 = []; acc = sum(pg[:H + 1])
    for i in range(N):
        if i > 0:
            if i + H < N: acc += pg[i + H]
            if i - H - 1 >= 0: acc -= pg[i - H - 1]
        cnt = min(N - 1, i + H) - max(0, i - H) + 1
        L150.append(10 * math.log10(max(acc, 1e-12) / cnt))
    red = [min(0.0, (T + ceil) - L150[i]) if voiced[i] else 0.0 for i in range(N)]
    red = [min(red[max(0, i - 5):i + 6]) for i in range(N)]
    g = [g[i] + red[i] for i in range(N)]
    K = 3
    sm = [sum(g[max(0, i - K):i + K + 1]) / len(g[max(0, i - K):i + K + 1]) for i in range(N)]
    sm += [sm[-1]] * 100
    env = tmp(f"env{tag}.wav")
    with wave.open(env, "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(100)
        wv.writeframes(b"".join(struct.pack("<h", int(max(-32000, min(32000, v * 1000)))) for v in sm))
    C.ffmpeg("-i", inp, "-i", env, "-filter_complex",
             f"[1:a]aresample={C.SR}:filter_type=cubic,aeval=exprs='pow(10\\,val(0)*32.768/20)':c=mono[gn];[0:a][gn]amultiply[o]",
             "-map", "[o]", "-c:a", "pcm_f32le", outp)
    os.remove(env)
    return len(phr), sum(1 for i in range(1, N) if red[i] < -0.5 and red[i - 1] >= -0.5)


ph, h1 = level_pass(tmp("pre.wav"), tmp("l1.wav"), 0.85, 2.5, -6.0, "1")
_, h2 = level_pass(tmp("l1.wav"), tmp("l2a.wav"), 0.9, 1.5, 0.0, "2")
_, h3 = level_pass(tmp("l2a.wav"), tmp("l2.wav"), 0.9, 1.5, 0.0, "3")
C.ffmpeg("-i", tmp("l2.wav"), "-af", "acompressor=threshold=-22dB:ratio=3:attack=2:release=50:knee=4", "-c:a", "pcm_f32le", tmp("lev.wav"))
I = float(subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", tmp("lev.wav"), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr.split("Summary:")[1].split("I:")[1].split("LUFS")[0])
G = TARGET_LUFS - 3.01 - I   # measured mono; dual-mono stereo reads +3.01 LU
C.ffmpeg("-i", tmp("lev.wav"), "-af", f"volume={G:.2f}dB,alimiter=limit=0.75:attack=10:release=80:level=false,"
         f"alimiter=limit=0.75:attack=2:release=40:level=false,pan=stereo|c0=c0|c1=c0,apad,atrim=end_sample={exp}",
         "-ar", str(C.SR), "-c:a", "pcm_s24le", OUT)
for f in ("cut.wav", "pre.wav", "l1.wav", "l2a.wav", "l2.wav", "lev.wav", "sel.txt"):
    os.remove(tmp(f))
print(f"{lang}: {ph} phrases, loud words reduced {h1}+{h2 + h3}, static gain {G:+.1f} dB -> {OUT}")

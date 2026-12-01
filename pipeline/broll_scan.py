"""Step 7 helper: contact sheets for finding CLEAN B-roll windows (no burned-in text, prices, transitions).
usage:
  python pipeline/broll_scan.py overview                 -> one sheet per ROLL B clip, 1 frame / 4 s
  python pipeline/broll_scan.py scan "<file>" START DUR  -> 1 frame / s, 8 per row (tile k = START + k s)
  python pipeline/broll_scan.py check "<MONTH YEAR>"     -> 4 frames (in, 1/3, 2/3, out) per shot in broll_plan.json
Sheets are written to _work/broll/. Look at them, then pick windows of 2.5-4 s that stay clean.
"""
import glob, json, os, subprocess, sys
import config as C

OUT = C.work_dir("broll")
mode = sys.argv[1]


def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)


if mode == "overview":
    for i, f in enumerate(sorted(glob.glob(os.path.join(C.BROLL_DIR, "*.mp4"))), 1):
        ff("-i", f, "-vf", "fps=1/4,scale=320:-2,tile=6x6:padding=2", "-frames:v", "1", os.path.join(OUT, f"sheet_{i:02d}.jpg"))
        print(f"sheet_{i:02d}.jpg  {os.path.basename(f)}")
elif mode == "scan":
    f, start, dur = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    rows = int(dur // 8) + 1
    name = os.path.join(OUT, f"scan_{os.path.splitext(os.path.basename(f))[0][:20]}_{int(start)}.jpg")
    ff("-ss", str(start), "-t", str(dur), "-i", os.path.join(C.BROLL_DIR, f), "-vf", f"fps=1,scale=240:-2,tile=8x{rows}:padding=2",
       "-frames:v", "1", name)
    print(name)
elif mode == "check":
    shots = C.load(sys.argv[2], "broll_plan.json")["shots"]
    rows = []
    for k, (f, a, d) in shots.items():
        ins = sum([["-ss", str(t), "-i", os.path.join(C.BROLL_DIR, f)] for t in (a + .03, a + d * .33, a + d * .66, a + d - .07)], [])
        fc = "".join(f"[{i}:v]scale=320:180,setsar=1[v{i}];" for i in range(4)) + "".join(f"[v{i}]" for i in range(4)) + "hstack=4[o]"
        p = os.path.join(OUT, f"shot_{k}.jpg"); rows.append(p)
        ff(*ins, "-filter_complex", fc, "-map", "[o]", "-frames:v", "1", p)
    for n in range(0, len(rows), 12):
        grp = rows[n:n + 12]
        ff(*sum([["-i", p] for p in grp], []), "-filter_complex", "".join(f"[{i}:v]" for i in range(len(grp))) + f"vstack={len(grp)}",
           "-frames:v", "1", os.path.join(OUT, f"check_{n // 12}.jpg"))
        print(os.path.join(OUT, f"check_{n // 12}.jpg"), "rows:", [os.path.basename(p)[5:-4] for p in grp])

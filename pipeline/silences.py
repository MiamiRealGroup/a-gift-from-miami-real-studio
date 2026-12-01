"""Step 2: find every pause in the raw recording (-45 dB, >= 0.25 s).
usage: python pipeline/silences.py "<MONTH YEAR>"
writes EDITS/<month>/silences.txt  (one "start end" pair per line, seconds in the raw file)
"""
import re, subprocess, sys, os
import config as C

month = sys.argv[1]
err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", C.raw_file(month), "-vn",
                      "-af", "silencedetect=noise=-45dB:d=0.25", "-f", "null", "-"],
                     capture_output=True, text=True, errors="ignore").stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
with open(os.path.join(C.month_dir(month), "silences.txt"), "w") as f:
    for s, e in zip(starts, ends):
        f.write(f"{s}\t{e}\n")
print(f"{len(ends)} pauses written")

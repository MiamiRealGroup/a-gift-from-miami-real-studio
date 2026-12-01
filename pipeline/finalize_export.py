"""Final export: re-encode the Resolve render's picture to a sensible size and put the dialogue master
on it bit-exact, then check sync length and audio QC.
usage: python pipeline/finalize_export.py "<MONTH YEAR>" <en|es> <version>
in : EXPORTS/<month>/_resolve_<month> - <LANG> - <version>.mp4   (from pipeline/resolve/render.py)
     AUDIO MASTERS/<month>/<month> - <LANG> - DIALOGUE MASTER.wav
out: EXPORTS/<month>/<YouTube title>.mp4 (from EDITS/<month>/titles.json), else <month> - <LANG> - <version>.mp4
     A CLEAN version (no B-roll, no text) has "clean" in <version> (e.g. v1-clean) -> "<YouTube title> - CLEAN.mp4"
     (H.264 NVENC CQ18 ~20 Mbps, AAC 320k)
Falls back to libx264 CRF 18 when there is no NVIDIA GPU.
"""
import os, subprocess, sys
import config as C

month, lang, ver = sys.argv[1], sys.argv[2], sys.argv[3]
L = C.LANGS[lang]
src = os.path.join(C.EXPORTS_DIR, month, f"_resolve_{month} - {L} - {ver}.mp4")
wav = os.path.join(C.MASTERS_DIR, month, f"{month} - {L} - DIALOGUE MASTER.wav")
import json, re
def file_title(t):  # Windows can't use \ / : * ? " < > | in file names
    t = t.replace(":", " -").replace("?", "").replace("*", "").replace('"', "'")
    return re.sub(r'[\/<>|]', "-", re.sub(r"\s+", " ", t)).strip(" .")
tfile = os.path.join(C.EDITS_DIR, month, "titles.json")
title = json.load(open(tfile, encoding="utf-8")).get(lang) if os.path.exists(tfile) else None
# final file = the YouTube title; without a title it falls back to "<month> - <LANG> - <ver>"
clean = " - CLEAN" if "clean" in ver.lower() and title else ""   # FULL vs CLEAN versions (PLAYBOOK step 0)
out = os.path.join(C.EXPORTS_DIR, month, (file_title(title) + clean if title else f"{month} - {L} - {ver}") + ".mp4")
venc = ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "18", "-b:v", "0", "-maxrate", "40M", "-bufsize", "80M"]
try:
    C.ffmpeg("-i", src, "-i", wav, "-map", "0:v", "-map", "1:a", *venc, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k",
             "-shortest", "-movflags", "+faststart", out)
except subprocess.CalledProcessError:
    C.ffmpeg("-i", src, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", out)
dur = lambda f, s: float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", "stream=duration",
                                         "-of", "csv=p=0", f], capture_output=True, text=True).stdout.split()[0])
dv, da = dur(out, "v:0"), dur(out, "a:0")
print(f"{out}\n  video {dv:.2f}s  audio {da:.2f}s  diff {abs(dv - da) * 1000:.0f} ms  size {os.path.getsize(out) / 1e9:.2f} GB")
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "qc.py"), out])

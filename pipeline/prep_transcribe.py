"""Make a WAV of the raw recording starting at a given second, so Resolve can transcribe that part
in its own language (Resolve locks onto one language per clip).
usage: python pipeline/prep_transcribe.py "<MONTH YEAR>" <lang> <start_seconds>
writes _work/<month>/transcribe_<month>_<lang>_from_<start>s.wav
"""
import os, sys
import config as C

month, lang, start = sys.argv[1], sys.argv[2], float(sys.argv[3])
out = os.path.join(C.work_dir(month), f"transcribe_{month}_{lang}_from_{int(start)}s.wav")
C.ffmpeg("-ss", str(start), "-i", C.raw_file(month), "-vn", "-ac", "1", "-ar", "48000", out)
print(out)

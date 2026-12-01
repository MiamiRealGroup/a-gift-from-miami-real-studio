"""Shared paths and constants for the editing pipeline. Your house style is in style.json (project root).

The project root is the folder that contains this `pipeline/` folder, so the system works
wherever the repository is cloned. Media folders (RAW VIDEOS, ROLL B, ...) live next to it
but are NOT in git (see .gitignore).
"""
import json, os, subprocess, glob

ROOT = os.environ.get("EDITOR_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW_DIR = os.path.join(ROOT, "RAW VIDEOS")
BROLL_DIR = os.path.join(ROOT, "ROLL B")
EDITS_DIR = os.path.join(ROOT, "EDITS")          # per-month data + notes (in git)
MASTERS_DIR = os.path.join(ROOT, "AUDIO MASTERS")
EXPORTS_DIR = os.path.join(ROOT, "EXPORTS")
WORK_DIR = os.path.join(ROOT, "_work")           # big temporary files (NOT in git)
LUT_DIR = os.path.join(ROOT, "luts")
RESOLVE_LUT_DIR = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT\MCP"

FPS = 30            # timeline / camera frame rate
SR = 48000          # audio sample rate
SPF = SR // FPS     # audio samples per video frame (1600)
TC_START = 108000   # Resolve timelines start at 01:00:00:00 (= 108000 frames at 30 fps)
with open(os.path.join(ROOT, "style.json"), encoding="utf-8") as _f:
    STYLE = json.load(_f)
LANGS = STYLE.get("languages") or {"en": "ENGLISH"}
SKIN = STYLE.get("skin_target")   # {"hue": [lo, hi], "sat": [lo, hi]} or None (= not judged)


def month_dir(month):
    d = os.path.join(EDITS_DIR, month)
    os.makedirs(d, exist_ok=True)
    return d


def work_dir(month, *sub):
    d = os.path.join(WORK_DIR, month, *sub)
    os.makedirs(d, exist_ok=True)
    return d


def raw_file(month):
    """The raw recording for a month (first video file in RAW VIDEOS/<month>)."""
    vids = sorted(f for ext in ("mp4", "mov", "MP4", "MOV") for f in glob.glob(os.path.join(RAW_DIR, month, f"*.{ext}")))
    if not vids:
        raise SystemExit(f"No video found in {os.path.join(RAW_DIR, month)}")
    return vids[0]


def script_file(month, lang):
    return os.path.join(EDITS_DIR, month, f"SCRIPT - {LANGS[lang]}.md")


def load(month, name):
    with open(os.path.join(EDITS_DIR, month, name), encoding="utf-8") as f:
        return json.load(f)


def save(month, name, data):
    with open(os.path.join(month_dir(month), name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def tc(seconds):
    """Timeline seconds -> Resolve timecode string (01:00:00:00 based)."""
    f = round(seconds * FPS) + TC_START
    return f"{f // (3600 * FPS):02d}:{f // (60 * FPS) % 60:02d}:{f // FPS % 60:02d}:{f % FPS:02d}"

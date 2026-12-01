# Run inside Resolve via run_script_unsafe.
# Needs ROOT, MONTH and PARTS = [("en", 0), ("es", 535)]: language + where that part starts in the raw (seconds).
# Resolve's auto-language locks onto ONE language per clip, so every part after the first is transcribed
# from a WAV that starts at that point (make it first: python pipeline/prep_transcribe.py MONTH es 535).
# Set FORCE = True to re-transcribe; otherwise existing transcriptions are reused.
# Writes EDITS/<MONTH>/words.json = {lang: [[start_s, end_s, "word"], ...]}  (seconds in the RAW file)
import json, os, time
FORCE = globals().get("FORCE", False)
proj = resolve.GetProjectManager().GetCurrentProject()
mp = proj.GetMediaPool(); root = mp.GetRootFolder()
sub = {f.GetName(): f for f in root.GetSubFolderList()}
raw_clip = [f for f in sub["RAW VIDEOS"].GetSubFolderList() if f.GetName() == MONTH][0].GetClipList()[0]
work = sub["_WORK"]


def tc_s(t, fps):
    h, m, s, f = map(int, t.split(":"))
    return (h % 1) * 3600 + m * 60 + s + f / fps


def transcribe(clip, lang):
    if clip.GetTranscription() and not FORCE: return
    proj.SetSetting("transcriptionLanguage", lang)
    clip.ClearTranscription(); clip.TranscribeAudio()
    for _ in range(600):                      # wait up to ~10 min
        st = proj.GetTranscribeAudioStatus() or {}
        if clip.GetTranscription() and not st.get("IsRunning", False): break
        time.sleep(1)


out = {}
for idx, (lang, start) in enumerate(PARTS):
    if idx == 0 and start == 0:
        clip, off = raw_clip, 0.0
    else:
        name = f"transcribe_{MONTH}_{lang}_from_{int(start)}s.wav"
        clip = next((c for c in work.GetClipList() if c.GetName() == name), None)
        if clip is None:
            mp.SetCurrentFolder(work)
            clip = mp.ImportMedia([os.path.join(ROOT, "_work", MONTH, name)])[0]
        off = float(start)
    transcribe(clip, lang)
    fps = float(clip.GetClipProperty("FPS") or 30)
    end = PARTS[idx + 1][1] if idx + 1 < len(PARTS) else 1e9
    ws = []
    for seg in clip.GetTranscription()["segments"]:
        for w in seg.get("words", []):
            s = round(off + tc_s(w["start"], fps), 3)
            if s < end + 30:   # keep a little overlap; the cut spec picks exact start/end words
                ws.append([s, round(off + tc_s(w["end"], fps), 3), w.get("text", w.get("word", ""))])
    out[lang] = ws
os.makedirs(os.path.join(ROOT, "EDITS", MONTH), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "EDITS", MONTH, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
result = {k: len(v) for k, v in out.items()}

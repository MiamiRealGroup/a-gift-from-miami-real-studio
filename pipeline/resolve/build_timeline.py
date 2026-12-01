# Run inside Resolve via run_script_unsafe. Needs ROOT, MONTH, LANG. Optional NAME (timeline name override).
# Builds "<MONTH> - <LANGUAGE>" from EDITS/<MONTH>/cuts.json:
#   V1  picture segments (video only), tight ones punched in (style.json "punch_in"), your look LUT on node 1
#       (style.json "look_lut", none if null), Auto Color OFF
#   A1  "DIALOGUE MASTER" = AUDIO MASTERS/<MONTH>/<MONTH> - <LANGUAGE> - DIALOGUE MASTER.wav (from audio_master.py)
# An existing timeline with the same name is renamed "... (old N)" first, never deleted.
import json, os, shutil
STYLE = json.load(open(os.path.join(ROOT, "style.json"), encoding="utf-8"))   # your house style
LANGS = STYLE.get("languages") or {"en": "ENGLISH"}
LUT_FILE = STYLE.get("look_lut")             # e.g. "my_look.cube" in luts/; None = no look
LUT_DEPS = (STYLE.get("look_lut_deps") or []) + ([LUT_FILE] if LUT_FILE else [])
TIGHT = STYLE.get("punch_in") or {"ZoomX": 1.12, "ZoomY": 1.12, "Tilt": 0.0}
NAME = globals().get("NAME") or f"{MONTH} - {LANGS[LANG]}"

# make sure your look LUT is installed where Resolve looks for it
lut_dst = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT\MCP"
os.makedirs(lut_dst, exist_ok=True)
for f in LUT_DEPS:  # the .dctl references the .cube by relative path, so both must sit in the MCP folder
    if not os.path.exists(os.path.join(lut_dst, f)):
        shutil.copy(os.path.join(ROOT, "luts", f), lut_dst)

proj = resolve.GetProjectManager().GetCurrentProject()
mp = proj.GetMediaPool(); root = mp.GetRootFolder()
sub = {f.GetName(): f for f in root.GetSubFolderList()}
raw_clip = [f for f in sub["RAW VIDEOS"].GetSubFolderList() if f.GetName() == MONTH][0].GetClipList()[0]
segs = json.load(open(os.path.join(ROOT, "EDITS", MONTH, "cuts.json")))[LANG]

# dialogue master into AUDIO MASTERS bin
wav = os.path.join(ROOT, "AUDIO MASTERS", MONTH, f"{MONTH} - {LANGS[LANG]} - DIALOGUE MASTER.wav")
am = sub["AUDIO MASTERS"]
master = next((c for c in am.GetClipList() if c.GetClipProperty("File Path") == wav), None)
if master is None and os.path.exists(wav):
    mp.SetCurrentFolder(am); master = mp.ImportMedia([wav])[0]

# rename an existing timeline with this name
for i in range(1, proj.GetTimelineCount() + 1):
    t = proj.GetTimelineByIndex(i)
    if t.GetName() == NAME:
        n = 1
        while not t.SetName(f"{NAME} (old {n})"): n += 1
mp.SetCurrentFolder(sub["TIMELINES"])
tl = mp.CreateEmptyTimeline(NAME)
proj.SetCurrentTimeline(tl)
tl.SetTrackName("video", 1, "A-ROLL")

infos = [{"mediaPoolItem": raw_clip, "startFrame": s["src_in"], "endFrame": s["src_out"], "trackIndex": 1, "mediaType": 1,
          "recordFrame": 0} for s in segs]
rec = tl.GetStartFrame()
for inf, s in zip(infos, segs):
    inf["recordFrame"] = rec; rec += s["src_out"] - s["src_in"]
items = mp.AppendToTimeline(infos)
ok_lut = 0
for it, s in zip(tl.GetItemListInTrack("video", 1), segs):
    if s["tight"]:
        for k, v in TIGHT.items(): it.SetProperty(k, v)
    it.SetAutoColorEnabled(False)
    if LUT_FILE: ok_lut += bool(it.GetNodeGraph().SetLUT(1, "MCP/" + LUT_FILE))

audio = None
if master is not None:
    tl.SetTrackName("audio", 1, "DIALOGUE MASTER")
    audio = mp.AppendToTimeline([{"mediaPoolItem": master, "startFrame": 0, "endFrame": rec - tl.GetStartFrame(),
                                  "trackIndex": 1, "mediaType": 2, "recordFrame": tl.GetStartFrame()}])
expected = sum(s["src_out"] - s["src_in"] for s in segs)
result = {"timeline": NAME, "segments": len(items or []), "expected_segments": len(segs),
          "frames": tl.GetEndFrame() - tl.GetStartFrame(), "expected_frames": expected,
          "lut_applied": ok_lut, "dialogue_master": bool(audio), "master_file_found": os.path.exists(wav)}

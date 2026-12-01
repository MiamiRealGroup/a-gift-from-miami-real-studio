# Run inside Resolve via run_script_unsafe. Needs ROOT, MONTH, LANG. Optional NAME (timeline name).
# Places the B-roll from EDITS/<MONTH>/broll_plan.json on V2 "B-ROLL" (video only; dialogue keeps playing).
# Clears V2 first. Clips with non-16:9 frames (e.g. 2048x1122) get a 3% zoom to fill the frame.
import json, os
STYLE = json.load(open(os.path.join(ROOT, "style.json"), encoding="utf-8"))   # your house style
LANGS = STYLE.get("languages") or {"en": "ENGLISH"}
NAME = globals().get("NAME") or f"{MONTH} - {LANGS[LANG]}"
plan = json.load(open(os.path.join(ROOT, "EDITS", MONTH, "broll_plan.json"), encoding="utf-8"))
proj = resolve.GetProjectManager().GetCurrentProject(); mp = proj.GetMediaPool()
tl = next(proj.GetTimelineByIndex(i) for i in range(1, proj.GetTimelineCount() + 1) if proj.GetTimelineByIndex(i).GetName() == NAME)
proj.SetCurrentTimeline(tl)
rb = next(f for f in mp.GetRootFolder().GetSubFolderList() if f.GetName() == "ROLL B")
clips = {c.GetName(): c for c in rb.GetClipList()}
if tl.GetTrackCount("video") < 2: tl.AddTrack("video")
tl.SetTrackName("video", 2, "B-ROLL"); tl.SetTrackEnable("video", 2, True)
old = tl.GetItemListInTrack("video", 2) or []
if old: tl.DeleteClips(old)
start, infos, missing = tl.GetStartFrame(), [], []
for t, k in plan["plan"][LANG]:
    f, a, d = plan["shots"][k]
    c = clips.get(f)
    if c is None: missing.append(f); continue
    fps = float(c.GetClipProperty("FPS"))
    infos.append({"mediaPoolItem": c, "startFrame": round(a * fps), "endFrame": round((a + d) * fps),
                  "trackIndex": 2, "mediaType": 1, "recordFrame": start + round(t * 30)})
mp.AppendToTimeline(infos)
for it in tl.GetItemListInTrack("video", 2):
    w, h = map(int, it.GetMediaPoolItem().GetClipProperty("Resolution").split("x"))
    if abs(w / h - 16 / 9) > 0.01:
        z = max(w / h / (16 / 9), (16 / 9) / (w / h)) * 1.005
        it.SetProperty("ZoomX", z); it.SetProperty("ZoomY", z)
result = {"timeline": NAME, "placed": len(tl.GetItemListInTrack("video", 2) or []), "planned": len(plan["plan"][LANG]), "missing": missing}

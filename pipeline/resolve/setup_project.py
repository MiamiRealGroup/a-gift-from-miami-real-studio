# Run inside Resolve via run_script_unsafe. Needs ROOT, MONTH (see README.md).
import os, glob, json
PROJECT = json.load(open(os.path.join(ROOT, "style.json"), encoding="utf-8")).get("project_name") or "AI EDITOR"
pm = resolve.GetProjectManager()
proj = pm.GetCurrentProject()
if not proj or proj.GetName() != PROJECT:
    proj = pm.LoadProject(PROJECT) or pm.CreateProject(PROJECT)
proj.SetSetting("timelineFrameRate", "30")
proj.SetSetting("timelineResolutionWidth", "1920")
proj.SetSetting("timelineResolutionHeight", "1080")
mp = proj.GetMediaPool(); root = mp.GetRootFolder()


def bin_(parent, name):
    for f in parent.GetSubFolderList():
        if f.GetName() == name: return f
    return mp.AddSubFolder(parent, name)


for b in ("RAW VIDEOS", "ROLL B", "_WORK", "TIMELINES", "AUDIO MASTERS"): bin_(root, b)
raw_bin = bin_(bin_(root, "RAW VIDEOS"), MONTH)
have = {c.GetName() for c in raw_bin.GetClipList()}
vids = [f for f in glob.glob(os.path.join(ROOT, "RAW VIDEOS", MONTH, "*")) if f.lower().endswith((".mp4", ".mov"))]
mp.SetCurrentFolder(raw_bin)
new = mp.ImportMedia([f for f in vids if os.path.basename(f) not in have]) or []
rb = bin_(root, "ROLL B"); mp.SetCurrentFolder(rb)
have_rb = {c.GetName() for c in rb.GetClipList()}
rb_new = mp.ImportMedia([f for f in glob.glob(os.path.join(ROOT, "ROLL B", "*.mp4")) if os.path.basename(f) not in have_rb]) or []
result = {"project": proj.GetName(), "raw_imported": len(new), "raw_in_bin": [c.GetName() for c in raw_bin.GetClipList()],
          "rollb_imported": len(rb_new)}

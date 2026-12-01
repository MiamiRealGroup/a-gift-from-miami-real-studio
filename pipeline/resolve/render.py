# Run inside Resolve via run_script_unsafe. Needs ROOT, MONTH, LANG, VERSION (e.g. "v5"). Optional NAME.
# Queues and starts a render of the timeline to EXPORTS/<MONTH>/_resolve_<MONTH> - <LANGUAGE> - <VERSION>.mp4
# Rendering continues after this returns: poll project.IsRenderingInProgress(), then run
#   python pipeline/finalize_export.py "<MONTH>" <lang> <VERSION>
import json, os
STYLE = json.load(open(os.path.join(ROOT, "style.json"), encoding="utf-8"))   # your house style
LANGS = STYLE.get("languages") or {"en": "ENGLISH"}
NAME = globals().get("NAME") or f"{MONTH} - {LANGS[LANG]}"
proj = resolve.GetProjectManager().GetCurrentProject()
tl = next(proj.GetTimelineByIndex(i) for i in range(1, proj.GetTimelineCount() + 1) if proj.GetTimelineByIndex(i).GetName() == NAME)
proj.SetCurrentTimeline(tl)
out_dir = os.path.join(ROOT, "EXPORTS", MONTH); os.makedirs(out_dir, exist_ok=True)
proj.SetCurrentRenderFormatAndCodec("mp4", "H264")
proj.SetRenderSettings({"SelectAllFrames": True, "TargetDir": out_dir,
                        "CustomName": f"_resolve_{MONTH} - {LANGS[LANG]} - {VERSION}",
                        "FormatWidth": 1920, "FormatHeight": 1080, "FrameRate": "30",
                        "ExportVideo": True, "ExportAudio": True, "AudioCodec": "aac", "AudioSampleRate": 48000,
                        "VideoQuality": "Best", "ExportSubtitle": False, "DataBurnIn": "None"})   # best-quality intermediate; finalize_export makes the delivery file
job = proj.AddRenderJob()
started = proj.StartRendering([job]) if job else False
result = {"timeline": NAME, "job": job, "started": started, "target": out_dir}

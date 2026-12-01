# First-time setup (Claude: walk the user through this, one question at a time)

## 1. Install
- **DaVinci Resolve Studio** 21 or newer (the free version has no scripting/AI tools the system uses).
- **Python 3.11+** and **ffmpeg 8+** on PATH. (ffmpeg's `drawtext` filter crashes on some builds: the tools avoid it.)
- **Git** and **Claude Code**, with the **DaVinci Resolve MCP** connection enabled.
- Windows paths are assumed in a few places (fonts, Resolve's LUT folder); adjust `style.json` / `build_timeline.py` on macOS.

## 2. Make it yours (ask the host)
1. **Project name** for Resolve → `style.json` `project_name`.
2. **Languages** of the videos → `style.json` `languages` (e.g. `{"en": "ENGLISH"}`).
3. **Reference videos** they like → `REFERENCE VIDEOS/`; draft `STYLE GUIDE.md` from them and get it approved.
4. **Color look:** none yet is fine. Later: build one with them on a single frame, save it in `luts/`, set `look_lut`.
5. **Skin target:** after they approve a frame as "natural", measure it with `pipeline/skin.py` and set `skin_target` (a range of about ±1.5° hue and ±0.03 saturation around it).
6. **Punch-in:** zoom and tilt for the tight framing → `punch_in`.
7. **Text behind the host:** brand color, font, and an empty spot of wall beside their head → `text_behind`.
8. **Retake marker:** the word they say after a mistake → `PREFERENCES.md` (Content / script).
9. **Versions:** do they want FULL, CLEAN or both by default? → `PREFERENCES.md`.

## 3. Folders (created by you, kept out of git)
`RAW VIDEOS/<VIDEO>/`, `ROLL B/`, `REFERENCE VIDEOS/`, `AUDIO MASTERS/`, `EXPORTS/`, `_work/`.

## 4. Edit
Put the raw file and scripts in place and run `/edit-video <VIDEO>`.

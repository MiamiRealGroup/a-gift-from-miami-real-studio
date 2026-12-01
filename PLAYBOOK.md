# Editing Playbook: how a video gets made

Read with: `STYLE GUIDE.md` (the target look), `PREFERENCES.md` (what the host likes), `LESSONS.md` (technical lessons), `style.json` (house settings) and `QC CHECKLIST.md` (the gates).
Each video has a folder name, called `<MONTH>` below (e.g. `DECEMBER 2026` for a monthly show; any name works).
Scripts are in `pipeline/`. Run them from the project root, e.g. `python pipeline/silences.py "DECEMBER 2026"`.
Resolve scripts are in `pipeline/resolve/` (how to run them: see the README there).

**⏸ = checkpoint: stop and get the host's answer before going on.**

---

## 0. Inputs
- **Which version?** The host says it when they share the video:
  - **FULL** ("add the text and roll B"): every step below.
  - **CLEAN** ("make it clean"): same cuts, audio and color, but **no B-roll and no text**. Skip steps 8 and 9. Timeline name `<MONTH> - <LANGUAGE> - CLEAN`, render VERSION like `v1-clean`, final file `<title> - CLEAN.mp4`.
  - **Both**: build the CLEAN timeline first (steps 1–7, `build_timeline.py` with `NAME = "<MONTH> - <LANGUAGE> - CLEAN"`), then build the FULL one from the same cut list and add B-roll and text only to that one. Never strip B-roll/text out of a finished timeline.
  - If they don't say, ask this one question before starting.
- `RAW VIDEOS/<MONTH>/`: the raw recording. It can hold **one file with two videos** (e.g. English first, then Spanish); languages are set in `style.json`.
- `EDITS/<MONTH>/SCRIPT - <LANGUAGE>.md`: paste each script here (any format; text after a line `END` is ignored).
- `EDITS/<MONTH>/titles.json`: `{"en": "<title>"}`; the final file is named after it.
- New B-roll clips go in `ROLL B/`.

## 1. Set up Resolve
1. Make sure Resolve is running (MCP `get_resolve_status`, else `launch_resolve`).
2. Run `resolve/setup_project.py`. It opens or creates the Resolve project (`project_name` in style.json), the bins, and imports the raw file and ROLL B.

## 2. Find the pauses
`python pipeline/silences.py "<MONTH>"` writes `silences.txt` (-45 dB, ≥ 0.25 s).

## 3. Transcribe (word timings)
1. If the file holds more than one language, find where each starts (look at the raw transcript or listen).
2. For every part after the first: `python pipeline/prep_transcribe.py "<MONTH>" es <start_s>`.
3. Run `resolve/transcribe.py` with `PARTS = [("en", 0), ("es", <start_s>)]`. It writes `words.json`.
   Resolve locks onto one language per clip, which is why each later part gets its own WAV.

## 4. Cut list
1. Read the transcript and fill in `EDITS/<MONTH>/cuts_spec.json` (format: `examples/cuts_spec.json`):
   - `start` / `end`: first word of the hook, last word the crew asked to end on (listen to the end of each take for direction).
   - `cuts`: one entry per retake: `[[first_word_to_remove, ~sec], [first_word_to_keep, ~sec], "why"]`.
     Learn the host's **retake marker** (a word they say after a flub; record it in PREFERENCES.md). The transcriber may mishear it, so look for look-alike words too. Keep the **last** clean take.
     Also catch unmarked flubs: the same sentence started twice, asides to the crew, filler exclamations.
2. `python pipeline/build_cuts.py "<MONTH>"` writes `cuts.json`. It tightens pauses to about 0.2 s, never clips a word, never cuts through sound, and plans the punch-ins.
3. Re-measure: `python pipeline/cut_edges.py "<MONTH>"` must print PASS for every language (0 cut edges through sound). Run it again after ANY cut change.

## 5. Script check ⏸
`python pipeline/script_check.py "<MONTH>" en` (and `es`).
- **"SAID BUT CUT"** = my mistake → fix `cuts_spec.json` and rebuild.
- Lines never said, changed numbers, wrong terms → **show the host the table with timecodes and ask**. Hosts often skip lines on purpose.

## 6. Dialogue audio
`python pipeline/audio_master.py "<MONTH>" en` (and `es`), then `python pipeline/qc.py "AUDIO MASTERS/<MONTH>/<MONTH> - ENGLISH - DIALOGUE MASTER.wav"`. It must print **ALL PASS**.
Never use Resolve's Dialogue Leveler or Voice Isolation on jump cuts (see LESSONS.md).

## 7. Build the timelines
Run `resolve/build_timeline.py` per language. This gives V1 = picture (punch-ins from `style.json`, your look LUT if `look_lut` is set, Auto Color off) and A1 = dialogue master.
Check the color on 1 wide + 1 tight frame: `get_image`, then `python pipeline/skin.py <jpg> x,y,w,h`. Target: `skin_target` in style.json (set it once the host approves a frame as natural; until then skin is NOT VERIFIED).
Then scan the whole timeline: 3 staggered `get_thumbnails` passes (48 frames each, starting at frame 0, +90, +180) and `python pipeline/frame_scan.py "<MONTH>" en --grid <jpg> FIRST LAST 48 --grid ...`. It must show 0 black frames and skin in range. Repeat after ANY clip or Fusion rebuild.

## 8. B-roll (FULL only)
1. New clips? `python pipeline/broll_scan.py overview`, then `scan` to find clean 2.5–4 s windows. Format: `examples/broll_plan.json`.
2. Use `EDITS/<MONTH>/script_check_<lang>.json` (sentence → timeline seconds) to put shots on lines they illustrate, about every 20–25 s. Never cover a key number.
3. Write `EDITS/<MONTH>/broll_plan.json` and run `python pipeline/broll_check.py "<MONTH>"`. It measures every frame of every shot (length, hard cuts, dissolves/wipes, flashes, overlaps, key numbers) and writes strips to `_work/<MONTH>/broll_check/`. It must print ALL PASS, and you still look at every strip for burned-in text and other brands' logos. To test candidates before they go in the plan: add them to `shots` and run `broll_check.py "<MONTH>" NAME1 NAME2`.
4. Run `resolve/place_broll.py` per language.

## 9. Graphics (FULL only)
Key numbers as text on the wall behind the host (colors, font, position in style.json): list them in `EDITS/<MONTH>/key_numbers.json` (format: `examples/key_numbers.json`), show the host the list with timecodes ⏸, then run `resolve/text_behind.py` per language and verify with QC G1 (`pipeline/text_check.py`).
Not automated yet: logo bug, name tag, lower thirds, CTA, intro/outro sting.

## 10. Review in Resolve ⏸
Tell the host the timelines are ready, with good spots to check (timecodes). **Every piece of feedback goes into PREFERENCES.md immediately**, then fix it.

## 11. Export
1. Run `resolve/render.py` (VERSION = "vN"; CLEAN: VERSION = "vN-clean" and NAME = the CLEAN timeline), wait until rendering is done.
2. `python pipeline/finalize_export.py "<MONTH>" en vN`: re-encodes at about 20 Mbps, puts the master audio on it, checks sync and QC.
3. `python pipeline/frame_scan.py "<MONTH>" en "EXPORTS/<MONTH>/<file>.mp4"` on each final file: 0 black, 0 frozen, skin in range (if a target is set).
4. Move older versions out of `EXPORTS/<MONTH>/`.

## 12. Close out
- Fill in `QC CHECKLIST.md` → `EDITS/<MONTH>/QC - <LANG>.md`.
- Update `EDITS/<MONTH>/EDIT NOTES.md` with what was done and the decisions made.
- `git add -A && git commit -m "<MONTH>: ..." && git push`, so everyone using the repository gets the new lessons.

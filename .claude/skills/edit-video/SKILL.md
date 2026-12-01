---
name: edit-video
description: Edit a talking-head raw recording end to end in DaVinci Resolve (cut retakes and pauses, script check, dialogue master, timelines, color, B-roll, text behind the host, QC, export), stopping at the checkpoints for the host's approval. Use when the user says "edit <VIDEO>", drops a new raw video or script, or asks to run the editing system.
---

# /edit-video <VIDEO FOLDER NAME>

Example: `/edit-video DECEMBER 2026`. If no name is given, use the newest folder in `RAW VIDEOS/`.

0. **First run in this repository?** If `PREFERENCES.md` has no entries yet and `style.json` is unset, read `SETUP.md` and walk the user through it first (one question at a time).
1. **Read first:** `CLAUDE.md`, `PREFERENCES.md`, `LESSONS.md`, `PLAYBOOK.md`, `QC CHECKLIST.md`, `STYLE GUIDE.md`, `style.json`, and the previous video's `EDITS/<NAME>/EDIT NOTES.md` if there is one.
2. **Check inputs.**
   - Which version: **FULL** (text + B-roll), **CLEAN** (no B-roll, no text) or both. Use what the host said; if they didn't say, ask this first. See PLAYBOOK step 0.
   - Raw file in `RAW VIDEOS/<NAME>/`.
   - Scripts in `EDITS/<NAME>/SCRIPT - <LANGUAGE>.md`. If the user pasted them in chat, save them there.
   - New clips in `ROLL B/`.
   - If something is missing, say what and continue with what you can.
3. **Follow PLAYBOOK.md steps 1–12 in order.** Keep the task list updated with one item per playbook step.
   - Create `EDITS/<NAME>/EDIT NOTES.md` and fill it in as you go.
   - Use `examples/` (or the previous video's files) only as format templates; the contents are always new.
4. **Checkpoints. Stop and ask the host:**
   - Step 5: the script table (skipped or changed lines, numbers).
   - Step 9: the list of key numbers, before placing them.
   - Step 10: review in Resolve, with 3–5 timecodes worth checking.
   - Before any change to the color look or the audio chain.
5. **QC gate.** Run every item in `QC CHECKLIST.md` with the tools. Report it as a short PASS/FAIL table in plain language. Fix FAILs before asking for review.
6. **Learning.** Every piece of feedback goes into `PREFERENCES.md` immediately (dated: their words → cause → rule). Update `style.json`, the playbook, checklist or code if the process changes.
7. **Close.** Update the EDIT NOTES, then `git add -A`, `git commit -m "<NAME>: <what>"` and `git push`.

Plain language with the user: what changed, where to look (Resolve timecode), what is still pending.

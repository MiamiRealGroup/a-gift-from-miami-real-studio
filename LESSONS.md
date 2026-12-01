# Lessons: technical rules learned the hard way

These came from real edits. They are about the tools and the footage, not about one person's taste (that goes in `PREFERENCES.md`). Follow them unless your own measurements prove otherwise, and add new ones here.

## Rule zero: measure, never eyeball
- Never say "it's right / fixed / aligned" without a number from a tool, checked on **every** instance (every cut, number and shot) in **every** language.
- Use a method that can't be fooled. Example: text alignment is measured on a grab of the text on black, not on a frame where hair and clothes get counted as text.
- After any fix, re-measure everything the fix could affect, not just the item that was pointed at.
- If something isn't measured yet, say "not verified".
- The first full measured check on a "finished" video found 28 s of black picture, a clipped word, an ending that leaked into the next word, and B-roll with hidden cuts. All had passed a by-eye check.

## Audio
- **Never use Resolve's per-clip Dialogue Leveler or Voice Isolation on a jump-cut timeline.** They reset at every cut and blast the first syllable (+8 to +10 LU spikes, dozens per video). Build the dialogue as one master with `pipeline/audio_master.py` and put it on the timeline instead.
- Integrated loudness alone proves nothing. Accept only: phrase spread ≤ 2 dB, 0 phrase-to-phrase jumps > 3 dB, 0 moments > +4 LU over the speech median, 0 bursts > +9 dB (`pipeline/qc.py`).
- The timeline audio must BE the final audio, because hosts review inside Resolve.
- Word timings from transcription can be ~0.1 s off. The audio level is the truth for cut edges (`build_cuts.py` snaps edges off sound; `cut_edges.py` re-measures).
- The last cut of a video: pull it back to the quietest point, or the next word leaks in.

## Color
- Auto Color can push skin far too saturated. Keep it off and use one approved look.
- Skin: measure hue and saturation (`pipeline/skin.py`). Too low a hue / too high a saturation reads orange; overcorrecting reads green. Get the host's OK on one frame, then store the target in `style.json`.
- **Never key or select on low saturation (< 0.2) or narrow hue bands over flat walls.** 8-bit H.264 compression noise flips neighbouring pixels in and out of the selection and turns the wall into a visible mosaic. Background moves must be smooth: luminance curves, soft vignettes, saturation boosts only where color is clearly saturated.
- Before showing a look, zoom into a flat wall area and compare with the original for blockiness.
- A `.dctl` can embed a LUT (`DEFINE_LUT` / `APPLY_LUT`) and add smooth moves on top; apply it as node 1's LUT.

## Text behind the host (Fusion)
- One comp per clip with all its numbers; Resolve won't delete a clip's last comp, so rebuild it in place.
- AI Depth Map matte: after `Unlock()`, toggle its preview (1 → 0) or the matte covers the whole frame. Put AlphaMultiply before the Merge.
- `AddModifier` drops a stray keyframe at the comp's current time; overwrite it or the text fades in from the clip start.
- A clip's MediaIn can "come loose" after repeated rebuilds and render black. Re-scan the whole timeline for black frames after any rebuild; fix by replacing the clip.
- Lay text out from the font's real glyph shapes (`text_behind.py` reads the font file), not from estimates. Long numbers must auto-shrink so they never run behind the host's head.

## B-roll
- A 1 frame/second check misses cuts. Check every frame: `scdet` for hard cuts, plus a histogram test for dissolves and wipes (scdet doesn't see them), plus strips you actually look at for burned-in text and logos (`pipeline/broll_check.py`).
- Fast drone moves and pans that reveal the sky change a lot frame to frame but are not cuts; the histogram test tells them apart.
- Resolve reports offsets in timeline frames; 25 fps sources on a 30 fps timeline round by 1–2 frames.

## Resolve scripting
- Scripting refuses edits while Resolve is on the Project Manager screen: load a project first.
- `AppendToTimeline` treats `endFrame` as exclusive.
- Long MCP calls can time out but still finish: re-check the state afterwards.
- The render `VideoQuality` setting may be ignored; `finalize_export.py` re-encodes with ffmpeg and puts the master audio on bit-exact.
- Windows file names can't contain `? : * " < > |`; `finalize_export.py` cleans titles.

## Working with the host
- Go one step at a time. Show what changed and where to look (Resolve timecode), then wait.
- Keep messages short and plain; no file names or code talk unless asked.
- Skipped script lines may be on purpose: show a table and ask, never fill them in.

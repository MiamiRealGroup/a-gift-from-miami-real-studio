# A Gift from Miami Real Studio

**An AI video editor for DaVinci Resolve, run by Claude Code.** Free to use, change and share.

A complete editing system for talking-head YouTube videos that **Claude Code** runs inside **DaVinci Resolve Studio**. Give it a raw recording and the script; it:

- finds retakes and removes them, keeping the last clean take, and tightens pauses without clipping words;
- checks the edit against the script and **asks** about lines that were skipped;
- builds one stable dialogue master (no pumping, no spikes at jump cuts);
- builds the timeline with alternating wide/tight framing and your color look;
- adds B-roll and key numbers as text on the wall **behind** the host (AI depth matte);
- measures everything before you see it: audio, every cut edge, every B-roll frame, black frames, skin tone, text alignment;
- exports, named after your video title.

You can ask for a **FULL** version (B-roll + text) or a **CLEAN** one (no B-roll, no text), or both.

**It learns.** Every correction you give becomes a dated rule in `PREFERENCES.md`, so it never happens again. Technical lessons are in `LESSONS.md`.

## Quick start
1. Install DaVinci Resolve Studio 21+, Python 3.11+, ffmpeg 8+ (on PATH), Git and Claude Code, and enable the DaVinci Resolve MCP connection in Claude Code.
2. Clone this repository and open Claude Code in it.
3. Say "set this up for me". Claude walks you through `SETUP.md`: project name, languages, your style, your color look.
4. Put the raw recording in `RAW VIDEOS/<VIDEO>/` and the script in `EDITS/<VIDEO>/SCRIPT - ENGLISH.md`, B-roll clips in `ROLL B/`.
5. Type **`/edit-video <VIDEO>`**, answer the checkpoints, review in Resolve, give feedback in plain words.

## What's in here
| File / folder | What it is |
|---|---|
| `CLAUDE.md` | Instructions Claude reads automatically |
| `SETUP.md` | First-time setup, done with Claude |
| `PLAYBOOK.md` | The step-by-step editing process |
| `QC CHECKLIST.md` | What must pass (measured) before the host sees the video |
| `PREFERENCES.md` | The learning log: your feedback as rules (starts empty) |
| `LESSONS.md` | Technical lessons learned the hard way |
| `STYLE GUIDE.md` | Your target look (template) |
| `style.json` | Your house settings: look LUT, skin target, text style, languages |
| `pipeline/` | The tools: cutting, audio master, script check, QC (audio, cut edges, B-roll, black frames and skin, text alignment), export |
| `pipeline/resolve/` | Scripts that drive Resolve |
| `luts/` | Your color look goes here |
| `examples/` | Made-up data files showing each format |
| `.claude/skills/edit-video/` | The `/edit-video` command |

Video files never go in git (see `.gitignore`).

## License
MIT: free to use, change and share. See `LICENSE`.

## Notes
- Built and tested on Windows 11 with Resolve Studio 21.2. macOS should work with path changes (fonts, LUT folder).
- Written for one host on a fixed set; the text-behind-the-host depth matte assumes a wall behind them.

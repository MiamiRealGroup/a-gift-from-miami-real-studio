# Resolve scripts

These run **inside DaVinci Resolve** through the Resolve MCP tool `run_script_unsafe`. That tool injects `resolve` and `project` and needs file access. Run them with a two-line loader so the parameters stay visible:

```python
ROOT = r"C:\path\to\this\repository"; MONTH = "DECEMBER 2026"; LANG = "en"
exec(open(ROOT + r"\pipeline\resolve\build_timeline.py", encoding="utf-8").read())
```

| Script | Needs | Does |
|---|---|---|
| `setup_project.py` | ROOT, MONTH | Opens or creates the project (`project_name` in style.json), creates the bins, imports the raw file and ROLL B |
| `transcribe.py` | ROOT, MONTH, PARTS | Transcribes each language part and writes `EDITS/<MONTH>/words.json` |
| `build_timeline.py` | ROOT, MONTH, LANG | Builds the timeline `<MONTH> - <LANGUAGE>` from cuts.json: V1 picture with punch-ins and your look LUT (style.json), A1 = dialogue master |
| `place_broll.py` | ROOT, MONTH, LANG | Puts the B-roll from broll_plan.json on V2 (video only) |
| `text_behind.py` | ROOT, NAME, MONTH, LANG | Key numbers on the wall behind the host (Fusion + AI depth matte), from key_numbers.json |
| `render.py` | ROOT, MONTH, LANG, VERSION | Renders to `EXPORTS/<MONTH>/` (then run `pipeline/finalize_export.py`) |

Resolve gotchas that were learned the hard way:
- The scripting refuses edits while Resolve sits on the Project Manager screen, so load or create a project first.
- `AppendToTimeline` treats `endFrame` as **exclusive**.
- Long calls can time out in the MCP but still finish, so re-check the state afterwards.
- Never use Dialogue Leveler or Voice Isolation per clip on a jump-cut timeline (spikes at every cut).
- The render `VideoQuality` setting is ignored (renders come out at about 50 Mbps), so the export is re-encoded with ffmpeg.

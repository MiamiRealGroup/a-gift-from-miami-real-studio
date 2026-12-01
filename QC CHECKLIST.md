# QC Checklist: every video, before the host sees it

Fill this in as `EDITS/<MONTH>/QC - <LANG>.md` (copy the table) and give the host the summary. Anything marked FAIL gets fixed first.

**Rule zero: measure, never eyeball.** Every row needs a measured value written next to it, checked on every instance (every cut, every number, every B-roll shot) in every language. A row with no number is NOT a pass. After a fix, re-measure everything that fix could have touched, not just the item he pointed at.

## Edit
| # | Check | How | Pass when |
|---|---|---|---|
| E1 | Start and end points follow the on-set direction | EDIT NOTES + listen to the end of each take | Starts on the first word of the hook, ends where the crew said |
| E2 | All retakes removed, last clean take kept | `cuts_spec.json` vs transcript (the host's retake marker, PREFERENCES.md) | No flub or retake marker left |
| E3 | No scripted line that was **said** got cut | `script_check.py` → "SAID BUT CUT" | 0 |
| E4 | No doubled take | `script_check.py` repeated runs | 0 (or intentional) |
| E5 | Numbers match the script | `script_check.py` numbers table | Every number spoken correctly, or flagged to the host |
| E6 | Skipped or changed lines shown to the host | table with timecodes | They answered |
| E7 | Pauses tight, no clipped words | listen to 5 random joins | About 0.2 s gaps, no chopped syllables |
| E7b | No cut edge goes through sound | `python pipeline/cut_edges.py "<MONTH>"` (every edge, every language; re-run after any cut change) | PASS: 0 edges with > −35 dB on both sides |
| E8 | Punch-ins alternate | look at the timeline | wide/tight changes at least every 2.2 s and on retake joins |

## Audio (`python pipeline/qc.py <file>`)
| # | Check | Pass when |
|---|---|---|
| A1 | Integrated loudness | -14.0 ± 0.5 LUFS |
| A2 | Peak | ≤ -1.0 dBFS |
| A3 | Loud moments > +4 LU above median | 0 |
| A4 | Short bursts > +9 dB | 0 |
| A5 | Phrase spread p10–p90 | ≤ 2.0 dB |
| A6 | Phrase-to-phrase jumps > 3 dB | 0 |
| A7 | Timeline plays the dialogue master (no Resolve leveler or VI) | yes |
| A8 | Sync | video and audio length within 40 ms; lips match at start, middle and end |

## Color
| # | Check | Pass when |
|---|---|---|
| C1 | Look = `look_lut` from style.json on node 1 (if set), Auto Color OFF, on every A-roll clip | yes |
| C4 | Zoom into a flat wall area (`get_image` with an roi) vs the original | no blockiness or mosaic |
| C2 | Skin on every sampled frame of the host: `frame_scan.py` (below); `skin.py` for a single frame | median inside `skin_target` (style.json); no target = NOT VERIFIED |
| C2b | No black, missing or frozen picture. Timeline: 3 staggered `get_thumbnails` passes → `python pipeline/frame_scan.py "<MONTH>" <lang> --grid ...`; re-check after ANY Fusion/clip rebuild. Final file: `frame_scan.py "<MONTH>" <lang> <file.mp4>` (adds blackdetect + freezedetect on every frame) | 0 black frames, 0 black segments, 0 frozen ≥ 2 s |
| C3 | The look matches the style guide, whites neutral | visual check |

## B-roll (FULL version; CLEAN: V2 is empty and there are no Fusion text comps, checked on every clip)
| # | Check | Pass when |
|---|---|---|
| B1, B2, B4 | `python pipeline/broll_check.py "<MONTH>"`: length, hard cuts (scdet on every frame), dissolves/wipes (brightness histogram 0.3 s apart), 1–2 frame flashes, overlaps, shots over key numbers. Then LOOK at every strip it writes (12 frames + both ends), including any marked "look" | ALL PASS (2.5–4 s, no overlaps, nothing over a key number) and no burned-in text, prices, addresses, other brands' logos, dissolves, wipes or jump cuts (your own channel logo can be allowed: record it in PREFERENCES.md) |
| B3 | Matches what's being said | yes |
| B5 | Video only on V2, frame filled | no black bars |

## Graphics (text behind the host; FULL version only)
| # | Check | Pass when |
|---|---|---|
| G1 | Number and caption alignment, measured on a **clean grab**: temporarily put the text on black (a Background tool into `TextOverWall1`, `HostInFront` blend 0), grab every number with `get_image` at 1920 wide, run `python pipeline/text_check.py`, then re-run `text_behind.py` to restore | centre diff ≤ 2 px, width diff ≤ 6 px, a visible gap that's the same on every number |
| G2 | Every number on the wall, with the host in front (hands and head cover it) | yes, on every number |
| G3 | No number under B-roll; first mention only | yes |

## Export
| # | Check | Pass when |
|---|---|---|
| X1 | 1920x1080, 30 fps, H.264, ~20 Mbps | `finalize_export.py` output |
| X2 | File name | the title from `EDITS/<MONTH>/titles.json` (minus `?`, `:` → ` -`), in `EXPORTS/<MONTH>/` |
| X3 | Old versions moved out of EXPORTS | only the latest version there |
| X4 | EDIT NOTES updated, lessons added to PREFERENCES.md, committed and pushed | yes |

# Examples (format only)
Made-up data that shows the shape of each per-video file. Copy them into `EDITS/<VIDEO>/` and replace every value.
- `cuts_spec.json`: where the video starts and ends, and which retakes to remove (anchors are `[word, approx seconds in the raw file]`; each cut removes from the first word up to, not including, the second).
- `broll_plan.json`: `shots` = name → `[file in ROLL B, source in (s), duration (s)]`; `plan` = per language, `[timeline seconds, shot name]`.
- `key_numbers.json`: per language, `[start timeline seconds, "NUMBER", "CAPTION", optional end seconds]`.
- `titles.json`: per language, the video title; the final file is named after it.

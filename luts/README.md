# Your color look
Put your look here (a `.cube` LUT, or a `.dctl`) and set `look_lut` in `style.json` to its file name. If your `.dctl` loads a `.cube`, list the `.cube` in `look_lut_deps`.
`build_timeline.py` copies them into Resolve's LUT folder and applies the look to color node 1 of every A-roll clip.
Make it with the host: show one frame, measure skin with `pipeline/skin.py`, and get an OK before applying it to a whole video (see LESSONS.md, Color).

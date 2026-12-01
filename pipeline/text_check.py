"""QC for text-behind graphics: measures number vs caption on a clean frame grab (text on black, 1920 wide).
usage: python pipeline/text_check.py "<label>=<jpg path>" ...
Number and caption pixels are found by their colors in style.json "text_behind" (number_rgb, caption_rgb).
Pass: centre diff <= 2 px, width diff <= 6 px (letter edges), gap > 0 and similar on every number.
How to get the clean grab: see QC CHECKLIST G1."""
import os, subprocess, sys
import config as C

T = C.STYLE["text_behind"]
NUM = [v * 255 for v in T["number_rgb"]]
CAP = [v * 255 for v in T["caption_rgb"]]


def near(p, c, tol): return sum((a - b) ** 2 for a, b in zip(p, c)) <= tol * tol


def measure(f):
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", f],
                        capture_output=True, text=True).stdout.split()[0].split(",")
    W, H = int(pr[0]), int(pr[1])
    d = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    px = lambda x, y: (d[(y * W + x) * 3], d[(y * W + x) * 3 + 1], d[(y * W + x) * 3 + 2])
    num = [(x, y) for y in range(H) for x in range(0, W) if near(px(x, y), NUM, 90)]
    if not num: raise SystemExit(f"{f}: no pixels in the number color {T['number_rgb']}")
    cx = [p[0] for p in num]; cyy = [p[1] for p in num]
    n0, n1, ny0, ny1 = min(cx), max(cx), min(cyy), max(cyy)
    grey = [(x, y) for y in range(ny0 + (ny1 - ny0) // 2, min(H, ny1 + 150)) for x in range(max(0, n0 - 80), min(W, n1 + 80))
            if near(px(x, y), CAP, 22) and max(px(x, y)) > 25]
    rows = {}
    for x, y in grey: rows.setdefault(y, []).append(x)
    ys = [y for y, xs in rows.items() if len(xs) >= 15]
    if not ys: raise SystemExit(f"{f}: no caption pixels in the caption color {T['caption_rgb']}")
    cy0, cy1 = min(ys), max(ys)
    cols = {}
    for x, y in grey:
        if cy0 <= y <= cy1: cols[x] = cols.get(x, 0) + 1
    xs = [x for x, c in cols.items() if c >= 2]
    return (n0, n1, ny0, ny1), (min(xs), max(xs), cy0, cy1)


for name, f in [a.split("=", 1) for a in sys.argv[1:]]:
    (n0, n1, ny0, ny1), (c0, c1, cy0, cy1) = measure(f)
    print(f"{name:12s} number x {n0}-{n1} y {ny0}-{ny1} (h {ny1 - ny0}) | caption x {c0}-{c1} y {cy0}-{cy1} (h {cy1 - cy0}) | "
          f"centre diff {((c0 + c1) - (n0 + n1)) / 2:+.1f}px  width diff {(c1 - c0) - (n1 - n0):+d}px  gap {cy0 - ny1:+d}px")

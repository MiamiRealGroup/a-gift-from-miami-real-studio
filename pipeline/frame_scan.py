"""QC C2 / C2b: black or missing picture, frozen picture and skin tone over the WHOLE video. (rule zero)

usage (a rendered or exported file):
  python pipeline/frame_scan.py "<MONTH YEAR>" en "<video.mp4>"
usage (the live Resolve timeline, before rendering), from `get_thumbnails` grids:
  python pipeline/frame_scan.py "<MONTH YEAR>" en --grid "<grid.jpg>" FIRST LAST COUNT [--grid ... ]
     FIRST/LAST = first and last timeline frame of the thumbnails (0 = 01:00:00:00), COUNT = thumbnails in the grid
     (thumbnails are evenly spaced). Do 3 staggered passes (e.g. start at 0, +90, +180 frames) so the timeline is
     sampled every ~3 s.
writes EDITS/<month>/qc_frames_<lang>.json

What it measures:
 - every ~3 s: average brightness (black < 0.06 = FAIL: a clip went black or offline; Nov 2026 had 28 s of it)
 - the host's skin on every sampled A-roll frame (B-roll windows from broll_plan.json are skipped): hue / saturation of
   skin-like pixels in the centre of frame. Target from style.json "skin_target"; pass = median in range. No target set = reported, NOT VERIFIED.
 - file mode only: ffmpeg blackdetect (>= 0.1 s) and freezedetect (>= 2 s) on every frame.
"""
import colorsys, json, math, os, re, subprocess, sys
import config as C

month, lang = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
P = C.load(month, "broll_plan.json")
BWIN = [(t, t + P["shots"][n][2]) for t, n in P["plan"].get(lang, [])]
HUE, SAT = (tuple(C.SKIN["hue"]), tuple(C.SKIN["sat"])) if C.SKIN else (None, None)
BLACK = 0.06


def broll(sec): return any(a - 0.1 <= sec <= b + 0.1 for a, b in BWIN)


def measure(rgb, W, H, x0=0, y0=0, w=None, h=None):
    """rgb = raw rgb24 bytes of a WxH image; analyse the w x h box at x0,y0. Returns (brightness, hue, sat, n_skin)."""
    w, h = w or W, h or H
    lum = n = 0; sk = []
    for y in range(y0 + int(0.12 * h), y0 + h - 2, 2):
        row = rgb[y * W * 3:(y * W + W) * 3]
        for x in range(x0 + 2, x0 + w - 2, 2):
            R, G, B = row[3 * x], row[3 * x + 1], row[3 * x + 2]
            lum += 0.2126 * R + 0.7152 * G + 0.0722 * B; n += 1
            if x0 + 0.30 * w <= x <= x0 + 0.72 * w and y <= y0 + 0.62 * h and R > 60 and R > G > B - 10 and R - B > 15:
                sk.append((R, G, B))
    out = [lum / (n * 255) if n else 0, None, None, len(sk)]
    if len(sk) > 200:
        R, G, B = (sum(p[i] for p in sk) / len(sk) for i in range(3))
        hh, _, ss = colorsys.rgb_to_hls(R / 255, G / 255, B / 255); out[1], out[2] = hh * 360, ss
    return out


def decode(path, *vf):
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.split()[0].split(",")
    return int(pr[0]), int(pr[1]), subprocess.run(["ffmpeg", "-v", "error", "-i", path, *vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                                  capture_output=True).stdout


rows, extra = [], {}
if args and args[0] == "--grid":
    i = 0
    while i < len(args) and args[i] == "--grid":
        img, first, last, count = args[i + 1], int(args[i + 2]), int(args[i + 3]), int(args[i + 4]); i += 5
        W, H, rgb = decode(img)
        cols = 5; nrows = math.ceil(count / cols)
        # equal gaps g around 16:9 cells: W = cols*cw + (cols+1)*g ; H = nrows*cw*9/16 + (nrows+1)*g
        cw = (W * (nrows + 1) - H * (cols + 1)) / (cols * (nrows + 1) - nrows * 9 / 16 * (cols + 1)); ch = cw * 9 / 16
        g = (W - cols * cw) / (cols + 1)
        for k in range(count):
            r, c = divmod(k, cols)
            fr = first + round(k * (last - first) / max(count - 1, 1))
            m = measure(rgb, W, H, int(g + c * (cw + g)), int(g + r * (ch + g)), int(cw), int(ch))
            rows.append(dict(frame=fr, tc=C.tc(fr / C.FPS), sec=fr / C.FPS, lum=m[0], hue=m[1], sat=m[2]))
else:
    video = args[0]
    W, H, rgb = decode(video, "-vf", "fps=1/3,scale=640:360")
    W, H, n = 640, 360, 640 * 360 * 3
    for k in range(len(rgb) // n):
        m = measure(rgb[k * n:(k + 1) * n], W, H)
        sec = k * 3 + 1.5
        rows.append(dict(frame=round(sec * C.FPS), tc=C.tc(sec), sec=sec, lum=m[0], hue=m[1], sat=m[2]))
    o = subprocess.run(["ffmpeg", "-hide_banner", "-i", video, "-vf", "blackdetect=d=0.1:pix_th=0.06,freezedetect=n=0.001:d=2",
                        "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    extra = dict(black_segments=re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", o),
                 frozen_segments=re.findall(r"freeze_start: ([\d.]+)", o))

rows.sort(key=lambda r: r["frame"])
black = [r["tc"] for r in rows if r["lum"] < BLACK]
skin = [r for r in rows if r["hue"] is not None and not broll(r["sec"])]
hs, ss = sorted(r["hue"] for r in skin), sorted(r["sat"] for r in skin)
inside = [r for r in skin if HUE and HUE[0] <= r["hue"] <= HUE[1] and SAT[0] <= r["sat"] <= SAT[1]]
med_h, med_s = (hs[len(hs) // 2], ss[len(ss) // 2]) if skin else (None, None)
skin_ok = bool(skin) and (not HUE or (HUE[0] <= med_h <= HUE[1] and SAT[0] <= med_s <= SAT[1]))

print(f"{lang.upper()}: {len(rows)} frames sampled (every ~{(rows[-1]['sec'] - rows[0]['sec']) / max(len(rows) - 1, 1):.1f} s)")
print(f"  black frames: {len(black)} {black if black else ''}  -> {'PASS' if not black else 'FAIL'}")
if extra:
    print(f"  black segments >= 0.1 s: {len(extra['black_segments'])} {extra['black_segments'] or ''}"
          f" | frozen >= 2 s: {len(extra['frozen_segments'])} {extra['frozen_segments'] or ''}"
          f"  -> {'PASS' if not extra['black_segments'] and not extra['frozen_segments'] else 'FAIL'}")
if skin:
    print(f"  skin on {len(skin)} A-roll frames: hue median {med_h:.1f} (min {hs[0]:.1f} max {hs[-1]:.1f}), sat median {med_s:.2f}"
          f" (min {ss[0]:.2f} max {ss[-1]:.2f}); " + (f"{100 * len(inside) // len(skin)}% inside target  -> {'PASS' if skin_ok else 'FAIL'}"
          if HUE else "no skin_target in style.json -> NOT VERIFIED"))
    for r in (skin if HUE else []):
        if not (HUE[0] - 2 <= r["hue"] <= HUE[1] + 2 and SAT[0] - 0.04 <= r["sat"] <= SAT[1] + 0.04):
            print(f"     far off at {r['tc']}: hue {r['hue']:.1f} sat {r['sat']:.2f}  (look at this frame)")
else:
    print("  skin: no A-roll frames measured -> NOT VERIFIED")
C.save(month, f"qc_frames_{lang}.json", dict(rows=rows, black=black, skin_median=[med_h, med_s], **extra))
fail = bool(black) or not skin_ok or bool(extra.get("black_segments")) or bool(extra.get("frozen_segments"))
sys.exit(1 if fail else 0)

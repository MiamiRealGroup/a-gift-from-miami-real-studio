"""Measure skin tone in a frame grab (e.g. the jpg that the Resolve MCP `get_image` tool saves).
usage: python pipeline/skin.py <image> <x,y,w,h face box in pixels>

Prints average skin RGB, HLS hue (deg), saturation and lightness of skin-like pixels in the box, and judges it
against style.json "skin_target" if one is set. Set the target from a frame the host approved as natural:
too low a hue / too high a saturation reads orange; too high a hue / too low a saturation reads green or pale.
"""
import colorsys, subprocess, sys
import config as C

f = sys.argv[1]
x, y, w, h = map(int, sys.argv[2].split(","))
d = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", f, "-vf", f"crop={w}:{h}:{x}:{y},format=rgb24",
                    "-f", "rawvideo", "-"], capture_output=True).stdout
px = [(d[i], d[i + 1], d[i + 2]) for i in range(0, len(d), 3)]
sk = [p for p in px if p[0] > 60 and p[0] > p[1] > p[2] - 10 and p[0] - p[2] > 15]
if not sk:
    raise SystemExit("no skin-like pixels in that box")
n = len(sk)
R, G, B = (sum(p[i] for p in sk) / n for i in range(3))
hh, ll, ss = colorsys.rgb_to_hls(R / 255, G / 255, B / 255)
hue = hh * 360
if C.SKIN:
    (h0, h1), (s0, s1) = C.SKIN["hue"], C.SKIN["sat"]
    verdict = "OK" if h0 <= hue <= h1 and s0 <= ss <= s1 else ("too ORANGE/RED" if hue < h0 or ss > s1 else "too GREEN/PALE")
else:
    verdict = "no skin_target in style.json (not judged)"
print(f"skin px {n}/{len(px)}  RGB {R:.0f},{G:.0f},{B:.0f}  hue {hue:.0f}deg  sat {ss:.2f}  light {ll:.2f}  -> {verdict}")

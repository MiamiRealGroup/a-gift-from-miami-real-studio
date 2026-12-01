# Text BEHIND the host (big key number on the wall, the host in front of it). Colors, font, position: style.json "text_behind".
# Run inside Resolve via run_script_unsafe with the loader pattern. Needs ROOT, NAME (timeline name), and EITHER
#   MONTH + LANG  -> reads EDITS/<MONTH>/key_numbers.json  {"en": [[start_s, "48%", "OF VIEWERS"], ...], "es": [...]}
#   or TEXT, SUB, START_S (and optional END_S) for a single number.
# Optional: CENTER (x, y in 0-1, Fusion coords: y up), SIZE, FADE, HOLD (seconds on screen), FAR/NEAR (depth matte)
#
# How: every V1 clip that a number touches gets ONE Fusion comp "TEXT BEHIND":
#   MediaIn -> [number+caption layers, each fading/rising in its own time window] -> host on top (AI Depth Map) -> MediaOut
# The Depth Map keeps whatever is close to the camera (host + mic + hands) in front of the text.
# Clips the numbers don't touch are not changed. Re-running rebuilds the comps from scratch (safe to repeat).
# The color grade (node 1 look) is applied after Fusion, so the text gets the same look as the shot.
# Undo: remove_text_behind(item) resets the clip's comp to a plain pass-through.
import json, os
FPS = 30
HOLD = globals().get("HOLD", 4.0)
_T = json.load(open(os.path.join(ROOT, "style.json"), encoding="utf-8"))["text_behind"]
CENTER = globals().get("CENTER", tuple(_T.get("center", (0.25, 0.66))))   # empty wall beside the host's head
SIZE = globals().get("SIZE", _T.get("size", 0.22))
NUMBER_RGB = globals().get("NUMBER_RGB", tuple(_T["number_rgb"]))
FADE = globals().get("FADE", 8)
SLIDE = globals().get("SLIDE", 0.03)       # fade-in rises this far (fraction of frame height)
SLIDE_F = globals().get("SLIDE_F", 14)   # over this many frames, easing out
CAPTION_RGB = globals().get("CAPTION_RGB", tuple(_T["caption_rgb"]))
COMP_NAME = "TEXT BEHIND"
FONT_FILE = _T.get("font_file", r"C:\Windows\Fonts\impact.ttf")   # must be the same font as FONT (layout uses its glyphs)
FONT = _T.get("font", "Impact")
import struct

import struct
def load(path):
    d=open(path,'rb').read()
    n=struct.unpack('>H',d[4:6])[0]; tab={}
    for i in range(n):
        tag,cs,off,ln=struct.unpack('>4sIII',d[12+16*i:28+16*i]); tab[tag.decode()]=(off,ln)
    ho=tab['head'][0]; upm=struct.unpack('>H',d[ho+18:ho+20])[0]; locfmt=struct.unpack('>h',d[ho+50:ho+52])[0]
    hh=tab['hhea'][0]; asc,desc=struct.unpack('>hh',d[hh+4:hh+8]); nh=struct.unpack('>H',d[hh+34:hh+36])[0]
    mo=tab['maxp'][0]; ng=struct.unpack('>H',d[mo+4:mo+6])[0]
    hm=tab['hmtx'][0]; adv=[];lsb=[]
    for i in range(ng):
        j=min(i,nh-1)
        a=struct.unpack('>H',d[hm+4*j:hm+4*j+2])[0]
        l=struct.unpack('>h',d[hm+4*i:hm+4*i+2])[0] if i<nh else struct.unpack('>h',d[hm+4*nh+2*(i-nh):hm+4*nh+2*(i-nh)+2])[0]
        adv.append(a); lsb.append(l)
    lo=tab['loca'][0]
    loca=[struct.unpack('>H',d[lo+2*i:lo+2*i+2])[0]*2 for i in range(ng+1)] if locfmt==0 else [struct.unpack('>I',d[lo+4*i:lo+4*i+4])[0] for i in range(ng+1)]
    go=tab['glyf'][0]
    bbox=[struct.unpack('>hhhh',d[go+loca[i]+2:go+loca[i]+10]) if loca[i+1]>loca[i] else (0,0,0,0) for i in range(ng)]
    co=tab['cmap'][0]; nt=struct.unpack('>H',d[co+2:co+4])[0]; cmap={}
    for i in range(nt):
        pid,eid,off=struct.unpack('>HHI',d[co+4+8*i:co+12+8*i]); so=co+off
        if struct.unpack('>H',d[so:so+2])[0]==4 and pid==3:
            segx2=struct.unpack('>H',d[so+6:so+8])[0]; sc=segx2//2
            ends=struct.unpack('>%dH'%sc,d[so+14:so+14+segx2]); p=so+16+segx2
            starts=struct.unpack('>%dH'%sc,d[p:p+segx2]); deltas=struct.unpack('>%dh'%sc,d[p+segx2:p+2*segx2]); ro=p+2*segx2
            ranges=struct.unpack('>%dH'%sc,d[ro:ro+segx2])
            for k in range(sc):
                for ch in range(starts[k],min(ends[k],0x24f)+1):
                    if ranges[k]==0: g=(ch+deltas[k])&0xFFFF
                    else:
                        gp=ro+2*k+ranges[k]+2*(ch-starts[k]); g=struct.unpack('>H',d[gp:gp+2])[0]
                        if g: g=(g+deltas[k])&0xFFFF
                    cmap[chr(ch)]=g
            break
    def ink(s):
        """ink box of a string in em units, origin = pen start on baseline: (x0, x1, y0, y1, advance)"""
        x=0; xs=[]; ys=[]
        for c in s:
            g=cmap.get(c,0); b=bbox[g]
            if b!=(0,0,0,0): xs+= [x+b[0], x+b[2]]; ys+=[b[1],b[3]]
            x+=adv[g]
        return (min(xs)/upm, max(xs)/upm, min(ys)/upm, max(ys)/upm, x/upm)
    return ink, asc/upm, desc/upm

INK, ASC, DESC = load(FONT_FILE)

# ---- Exact layout (measured on clean 1920x1080 grabs, matches the font data to ~2 px) ----
# Text+ Size 1.0 = 1258 px per em on the 1080-line output; Center (V anchor "center") sits at the middle of the
# font's line box, so the baseline is (ASC+DESC)/2 em below Center. Character spacing 1.04 adds TRACK em per gap.
PX_PER_SIZE = 1258.0
TRACK = 0.056
OUT_W, OUT_H = 1920.0, 1080.0
GAP = globals().get("GAP", 0.10)       # space between number and caption, as a fraction of the number's ink height
MAX_W = globals().get("MAX_W", 0.24)   # widest the number may be, as a fraction of frame width
CAP_SPACING = 1.04


def number_size(num):
    x0, x1, _, _, _ = INK(num)
    return min(SIZE, MAX_W * OUT_W / ((x1 - x0) * PX_PER_SIZE))


def layout(num, cap):
    """Returns ((num_size, num_center), (cap_size, cap_center)) in Fusion units (x 0-1 left-right, y 0-1 bottom-up),
    so the caption's ink is exactly as wide as the number's ink, centred on it, GAP below it."""
    sz_n = number_size(num)
    em_n = sz_n * PX_PER_SIZE
    nx0, nx1, ny0, ny1, nadv = INK(num)
    # number: Text+ centres the advance box on Center x; find where its ink actually sits
    cxn_px = CENTER[0] * OUT_W
    ink_c_n = cxn_px + ((nx0 + nx1) / 2 - nadv / 2) * em_n
    ink_w = (nx1 - nx0) * em_n
    cyn_px = (1 - CENTER[1]) * OUT_H                      # from top
    base_n = cyn_px + (ASC + DESC) / 2 * em_n
    ink_bottom_n = base_n - ny0 * em_n
    ink_h_n = (ny1 - ny0) * em_n
    if not cap:
        return (sz_n, CENTER), None
    cx0, cx1, cy0, cy1, cadv = INK(cap)
    # vertical gap is measured to the cap height, not to accents (DÍAS, AÑO would otherwise sit lower)
    import unicodedata
    plain = "".join(ch for ch in unicodedata.normalize("NFD", cap) if not unicodedata.combining(ch))
    cy1 = INK(plain)[3]
    gaps = max(len(cap) - 1, 0) * TRACK
    em_c = ink_w / ((cx1 - cx0) + gaps)                   # same ink width as the number
    sz_c = em_c / PX_PER_SIZE
    adv_c = cadv + gaps
    cxc_px = ink_c_n - ((cx0 + cx1 + gaps) / 2 - adv_c / 2) * em_c
    top_c = ink_bottom_n + GAP * ink_h_n
    base_c = top_c + cy1 * em_c
    cyc_px = base_c - (ASC + DESC) / 2 * em_c
    return (sz_n, CENTER), (sz_c, (cxc_px / OUT_W, 1 - cyc_px / OUT_H))


tl = {project.GetTimelineByIndex(i).GetName(): project.GetTimelineByIndex(i) for i in range(1, project.GetTimelineCount() + 1)}
t = tl[NAME]
project.SetCurrentTimeline(t)
st = t.GetStartFrame()
if "MONTH" in globals():
    ITEMS = json.load(open(os.path.join(ROOT, "EDITS", MONTH, "key_numbers.json"), encoding="utf-8"))[LANG]
else:
    ITEMS = [[START_S, TEXT, globals().get("SUB", "")] + ([END_S] if "END_S" in globals() else [])]
# each item -> (first frame, last frame, number, caption) in timeline frames
WINDOWS = [(round(x[0] * FPS), round((x[3] if len(x) > 3 else x[0] + HOLD) * FPS), x[1], x[2]) for x in ITEMS]


def anim(tool, inp, keys):
    """Keyframe tool[inp]. AddModifier also drops a key at the comp's current time with the input's current
    value (e.g. Blend = 1 at frame 0, which made text fade in from the start of the clip). We overwrite that key
    with the value our own curve has at that frame, so the curve is exactly ours."""
    keys = sorted(keys)
    def value_at(f):
        if f <= keys[0][0]: return keys[0][1]
        if f >= keys[-1][0]: return keys[-1][1]
        for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
            if f0 <= f <= f1: return v0 + (v1 - v0) * (f - f0) / (f1 - f0)
    ct = tool.Comp().CurrentTime
    tool.AddModifier(inp, "BezierSpline")
    for f, v in keys + [(ct, value_at(ct))]:
        tool.SetInput(inp, v, f)


def get_clean_comp(it):
    """One comp per clip, named COMP_NAME, emptied back to MediaIn -> MediaOut.
    (Resolve refuses to delete a clip's last Fusion comp, so we rebuild in place.)"""
    names = it.GetFusionCompNameList() or []
    if not names:
        it.AddFusionComp(); names = it.GetFusionCompNameList()
    for n in names[1:]:
        it.DeleteFusionCompByName(n)
    if names[0] != COMP_NAME:
        it.RenameFusionCompByName(names[0], COMP_NAME)
    it.LoadFusionCompByName(COMP_NAME)
    comp = it.GetFusionCompByName(COMP_NAME)
    comp.Lock()
    for tool in list(comp.GetToolList(False).values()):
        if tool.GetAttrs()["TOOLS_RegID"] not in ("MediaIn", "MediaOut"):
            tool.Delete()
    comp.FindTool("MediaOut1").Input = comp.FindTool("MediaIn1").Output
    comp.Unlock()
    return comp


def remove_text_behind(it):
    """Undo: leaves the clip with a plain pass-through comp (looks exactly like no effect)."""
    if COMP_NAME in (it.GetFusionCompNameList() or []):
        get_clean_comp(it)


def build_clip(it, s, e, wins):
    comp = get_clean_comp(it)
    comp.Lock()
    mi, mo = comp.FindTool("MediaIn1"), comp.FindTool("MediaOut1")

    def text_tool(name, text, size, center, rgb, spacing=1.0):
        tt = comp.AddTool("TextPlus", -32768, -32768)
        tt.SetAttrs({"TOOLS_Name": name})
        tt.StyledText = text
        tt.Font = FONT; tt.Style = "Regular"
        tt.Size = size
        tt.Center = {1: center[0], 2: center[1]}
        tt.Red1, tt.Green1, tt.Blue1 = rgb
        tt.CharacterSpacing = spacing
        return tt

    plate = mi.Output
    for n, (a_f, b_f, num, cap) in enumerate(wins, 1):
        # big number in the brand color, caption in dark grey underneath, exactly as wide as the number
        (sz_n, c_n), capl = layout(num, cap)
        layer = text_tool(f"KeyNumber{n}", num, sz_n, c_n, NUMBER_RGB)
        if cap:
            sz_c, c_c = capl
            sub = text_tool(f"KeyCaption{n}", cap, sz_c, c_c, CAPTION_RGB, CAP_SPACING)
            mtx = comp.AddTool("Merge", -32768, -32768)
            mtx.SetAttrs({"TOOLS_Name": f"NumberPlusCaption{n}"})
            mtx.Background = layer.Output
            mtx.Foreground = sub.Output
            layer = mtx

        ra, rb = a_f - s, b_f - s  # window in this clip's comp frames (0 = clip start)

        # gentle rise while it fades in (a clip that continues a number just holds it still)
        xf = comp.AddTool("Transform", -32768, -32768)
        xf.SetAttrs({"TOOLS_Name": f"TextRise{n}"})
        xf.Input = layer.Output
        if ra > 0:
            xf.AddModifier("Center", "XYPath")
            path = xf.Center.GetConnectedOutput().GetTool()
            anim(path, "X", [(ra - 1, 0.5), (ra + SLIDE_F, 0.5), (rb + 1, 0.5)])
            anim(path, "Y", [(ra - 1, 0.5 - SLIDE), (ra + SLIDE_F, 0.5), (rb + 1, 0.5)])
        else:
            xf.Center = {1: 0.5, 2: 0.5}

        mg = comp.AddTool("Merge", -32768, -32768)
        mg.SetAttrs({"TOOLS_Name": f"TextOverWall{n}"})
        mg.Background = plate
        mg.Foreground = xf.Output
        keys = []
        keys += [(ra - 1, 0.0), (ra + FADE, 1.0)] if ra > 0 else [(0, 1.0)]
        keys += [(rb - FADE, 1.0), (rb + 1, 0.0)] if rb < e - s else []
        anim(mg, "Blend", keys)
        plate = mg.Output

    depth = comp.AddTool("DepthMap", -32768, -32768)
    depth.SetAttrs({"TOOLS_Name": "HostMatte"})
    depth.Input = mi.Output
    depth.Mode = "Better"
    depth.DepthMapPreview = 0
    # depth map on the original set: wall ~0.05-0.25, host's head ~0.4, body ~0.6-0.7, mic/hands brighter.
    # Map levels clip it to a clean matte: below FAR = behind (text shows), above NEAR = in front.
    depth.AdjustMapLevels = 1
    depth.FarLimit = globals().get("FAR", 0.26)
    depth.NearLimit = globals().get("NEAR", 0.34)
    depth.Postprocessing = 1
    depth.PostFilter = 0.6
    depth.Blur = 0.02

    pm = comp.AddTool("AlphaMultiply", -32768, -32768)  # depth matte is straight alpha: premultiply before the Merge
    pm.SetAttrs({"TOOLS_Name": "HostPremult"})
    pm.Input = depth.Output

    top = comp.AddTool("Merge", -32768, -32768)
    top.SetAttrs({"TOOLS_Name": "HostInFront"})
    top.Background = plate
    top.Foreground = pm.Output
    mo.Input = top.Output
    comp.Unlock()
    # Depth Map settings made while the comp is locked are not picked up by the AI tool until an input changes
    # afterwards (symptom: matte covers the whole frame, text invisible). Nudge it once, after Unlock.
    depth.SetInput("DepthMapPreview", 1)
    depth.SetInput("DepthMapPreview", 0)


done = []
for it in t.GetItemListInTrack("video", 1):
    s, e = it.GetStart() - st, it.GetEnd() - st
    wins = [w for w in WINDOWS if w[1] > s and w[0] < e]
    if not wins:
        continue
    build_clip(it, s, e, wins)
    done.append({"clip_at_s": round(s / FPS, 2), "numbers": [w[2] for w in wins]})

result = {"timeline": NAME, "clips_with_text": done}

"""Step 5: compare the edit against the script.
usage: python pipeline/script_check.py "<MONTH YEAR>" <en|es>
reads  EDITS/<month>/SCRIPT - <LANG>.md, words.json, cuts.json
writes EDITS/<month>/script_check_<lang>.json  (sentence -> timeline start/end, used to plan B-roll and graphics)

Prints, with Resolve timecodes:
  - script passages that are missing from the edit (3+ words), with what was said there instead
  - whether each missing passage was ever said in the raw recording (said-but-cut = EDIT ERROR)
  - numbers in the script vs numbers in the edit
  - repeated 5-word runs within 40 s (a doubled take left in)
RULE (PREFERENCES.md): skipped lines may be intentional -> show the table to the user and ASK. Never add them on your own.
"""
import difflib, json, os, re, sys
import config as C

month, lang = sys.argv[1], sys.argv[2]
Wall = [w for w in C.load(month, "words.json")[lang] if "(" not in w[2]]
segs = C.load(month, "cuts.json")[lang]
FPS = C.FPS


def toks(t):
    t = t.lower().replace("%", " percent" if lang == "en" else " por ciento")
    for a, b in (("let's", "let us"), ("you're", "you are"), ("that's", "that is"), ("it's", "it is"),
                 ("don't", "do not"), ("we're", "we are"), ("there's", "there is")):
        t = t.replace(a, b)
    t = re.sub(r"(\d),(\d)", r"\1\2", t)
    t = re.sub(r"(\d)\.(\d)", r"\1point\2", t)
    out = []
    for x in re.findall(r"[\wáéíóúñü$]+", t):
        x = re.sub(r"(\d+)(st|nd|rd|th)$", r"\1", x.strip("$"))
        if x: out.append(x)
    return out


def tokens_with_time(words, keep):
    out, disp = [], []
    for w in words:
        if keep(w) is None: continue
        for tk in toks(w[2]):
            out.append((tk, keep(w))); disp.append(w[2].strip())
    return out, disp


# timeline time for kept words
spans, tl = [], 0.0
for s in segs:
    a, b = s["src_in"] / FPS, s["src_out"] / FPS
    spans.append((a, b, tl)); tl += b - a


def kept_time(w):
    m = (w[0] + w[1]) / 2
    for a, b, t in spans:
        if a <= m < b: return t + (w[0] - a)
    return None


kept, kdisp = tokens_with_time(Wall, kept_time)
ktok = [k[0] for k in kept]
lo, hi = segs[0]["src_in"] / FPS - 5, segs[-1]["src_out"] / FPS + 5
raw, _ = tokens_with_time([w for w in Wall if lo <= w[0] <= hi], lambda w: w[0])
rtok = [r[0] for r in raw]

# script
text = open(C.script_file(month, lang), encoding="utf-8").read()
body = []
for line in text.splitlines():
    s = line.strip()
    if re.fullmatch(r"\**\s*END\s*\**", s, re.I): break
    if not s or s.startswith("#") or s.startswith(">") or re.fullmatch(r"\d", s): continue
    body.append(s)
sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+", " ".join(body)) if s.strip()]
stok, sidx = [], []
for i, s in enumerate(sents):
    for t in toks(s): stok.append(t); sidx.append(i)


def align(target):
    sm = difflib.SequenceMatcher(None, stok, target, autojunk=False)
    hit = [None] * len(stok)
    for blk in sm.get_matching_blocks():
        for j in range(blk.size): hit[blk.a + j] = blk.b + j
    return sm, hit


sm, hit = align(ktok)
_, rhit = align(rtok)
cov = sum(h is not None for h in hit) / len(stok)
print(f"== {lang.upper()} {month}: {len(sents)} script sentences | {100 * cov:.0f}% of script words in the edit, in order")

print("\n-- Script passages missing from the edit (3+ words):")
nmiss = 0
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op in ("delete", "replace") and i2 - i1 >= 3:
        in_raw = sum(rhit[k] is not None for k in range(i1, i2)) / (i2 - i1)
        said = " ".join(dict.fromkeys(kdisp[j1:j2]))[:80] if j2 > j1 else "(nothing)"
        where = C.tc(kept[min(j1, len(kept) - 1)][1])
        flag = "SAID BUT CUT -> EDIT ERROR, CHECK" if in_raw > 0.6 else "never said on camera" if in_raw < 0.3 else "partly said"
        print(f"  {where}  [{flag}]\n     script: {' '.join(stok[i1:i2])}\n     said:   {said}")
        nmiss += 1
if not nmiss: print("  none")

print("\n-- Numbers (script vs edit):")
from collections import Counter
cs, ck = Counter(t for t in stok if re.search(r"\d", t)), Counter(t for t in ktok if re.search(r"\d", t))
for n in sorted(set(cs) | set(ck), key=lambda x: (len(x), x)):
    flag = "" if ck[n] >= cs[n] else "  <-- fewer in edit"
    if cs[n] == 0: flag = "  <-- not in script (check: spoken form?)"
    print(f"  {n:>12}: script {cs[n]}  edit {ck[n]}{flag}")

print("\n-- Repeated 5-word runs within 40 s (doubled take?):")
seen, reps = {}, 0
for i in range(len(ktok) - 5):
    g = tuple(ktok[i:i + 5])
    if g in seen and kept[i][1] - kept[seen[g]][1] < 40:
        print(f"  {C.tc(kept[seen[g]][1])} and {C.tc(kept[i][1])}: {' '.join(g)}"); reps += 1
    seen[g] = i
if not reps: print("  none")

# sentence timing for B-roll / graphics planning
st = []
for i, s in enumerate(sents):
    pos = [hit[k] for k in range(len(stok)) if sidx[k] == i and hit[k] is not None]
    if not pos: st.append({"i": i, "start": None, "end": None, "text": s}); continue
    j = max(pos)
    st.append({"i": i, "start": round(kept[min(pos)][1], 2),
               "end": round(kept[j + 1][1] if j + 1 < len(kept) else tl, 2), "text": s})
C.save(month, f"script_check_{lang}.json", st)
print(f"\nsentence timings -> EDITS/{month}/script_check_{lang}.json")

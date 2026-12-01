r"""Compare ToT's Legend red star (set62, out of wardrobe_tot_legend_r_extract.py) with the wardrobe's TTO Legend R and the
plain Legend: per piece the mean RGB difference (0-255, both resized to 256 px) and a side-by-side sheet.

  uv run --no-project --with pillow --with numpy python -I pipeline/wardrobe_tot_legend_r_compare.py [--assets tot_assets/2026-11-07]

Output: <assets>/legend_r/compare.json and <assets>/legend_r/sheets/<cls>.png (columns: plain | TTO R | ToT 62).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "wardrobe", "data")
argv = sys.argv[1:]
ASSETS = argv[argv.index("--assets") + 1] if "--assets" in argv else os.path.join(ROOT, "tot_assets", "2026-11-07")
PNG = os.path.join(ASSETS, "legend_r", "png")
TAG = {"bat": "bat", "bison": "bsn", "cat": "cat", "chameleon": "chm", "mole": "mol", "monkey": "mnk", "panda": "pnd",
       "penguin": "pgn", "rabbit": "rab", "sheep": "shp", "whale": "whl", "wolf": "wlf"}
KINDS = {"c": "accessories", "w": "weapons", "t": "trinkets"}
# ToT's weapon texture suffix -> the wardrobe's R piece (a weapon of one part: its only R piece)
WEAPON_PART = {"_arrow": "legendArrowR", "_left": "legendGauntletR_L", "_right": "legendGauntletR_R",
               "_lance": "legendLanceR", "_shield": "legendShieldR"}


def load(path):
    return Image.open(path).convert("RGBA")


def diff(a, b):
    a, b = (np.asarray(x.convert("RGB").resize((256, 256), Image.LANCZOS), float) for x in (a, b))
    return round(float(np.abs(a - b).mean()), 2)


def tex_of(entry):
    import re
    return sorted(set(re.findall(r'"tex": ?"([^"]+)"', json.dumps(entry))))


def pieces(cls):
    """(ToT texture name, kind, R piece name, plain piece name) for this class."""
    tag, out = TAG[cls], []
    for f in sorted(os.listdir(PNG)):
        stem = f[:-4]
        if not stem[2:].startswith(tag + "62") or stem[0] not in KINDS:
            continue
        kind, suffix = KINDS[stem[0]], stem[2 + len(tag) + 2:]
        if suffix == "effect":
            out.append((stem, kind, None, None))
            continue
        L = json.load(open(os.path.join(DATA, cls, f"props_{kind}.json"), encoding="utf-8"))
        rs = [e for e in L if e["name"].startswith("legend") and (e["name"].endswith("R") or e["name"].endswith(("R_L", "R_R")))
              and e["name"] != "legend" and not e["name"].endswith("_R") or e["name"] in ("legendGauntletR_L", "legendGauntletR_R")]
        rs = [e for e in rs if e["name"] not in ("legendGauntlet_R",)]
        if suffix:
            r = WEAPON_PART[suffix]
        elif kind == "weapons":
            names = [e["name"] for e in rs if e["name"] not in WEAPON_PART.values()]
            r = names[0] if names else None
        else:
            r = "legendHelmetR" if kind == "accessories" else "legendTrinketR"
        out.append((stem, kind, r, None))
    return out


def main():
    os.makedirs(os.path.join(ASSETS, "legend_r", "sheets"), exist_ok=True)
    report = {}
    for cls, tag in TAG.items():
        rows, cells = [], []
        for c in range(1, 6):     # the outfit per colour
            tot = os.path.join(PNG, f"a_{tag}62_{c}.png")
            if not os.path.exists(tot):
                continue
            plain, r = (os.path.join(DATA, cls, "tex", f"legend{c}{e}.webp") for e in ("", "R"))
            a, b, t = load(plain), load(r) if os.path.exists(r) else None, load(tot)
            rows.append({"piece": f"legend colour {c}", "tot": os.path.basename(tot), "size": t.size,
                         "tto_size": b.size if b else None, "vs_tto_r": diff(b, t) if b else None, "vs_plain": diff(a, t),
                         "tto_r_vs_plain": diff(a, b) if b else None})
            cells.append((rows[-1]["piece"], a, b, t))
        for stem, kind, rname, _ in pieces(cls):
            t = load(os.path.join(PNG, stem + ".png"))
            if rname is None:
                rows.append({"piece": stem, "tot": stem + ".png", "size": t.size, "note": "effect texture (no wardrobe piece)"})
                cells.append((stem, None, None, t))
                continue
            L = {e["name"]: e for e in json.load(open(os.path.join(DATA, cls, f"props_{kind}.json"), encoding="utf-8"))}
            e = L.get(rname)
            plain_name = rname.replace("R_L", "_L").replace("R_R", "_R") if rname.endswith(("R_L", "R_R")) else rname[:-1]
            p = L.get(plain_name)
            tex = lambda x: load(os.path.join(DATA, "props", "tex", tex_of(x)[0])) if x and tex_of(x) else None
            b, a = tex(e), tex(p)
            rows.append({"piece": rname, "kind": kind, "tot": stem + ".png", "size": t.size,
                         "tto_tex": tex_of(e)[0] if e else None, "tto_size": b.size if b else None,
                         "lookAlike": bool(e and e.get("lookAlike")),
                         "vs_tto_r": diff(b, t) if b else None, "vs_plain": diff(a, t) if a else None,
                         "tto_r_vs_plain": diff(a, b) if a and b else None})
            cells.append((rname, a, b, t))
        report[cls] = rows
        # the sheet: plain | TTO R | ToT 62, 192 px cells
        S, pad = 192, 22
        sheet = Image.new("RGB", (3 * S + 4 * 8, len(cells) * (S + pad) + 8), (40, 40, 44))
        d = ImageDraw.Draw(sheet)
        for i, (name, a, b, t) in enumerate(cells):
            y = 8 + i * (S + pad)
            d.text((8, y), name, fill=(230, 230, 230))
            for j, im in enumerate((a, b, t)):
                if im is None:
                    continue
                x = 8 + j * (S + 8)
                bg = Image.new("RGBA", (S, S), (90, 90, 96, 255))
                bg.alpha_composite(im.resize((S, S), Image.LANCZOS))
                sheet.paste(bg.convert("RGB"), (x, y + 14))
        sheet.save(os.path.join(ASSETS, "legend_r", "sheets", f"{cls}.png"))
    json.dump(report, open(os.path.join(ASSETS, "legend_r", "compare.json"), "w", encoding="utf-8"), indent=1)
    for cls, rows in report.items():
        for r in rows:
            print(f"{cls:9} {r['piece']:20} tot {str(r.get('size')):12} tto {str(r.get('tto_size')):12} "
                  f"vsTTO-R {r.get('vs_tto_r')!s:6} vsPlain {r.get('vs_plain')!s:6} TTO-R/plain {r.get('tto_r_vs_plain')!s:6} {r.get('note', '')}{' lookAlike' if r.get('lookAlike') else ''}")


if __name__ == "__main__":
    main()

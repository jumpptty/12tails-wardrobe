r"""ToT's Legend red star (70 ดด. from ToT, "set62") into the wardrobe, beside TTO's (user 2026-12-01: "please add 70ดด
from ToT too together with their logos").

  uv run --no-project --with UnityPy --with pillow --with cryptography python -I pipeline/wardrobe_tot_legend_r_extract.py
  uv run --no-project --with pillow --with numpy python -I pipeline/wardrobe_tot_legend_r.py [--assets tot_assets/2026-11-07]

Run it after wardrobe_tto_legend_r.py (it copies TTO's R pieces and icons: their mounts, placements and codes are the
same item's), so after wardrobe_data.py / wardrobe_icons.py / bb_item_codes.py: wardrobe_tto_legend_r.py, then this.
A rerun is idempotent.

ToT's 70 ดด is the same game item (code 62) in another client, drawn differently: a dark purple / black / gold scheme with
red and cyan marks, on the plain Legend's own UV layouts (ToT puts the texture on BB's Legend models: runtime textures
named by item code, wardrobe_tot_legend_r_extract.py). Every ToT picture differs from TTO's R and from the plain one
(wardrobe_tot_legend_r_compare.py: mean RGB difference 15..156 of 255). In the wardrobe it is edition "T" of the Legend:
  <cls>/tex/legend<c>T.webp     ToT's outfit per colour (a_<tag>62_<c>; the Wolf's under LegacyArmorRuntimeTextures/Wolf)
  <cls>/outfits.json            legend "editions": {"T": [colours]}, "ttoEditions" + "T" (TTO's rules for an edition:
                                preview only online, the edition's own pieces only in its set, the publish's candidate
                                legendT), "totEditions": ["T"] (the page shows ToT's logo, not TTO's)
  <cls>/props_<kind>.json       legend<Piece>T (Panda legendGauntletT_L / _R): TTO's R entry with ToT's texture, "tot": true
                                (c_<tag>62 helmet, w_<tag>62[_arrow|_left|_right|_lance|_shield] weapon, t_<tag>62 trinket)
  props/tex/tot_<name>.png      ToT's textures
  icons.json                    each T piece = its R piece's codes and red-star icon (ToT's 62 icons are BB's pictures);
                                the outfit's editions.T = its R icon
Left out: the Bat's trinket (t_bat62 is a particle picture; the Bat has no trinket model, BB's or TTO's), the weapons'
effect textures (w_cat62effect, w_mnk62effect, w_pgn62effect: no wardrobe piece draws them) and the Mole's set61 (the
plain Legend, slightly retouched: not a red star).
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "wardrobe", "data")
argv = sys.argv[1:]
ASSETS = argv[argv.index("--assets") + 1] if "--assets" in argv else os.path.join(ROOT, "tot_assets", "2026-11-07")
PNG = os.path.join(ASSETS, "legend_r", "png")
TAG = {"bat": "bat", "bison": "bsn", "cat": "cat", "chameleon": "chm", "mole": "mol", "monkey": "mnk", "panda": "pnd",
       "penguin": "pgn", "rabbit": "rab", "sheep": "shp", "whale": "whl", "wolf": "wlf"}
KINDS = ("weapons", "accessories", "trinkets")
# a weapon in two parts: ToT's texture suffix per part (the main part has none)
PART = {"legendArrowR": "_arrow", "legendGauntletR_L": "_left", "legendGauntletR_R": "_right", "legendLanceR": "_lance",
        "legendShieldR": "_shield"}
R_PIECE = re.compile(r"^legend.*[a-z0-9]R(_[LR])?$")      # TTO's R pieces (wardrobe_tto_legend_r.R_NAME)


def differ(a, b):
    a, b = (np.asarray(x.convert("RGB").resize((256, 256)), float) for x in (a, b))
    return float(np.abs(a - b).mean())


def tot_tex(cls, kind, rname):
    """ToT's set62 texture for TTO's R piece rname, or None."""
    tag = TAG[cls]
    pre = {"weapons": "w", "accessories": "c", "trinkets": "t"}[kind]
    p = os.path.join(PNG, f"{pre}_{tag}62{PART.get(rname, '')}.png")
    return p if os.path.exists(p) else None


def main():
    if not os.path.isdir(PNG):
        sys.exit(f"no {PNG}: run wardrobe_tot_legend_r_extract.py first")
    meta = json.load(open(os.path.join(DATA, "meta.json"), encoding="utf-8"))
    ip = os.path.join(DATA, "icons.json")
    icons = json.load(open(ip, encoding="utf-8"))
    report = []
    for cls in (c["cls"] for c in meta["classes"]):
        tag = TAG[cls]
        op = os.path.join(DATA, cls, "outfits.json")
        outfits = json.load(open(op, encoding="utf-8"))
        leg = next((o for o in outfits if o["name"] == "legend"), None)
        got = []
        for c in (leg or {}).get("colors", []):
            src = os.path.join(PNG, f"a_{tag}62_{c}.png")
            if not os.path.exists(src):
                continue
            plain = Image.open(os.path.join(DATA, cls, "tex", f"legend{c}.webp"))
            t = Image.open(src).convert("RGB")
            r_path = os.path.join(DATA, cls, "tex", f"legend{c}R.webp")
            d = min(differ(plain, t), differ(Image.open(r_path), t) if os.path.exists(r_path) else 999)
            if d <= 2:
                report.append(f"{cls} legend colour {c} T: same as the plain or TTO's R one, skipped")
                continue
            if t.size != plain.size:      # the face block lands as on the plain colour
                t = t.resize(plain.size, Image.LANCZOS)
            t.save(os.path.join(DATA, cls, "tex", f"legend{c}T.webp"), "WEBP", quality=90, method=4)
            got.append(c)
        if leg is not None:
            eds = dict(leg.get("editions") or {})
            eds.pop("T", None)
            if got:
                eds["T"] = got
            leg["editions"] = eds
            tto_eds = set(leg.get("ttoEditions", [])) - {"T"} | ({"T"} if got else set())
            leg["ttoEditions"] = sorted(tto_eds)
            if got:
                leg["totEditions"] = ["T"]
            else:
                leg.pop("totEditions", None)
            json.dump(outfits, open(op, "w"))
            ic_leg = icons[cls].get("outfits", {}).get("legend")
            if ic_leg is not None:
                ic_leg.setdefault("editions", {}).pop("T", None)
                if got and ic_leg["editions"].get("R"):
                    ic_leg["editions"]["T"] = ic_leg["editions"]["R"]
        report.append(f"{cls} outfit legend T colours {got or 'none'}")

        for kind in KINDS:
            pp = os.path.join(DATA, cls, f"props_{kind}.json")
            props = [p for p in json.load(open(pp, encoding="utf-8")) if not (p.get("tot") and re.match(r"^legend.*[a-z0-9]T(_[LR])?$", p["name"]))]
            own = icons[cls].setdefault(kind, {})
            for k in [k for k in own if re.match(r"^legend.*[a-z0-9]T$", k)]:
                del own[k]
            for p in [x for x in props if R_PIECE.match(x["name"])]:
                src = tot_tex(cls, kind, p["name"])
                if not src:
                    report.append(f"{cls} {p['name']}: no ToT texture")
                    continue
                tname = re.sub(r"R(_[LR])?$", lambda m: "T" + (m.group(1) or ""), p["name"])
                texname = "tot_" + os.path.basename(src)
                pic = Image.open(src).convert("RGBA")
                new = json.loads(json.dumps(p))
                for node in new["nodes"]:
                    if node["name"] == p["name"]:
                        node["name"] = tname
                    for mat in node.get("mats", []):
                        if mat.get("tex"):
                            old = Image.open(os.path.join(DATA, "props", "tex", mat["tex"]))
                            report.append(f"{cls} {tname}: {os.path.basename(src)} (vs TTO's R {differ(old, pic):.1f})")
                            mat["tex"] = texname
                pic.save(os.path.join(DATA, "props", "tex", texname))
                for k in ("tto", "lookAlike"):
                    new.pop(k, None)
                new.update(name=tname, tot=True)
                props.insert(props.index(p) + 1, new)
                stem, rstem = re.sub(r"_[LR]$", "", tname), re.sub(r"_[LR]$", "", p["name"])
                if rstem in own:
                    own[stem] = dict(own[rstem])
            if cls == "bat" and kind == "trinkets" and os.path.exists(os.path.join(PNG, "t_bat62.png")):
                report.append("bat trinket T: t_bat62 is a particle picture and the Bat has no trinket model, left out")
            json.dump(props, open(pp, "w"))
    json.dump(icons, open(ip, "w", encoding="utf-8", newline=""), separators=(",", ":"))
    print(*report, sep="\n")


if __name__ == "__main__":
    main()

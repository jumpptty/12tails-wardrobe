r"""The Legend set's red-star edition, 70 ดาวแดง (ดด.), from a decrypted TTO client (user 2026-12-01: "the 70ดด means the
legend set, but with a different color scheme (ดาวแดง version)"; "make sure they actually look different"; "I allow these
Legend_R series to be released").

  py -3 pipeline/wardrobe_tto_fetch.py --out tto_assets/2026-11-30 --grep "heroes/[a-z]+/(armors/(materials/)?[a-z]+_legend|accessories/legend|weapons/legend|trinkets/legend)"
  uv run --no-project --with UnityPy --with pillow --with numpy python -I pipeline/wardrobe_tto_legend_r.py --assets tto_assets/2026-11-30

TTO ships the red-star look as textures beside the Legend ones in the same bundles, no addresses of their own:
the outfit per colour at the game's address <cls>/armors/materials/legend<c>r (<Cls>_legend<c>_R; the Bat's, red / black /
gold, is named like its plain texture: user 2026-12-01 picked it, "please use the new_legendr", over the ice-blue body
legend1R-5R that only the 11-09 client had) and a material "<texture>R" / "<texture>_R" per piece
whose _MainTex is the red-star texture (Wolf_legendHelmetR -> Wolf_legendHelmet_R). BB has none of them (BB's
legendTrinketR prefabs use the plain texture). The game's materials decide, so: the Bat's wand R is Bat_legendR (its
material is misnamed Bat_legendWand: OVERRIDE), its helmet R Bat_legendHelmetR (the 1024 px ice-blue Bat_*_R textures no
material uses are left out); the Bat's and the Mole's trinket R materials point at the plain texture, so they get no R
piece (it would look the same).

Writes, in wardrobe/data:
  <cls>/tex/legend<c>R.webp      the outfit's R edition per colour (lossy q90 as wardrobe_data.py; resized to the plain
                                 colour's size so the face block lands as on the plain one)
  <cls>/outfits.json             legend: "editions": {"R": [colours]}, "ttoEditions": ["R"] (the page shows the TTO mark on
                                 the R tile and keeps it preview only online; the publish takes the edition when the
                                 released list has "legendR" under outfits)
  <cls>/props_<kind>.json        legend<Piece>R (Panda legendGauntletR_L / _R): the plain piece's entry with the red-star
                                 texture, "tto": true; an existing R entry (BB's, plain texture) is replaced in place, a
                                 new one goes after its plain piece
  props/tex/<texture>.png        the red-star textures
  icons.json                     an R piece BB's code table lacks (the Penguin's legendHelmetR): its Legend R code and
                                 icon (c_pgn62, icons/accessory/pgn62.webp), or the page has no TTO placement for it
Every R picture is checked against its plain one (mean RGB difference > 2 of 255, or the piece is skipped and listed),
except a trinket: the game's R trinket prefab may draw the plain picture (the Mole's), and it is kept so (no Legend piece
lacks its starred R in the game), flagged "lookAlike": true, which keeps it out of the R set. Icons: stars() points every Legend tile at its star, 61 yellow / 62 red.
Run it again after wardrobe_data.py (it rewrites outfits.json and the prop lists) and after
wardrobe_icons.py / bb_item_codes.py (each rewrites icons.json). A rerun is idempotent.
"""
import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np
import UnityPy
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wardrobe_tto_fetch import TOOLS  # noqa: E402  (the Bible's aa_catalog.py on either PC)

GREP = r"(heroes/[a-z]+/(armors/(materials/)?[a-z]+_legend|accessories/legend|weapons/legend|trinkets/legend)|^[a-z]+/armors/materials/legend[1-5]r$)"
OVERRIDE = {"Bat_legendWand": "Bat_legendR"}   # the Bat's R wand material is named Bat_legendWand (texture Bat_legendR)
KINDS = ("weapons", "accessories", "trinkets")
R_NAME = re.compile(r"^legend.*[a-z0-9]R(_[LR])?$")   # legendTrinketR, legendGauntletR_L; not legendGauntlet_R


def differ(a, b):
    a, b = (np.asarray(x.convert("RGB").resize((256, 256)), float) for x in (a, b))
    return float(np.abs(a - b).mean())


def stars(ic, report, cls):
    """Every Legend icon with its star (user 2026-12-01: "70ดล all piece icons must have the yellow star, and 70ดด the red
    star"; BB's icons <tag>60 = no star, 61 = yellow, 62 = red): the plain outfit and pieces take 61, the R ones 62. BB's
    code table names the Penguin's and Rabbit's 61 trinket legendTrinketR (the yellow-star copy of the same model) and their
    62 one legendTrinket_R (no model of its own): the 61 code joins legendTrinket, legendTrinketR becomes the 62 one."""
    num = lambda v, n: dict(v, icon=re.sub(r"\d+\.webp$", n + ".webp", v["icon"])) if v.get("icon") else v
    if "legend" in ic.get("outfits", {}):
        ic["outfits"]["legend"] = num(ic["outfits"]["legend"], "61")
    for kind in KINDS:
        own = ic.get(kind, {})
        if "legendTrinket_R" in own and "legendTrinketR" in own and "legendTrinket" in own:
            own["legendTrinket"]["codes"] = own["legendTrinket"]["codes"] + [c for c in own["legendTrinketR"]["codes"] if c not in own["legendTrinket"]["codes"]]
            own["legendTrinketR"] = own.pop("legendTrinket_R")
            report.append(f"{cls} legendTrinketR: the red-star code {own['legendTrinketR']['codes']} (its 61 code joins legendTrinket)")
        for n, v in list(own.items()):
            if n.startswith("legend"):     # (ToT's 70 ดด, legend<Piece>T: the red star too)
                own[n] = num(v, "62" if R_NAME.match(n) or re.match(r"^legend.*[a-z0-9]T$", n) else "61")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--assets", required=True, help="a decrypted TTO client (catalog.bin + dec/)")
    ap.add_argument("--data", default=os.path.join(os.path.dirname(HERE), "wardrobe", "data"))
    a = ap.parse_args()
    rows = [r.split("\t") for r in subprocess.run(
        [sys.executable, "-P", os.path.join(TOOLS, "aa_catalog.py"), os.path.join(a.assets, "catalog.bin"), "--grep", GREP],
        capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()]
    env = UnityPy.load(*[os.path.join(a.assets, "dec", b) for b in sorted({b for r in rows if len(r) >= 4 for b in r[3].split()})])
    container = dict(env.container.items())
    # the game's own address of each R outfit colour (<cls>/armors/materials/legend<c>r): the Bat's is a picture of its
    # own named like the plain one (Bat_legend1, red / black / gold), so the address decides, not the name
    outfit_r = {tuple(m.groups()): r[2] for r in rows if len(r) >= 4 and (m := re.fullmatch(r"([a-z]+)/armors/materials/legend([1-5])r", r[0]))}
    tex, mats = {}, {}
    for o in env.objects:
        if o.type.name == "Texture2D":
            tex.setdefault(o.peek_name(), o)
        elif o.type.name == "Material" and "legend" in (o.peek_name() or "").lower():
            m = o.read()
            for k, v in m.m_SavedProperties.m_TexEnvs:
                if k == "_MainTex" and v.m_Texture.m_PathID:
                    mats.setdefault(m.m_Name, v.m_Texture.read().m_Name)
    img = {}
    pic = lambda n: img.setdefault(n, tex[n].read().image.convert("RGBA"))

    def red(t):
        """The red-star texture of plain texture t (no extension), or None."""
        r = OVERRIDE.get(t) or mats.get(t + "R") or mats.get(t + "_R")
        return r if r and r != t and r in tex else None

    meta = json.load(open(os.path.join(a.data, "meta.json"), encoding="utf-8"))
    ip = os.path.join(a.data, "icons.json")
    icons = json.load(open(ip, encoding="utf-8"))
    report = []
    for cls in (c["cls"] for c in meta["classes"]):
        cap = cls.capitalize()
        op = os.path.join(a.data, cls, "outfits.json")
        outfits = json.load(open(op, encoding="utf-8"))
        leg = next((o for o in outfits if o["name"] == "legend"), None)
        got = []
        for c in (leg or {}).get("colors", []):
            if (cls, str(c)) not in outfit_r:
                continue
            plain = Image.open(os.path.join(a.data, cls, "tex", f"legend{c}.webp"))
            r = container[outfit_r[(cls, str(c))]].read().image.convert("RGB")
            if differ(plain, r) <= 2:
                report.append(f"{cls} legend colour {c} R: same as the plain one, skipped")
                continue
            if r.size != plain.size:
                r = r.resize(plain.size, Image.LANCZOS)
            r.save(os.path.join(a.data, cls, "tex", f"legend{c}R.webp"), "WEBP", quality=90, method=4)
            got.append(c)
        if got:
            leg["editions"] = dict(leg.get("editions") or {}, R=got)
            leg["ttoEditions"] = sorted(set(leg.get("ttoEditions", [])) | {"R"})
            json.dump(outfits, open(op, "w"))
        report.append(f"{cls} outfit legend R colours {got or 'none'}")
        for kind in KINDS:
            pp = os.path.join(a.data, cls, f"props_{kind}.json")
            props = json.load(open(pp, encoding="utf-8"))
            changed = False
            # (ToT's 70 ดด pieces, legend<Piece>T "tot": wardrobe_tot_legend_r.py's, run after this; never a plain piece)
            for p in [x for x in props if "legend" in x["name"].lower() and not R_NAME.match(x["name"]) and not x.get("tot")]:
                rname = re.sub(r"(_[LR])?$", lambda m: "R" + (m.group(1) or ""), p["name"], count=1)
                new = json.loads(json.dumps(p))
                swapped = []
                for node in new["nodes"]:
                    if node["name"] == p["name"]:
                        node["name"] = rname
                    for mat in node.get("mats", []):
                        t = mat.get("tex", "")[:-4]
                        r = red(t)
                        if r and differ(pic(t) if t in tex else Image.open(os.path.join(a.data, "props", "tex", t + ".png")), pic(r)) > 2:
                            pic(r).save(os.path.join(a.data, "props", "tex", r + ".png"))
                            mat["tex"] = r + ".png"
                            swapped.append(r)
                if not swapped:
                    # no red-star picture: the game's R trinket prefab draws the plain one (the Mole's; the Penguin's and
                    # Rabbit's are BB's own legendTrinketR, kept as they are). Every Legend piece has its starred R in the
                    # game (user 2026-12-01: "legend pieces without stars do not exist"), so the R trinket stays, plain-looking
                    # "lookAlike": it looks like the plain one, so the R set leaves it out (user 2026-12-01: "If the red star
                    # trinket looks the same as the yellow star ones ... don't include them in the set"); it stays a piece
                    if kind != "trinkets":
                        report.append(f"{cls} {rname}: no red-star texture, skipped")
                        continue
                    old = next((x for x in props if x["name"] == rname), None)
                    if old is not None:
                        if not old.get("lookAlike"):
                            old["lookAlike"] = True
                            changed = True
                        report.append(f"{cls} {rname}: kept as it is, looks like the plain one (out of the R set)")
                        continue
                    new["lookAlike"] = True
                    report.append(f"{cls} {rname}: the plain texture, as the game's R prefab draws it (out of the R set)")
                new.update(name=rname, tto=True)
                i = next((k for k, x in enumerate(props) if x["name"] == rname), None)
                if i is None:
                    props.insert(props.index(p) + 1, new)
                else:
                    props[i] = new
                changed = True
                if swapped:
                    report.append(f"{cls} {rname}: {', '.join(sorted(set(swapped)))}")
                # its code, for TTO's placement (placementOf) and the tile's icon: BB's code table names most R pieces
                # (c_wlf62 legendHelmetR); one it lacks (the Penguin's helmet) takes the Legend R number (the outfit's
                # R icon, armor/pgn62) on the plain piece's code: c_pgn62, TTO's own (placed and drawn by the game)
                own = icons[cls].setdefault(kind, {})
                stem = re.sub(r"_[LR]$", "", rname)
                base = own.get(re.sub(r"_[LR]$", "", p["name"]))
                ed = re.search(r"(\d+)\.webp$", ((icons[cls].get("outfits", {}).get("legend") or {}).get("editions") or {}).get("R") or "")
                if stem not in own and base and base.get("codes") and ed:
                    code = re.sub(r"\d+$", ed[1], base["codes"][0])
                    icon = re.sub(r"\d+\.webp$", ed[1] + ".webp", base["icon"] or "")
                    own[stem] = {"icon": icon if os.path.isfile(os.path.join(a.data, icon)) else base["icon"], "codes": [code]}
                    report.append(f"{cls} {stem}: code {code} (not in BB's table)")
            if changed:
                json.dump(props, open(pp, "w"))
    for cls in (c["cls"] for c in meta["classes"]):
        stars(icons[cls], report, cls)
    json.dump(icons, open(ip, "w", encoding="utf-8", newline=""), separators=(",", ":"))
    print(*report, sep="\n")


if __name__ == "__main__":
    main()

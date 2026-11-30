r"""TTO's own face paints (faces 23 and up) for the wardrobe, read straight from a decrypted TTO client (user 2026-11-30:
"new TTO version is in, please update the face paint5 that has been added to the game"; "each classes should have a
total of 20 TTO exclusive faces").

  py -3 pipeline/wardrobe_tto_fetch.py --out tto_assets/2026-11-30 --grep "heroes/[a-z]+/armors/overlay/[a-z]+[0-9]+$"
  uv run --no-project --with UnityPy --with pillow python -I pipeline/wardrobe_tto_faces.py --assets tto_assets/2026-11-30

For every face in the client's catalog (gameassets/characters/heroes/<cls>/armors/overlay/<cls><n>) the data lacks, writes
wardrobe/data/<cls>/faces/<n>.webp the way wardrobe_data.py does (the texture's top-left 256 px, lossless) and adds
{"n": n, "tto": true} to the class's faces in meta.json. A face already in the data is left alone; one whose picture
differs from the client's is listed (--replace takes the client's). Run it again after wardrobe_data.py: that reads the
faces from the video folder's tex/faces_tto, which lacks the ones added since (TTO 2026-11-30: 33-42 of Bison,
Chameleon, Mole, Monkey; Penguin and Whale's 33-42 were in the client before but not in that folder).
"""
import argparse
import json
import os
import re
import subprocess
import sys

import UnityPy
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "wardrobe", "data")
sys.path.insert(0, HERE)
from wardrobe_tto_fetch import TOOLS  # noqa: E402  (the Bible's aa_catalog.py on either PC)

ADDR = re.compile(r"gameassets/characters/heroes/([a-z]+)/armors/overlay/\1(\d+)")


def face(tex):
    return tex.image.convert("RGBA").crop((0, 0, 256, 256))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--assets", required=True, help="a decrypted TTO client (catalog.bin + dec/)")
    ap.add_argument("--replace", action="store_true", help="take the client's picture for faces that differ")
    a = ap.parse_args()
    rows = [r.split("\t") for r in subprocess.run(
        [sys.executable, "-P", os.path.join(TOOLS, "aa_catalog.py"), os.path.join(a.assets, "catalog.bin"),
         "--grep", ADDR.pattern.replace(r"\1", "[a-z]+") + "$"],
        capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()]
    rows = [r for r in rows if len(r) >= 4 and ADDR.fullmatch(r[0])]
    env = UnityPy.load(*[os.path.join(a.assets, "dec", b) for b in sorted({b for r in rows for b in r[3].split()})])
    container = dict(env.container.items())
    mp = os.path.join(OUT, "meta.json")
    meta = json.load(open(mp, encoding="utf-8"))
    by_cls = {c["cls"]: c for c in meta["classes"]}
    added, differ = [], []
    for r in sorted(rows, key=lambda r: (ADDR.fullmatch(r[0])[1], int(ADDR.fullmatch(r[0])[2]))):
        cls, n = ADDR.fullmatch(r[0])[1], int(ADDR.fullmatch(r[0])[2])
        c = by_cls.get(cls)
        if c is None:
            continue
        path = os.path.join(OUT, cls, "faces", f"{n}.webp")
        have = {f["n"]: f for f in c["faces"]}
        img = face(container[r[2]].read())
        if n in have:   # BB's faces (0-22) come from the BB rip, not TTO's copy: only TTO's own are compared
            if have[n]["tto"] and os.path.exists(path) and ImageChops.difference(Image.open(path).convert("RGBA"), img).getbbox():
                differ.append(f"{cls}/{n}")
                if a.replace:
                    img.save(path, "WEBP", quality=90, method=4, lossless=True)
            continue
        if n < 23:
            sys.exit(f"{cls}/{n}: a BB face missing from the data (wardrobe_data.py builds those from the BB rip)")
        img.save(path, "WEBP", quality=90, method=4, lossless=True)
        c["faces"] = sorted(c["faces"] + [{"n": n, "tto": True}], key=lambda f: f["n"])
        added.append(f"{cls}/{n}")
    json.dump(meta, open(mp, "w"), separators=(",", ":"))    # as wardrobe_data.py writes it
    print(f"added {len(added)}:", *added)
    print(f"differ from the client ({'replaced' if a.replace else 'kept'}) {len(differ)}:", *differ)
    for c in meta["classes"]:
        print(f"  {c['cls']}: {sum(f['tto'] for f in c['faces'])} TTO faces")


if __name__ == "__main__":
    main()

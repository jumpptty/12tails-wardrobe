r"""ToT's Legend red star (70 ดด., "set62") out of the ToT install: decrypt the catalog and the set62 bundles, dump the
textures (home PC: the ToT install and its client key live there).

  uv run --no-project --with UnityPy --with pillow --with cryptography python -I pipeline/wardrobe_tot_legend_r_extract.py
      [--game "C:\Program Files (x86)\TalesofTails\game\Data"] [--out tot_assets/<install date>]

Where ToT keeps it (catalog 2026-11-07): not at TTO's short addresses (`<cls>/armors/materials/legend<c>r`, `.../legend/
<piece>r`) but as runtime textures named by BB's item codes, 62 = the red star:
  TTO/LegacyEquipmentRuntimeTextures/Armor/set62/a_<tag>62_<colour>   (the Wolf's: TTO/LegacyArmorRuntimeTextures/Wolf/)
  TTO/LegacyEquipmentRuntimeTextures/Accessory/set62/c_<tag>62        (the helmet)
  TTO/LegacyEquipmentRuntimeTextures/Trinket/set62/t_<tag>62          (the trinket)
  TTO/LegacyWeaponTextures/Set62/w_<tag>62[_arrow|_left|_right|_lance|_shield|effect]
and set61 for the Mole's outfit only (a_mol61_<colour>).

Bundles: TTOENC01, u64 plain length, u32 block size, then per block a 16-byte IV + AES-256-CBC/PKCS7; key = base64 of
TTO.Login.TTOBundleCipher.ClientKey (D:\12tails-assets-archive\tot-skins-2026-11-07\_tools\clientkey.txt; README.md there).
catalog.pack decrypts the same way to raw deflate -> JSON (resources[]: key, bundle, address).

Output (git-ignored): <out>/catalog.json, <out>/legend_r/dec/*.bundle, <out>/legend_r/png/<key's last part>.png,
<out>/legend_r/resources.json (the catalog rows used).
"""
import base64
import json
import os
import re
import sys
import zlib

import UnityPy
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
argv = sys.argv[1:]
GAME = argv[argv.index("--game") + 1] if "--game" in argv else r"C:\Program Files (x86)\TalesofTails\game\Data"
KEYFILE = r"D:\12tails-assets-archive\tot-skins-2026-11-07\_tools\clientkey.txt"
PATTERN = re.compile(r"^TTO/(LegacyEquipmentRuntimeTextures/(Armor|Accessory|Trinket)/set6[12]/|"
                     r"LegacyArmorRuntimeTextures/Wolf/a_wlf62_|LegacyWeaponTextures/Set62/)")


def decrypt(buf, key):
    if buf[:8] != b"TTOENC01":
        raise ValueError("not TTOENC01")
    plen, bs = int.from_bytes(buf[8:16], "little"), int.from_bytes(buf[16:20], "little")
    out, p = bytearray(), 20
    while len(out) < plen:
        n = min(bs, plen - len(out))
        clen = (n // 16 + 1) * 16
        iv, ct = buf[p:p + 16], buf[p + 16:p + 16 + clen]
        d = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        u = padding.PKCS7(128).unpadder()
        out += u.update(d.update(ct) + d.finalize()) + u.finalize()
        p += 16 + clen
    return bytes(out)


def main():
    key = base64.b64decode(open(KEYFILE, encoding="utf-8").read().strip())
    bundles = os.path.join(GAME, "Bundles")
    stamp = os.path.getmtime(os.path.join(bundles, "catalog.pack"))
    import datetime
    date = datetime.date.fromtimestamp(stamp).isoformat()
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(ROOT, "tot_assets", date)
    os.makedirs(os.path.join(out, "legend_r", "dec"), exist_ok=True)
    os.makedirs(os.path.join(out, "legend_r", "png"), exist_ok=True)

    cat = json.loads(zlib.decompress(decrypt(open(os.path.join(bundles, "catalog.pack"), "rb").read(), key), -15))
    json.dump(cat, open(os.path.join(out, "catalog.json"), "w", encoding="utf-8"), ensure_ascii=False)
    rows = [r for r in cat["resources"] if PATTERN.search(r["key"])]
    json.dump(rows, open(os.path.join(out, "legend_r", "resources.json"), "w", encoding="utf-8"), indent=1)
    print(f"catalog {date}: {len(cat['resources'])} resources, {len(rows)} legend R rows")

    paths = []
    for b in sorted({r["bundle"] for r in rows}):
        dst = os.path.join(out, "legend_r", "dec", b + ".bundle")
        if not os.path.exists(dst):
            open(dst, "wb").write(decrypt(open(os.path.join(bundles, b + ".bundle"), "rb").read(), key))
        paths.append(dst)
    env = UnityPy.load(*paths)
    by_addr = {r["address"].lower(): r for r in rows}
    done = 0
    for path, obj in env.container.items():
        r = by_addr.get(path.lower())
        if not r or obj.type.name != "Texture2D":
            continue
        t = obj.read()
        name = r["key"].rsplit("/", 1)[1]
        t.image.save(os.path.join(out, "legend_r", "png", name + ".png"))
        done += 1
    print(f"{len(paths)} bundles, {done} textures -> {os.path.join(out, 'legend_r', 'png')}")
    missing = [r["key"] for r in rows if not os.path.exists(os.path.join(out, "legend_r", "png", r["key"].rsplit("/", 1)[1] + ".png"))]
    if missing:
        print("not a texture / not found:", missing)

    # ToT's item icons (GameGui/Icons/Items/<Armor|Accessory|Weapon|Trinket>/<tag><n>): its own 62 icons for the set, and
    # every other icon to look for ToT-only ones -> <out>/icons/<kind>/<name>.png
    icon_rows = [r for r in cat["resources"] if re.match(r"^GameGui/Icons/Items/(Armor|Accessory|Weapon|Trinket)/", r["key"])]
    os.makedirs(os.path.join(out, "icons", "dec"), exist_ok=True)
    ipaths = []
    for b in sorted({r["bundle"] for r in icon_rows}):
        dst = os.path.join(out, "icons", "dec", b + ".bundle")
        if not os.path.exists(dst):
            open(dst, "wb").write(decrypt(open(os.path.join(bundles, b + ".bundle"), "rb").read(), key))
        ipaths.append(dst)
    ienv = UnityPy.load(*ipaths)
    by_addr = {r["address"].lower(): r for r in icon_rows}
    n = 0
    for path, obj in ienv.container.items():
        r = by_addr.get(path.lower())
        if not r or obj.type.name not in ("Texture2D", "Sprite"):
            continue
        kind, name = r["key"].split("/")[3:5]
        d = os.path.join(out, "icons", kind.lower())
        os.makedirs(d, exist_ok=True)
        obj.read().image.save(os.path.join(d, name + ".png"))
        n += 1
    print(f"{len(ipaths)} icon bundles, {n} of {len(icon_rows)} icons -> {os.path.join(out, 'icons')}")


if __name__ == "__main__":
    main()

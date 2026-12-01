r"""A placeholder icon for ToT's student set (user 2026-12-01: "use this as placeholder for ToT student sets for all 12
classes", "and individual pieces to"): ToT's icons are in the ToT client (home PC, HANDOFF); until then every ToT piece
without an icon (outfit student, studentHat, the student weapon(s), all 12 classes) shows the user's picture.

  py -3 pipeline/wardrobe_tot_icons.py <picture.png>

The picture (the user's, a sweater on a hanger, 512 px, pasted with its transparency flattened to black) gets its outer
black keyed out (only near-black connected to the border, so the dark outlines stay) and is written once at the icons'
size, wardrobe/data/icons/tot/student.webp (128 px, lossless). icons.json: each ToT item (outfits.json / props_*.json
"tot": true) with no icon gets {"icon": "icons/tot/student.webp", "codes": []}; an entry that has an icon is left alone.
Run it again after wardrobe_icons.py / bb_item_codes.py (each rewrites icons.json).
"""
import json
import sys
from collections import deque
from pathlib import Path

from PIL import Image

DATA = Path(__file__).resolve().parent.parent / "wardrobe" / "data"
ICON = "icons/tot/student.webp"


def key_black(im, limit=14):
    """Near-black pixels (max channel < limit) connected to the border -> transparent."""
    im = im.convert("RGBA")
    px, (w, h) = im.load(), im.size
    seen, q = set(), deque((x, y) for x in range(w) for y in (0, h - 1)) + deque((x, y) for y in range(h) for x in (0, w - 1))
    while q:
        x, y = q.popleft()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h) or max(px[x, y][:3]) >= limit:
            continue
        seen.add((x, y))
        px[x, y] = (0, 0, 0, 0)
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return im


def main():
    src = Image.open(sys.argv[1])
    out = DATA / ICON
    out.parent.mkdir(parents=True, exist_ok=True)
    key_black(src).resize((128, 128), Image.LANCZOS).save(out, "WEBP", lossless=True)
    icons = json.loads((DATA / "icons.json").read_text(encoding="utf-8"))
    added = []
    for cls in (c["cls"] for c in json.loads((DATA / "meta.json").read_text(encoding="utf-8"))["classes"]):
        items = [("outfits", o["name"]) for o in json.loads((DATA / cls / "outfits.json").read_text(encoding="utf-8")) if o.get("tot")]
        for kind in ("weapons", "accessories", "trinkets"):
            items += [(kind, p["name"]) for p in json.loads((DATA / cls / f"props_{kind}.json").read_text(encoding="utf-8")) if p.get("tot")]
        for kind, name in items:
            e = icons.setdefault(cls, {}).setdefault(kind, {}).get(name)
            if not (e and e.get("icon")):
                icons[cls][kind][name] = dict(e or {"codes": []}, icon=ICON)
                added.append(f"{cls}/{name}")
    with open(DATA / "icons.json", "w", encoding="utf-8", newline="") as f:
        json.dump(icons, f, separators=(",", ":"))
    print(f"{out}: {len(added)} ToT pieces:", *added)


if __name__ == "__main__":
    main()

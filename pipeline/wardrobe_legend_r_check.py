r"""The Legend's red star R (70 ดด., pipeline/wardrobe_tto_legend_r.py) on the page, per class: the "legend R" set wears
the R outfit edition (not the Bat: TTO has no R outfit for it) and every R piece (each placed as its plain piece; no plain piece in the R set: user 2026-12-01), and the stage looks different from the
plain "legend" set (user 2026-12-01: "make sure they actually look different": mean RGB difference of the two renders >
2 of 255, an identical pair scores 0); the outfit picker's legend R tile carries the TTO mark; no page error. On a published copy (--url; TTO_LOCK)
the outfit's menu offers no download or upload while R is worn, and still does in plain legend.

  uv run --no-project --with playwright==1.65.1 --with pillow --with numpy python -I pipeline/wardrobe_legend_r_check.py [--url <copy>]

Serves this folder on a free port unless --url names a copy. Side by side renders: checks/legend_r/sheet.png (plain
left, R right). Exit 1 on a failure.
"""
import asyncio
import re
import io
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "checks" / "legend_r"
CLASSES = ["bat", "bison", "cat", "chameleon", "mole", "monkey", "panda", "penguin", "rabbit", "sheep", "whale", "wolf"]
STATE = """label => { const d = wardrobe.debug(), s = d.C.sets.find(x => x.label === label);
  return { set: s, st: { outfit: d.C.state.outfit, edition: d.C.state.edition || "", R: d.C.state.R, L: d.C.state.L, Head: d.C.state.Head, Back: d.C.state.Back } }; }"""


async def wear(pg, label):
    """The set picker's tile for this set, clicked (equipSet), the picker closed again; the worn state back."""
    i = await pg.evaluate("l => wardrobe.debug().C.sets.findIndex(x => x.label === l)", label)
    await pg.evaluate("() => wardrobe.debug().openPicker('set')")
    await pg.click(f'#pkBody .pk-item[data-s="{i}"]')
    await pg.wait_for_timeout(1500)
    await pg.keyboard.press("Escape")
    return await pg.evaluate(STATE, label)
POINT = """() => { const { pieceAt, renderer } = wardrobe.debug(), r = renderer.domElement.getBoundingClientRect(), hits = [];
  for (let y = r.top + r.height * .3; y < r.bottom; y += 8) for (let x = r.left + r.width * .3; x < r.right - r.width * .2; x += 8) { const t = pieceAt(x, y); if (t?.slot === 'outfit') hits.push([x, y]); }
  return hits.length ? hits[Math.floor(hits.length / 2)] : null; }"""
# every Legend tile's icon (the outfit's per edition and each piece's): 61 = yellow star on the plain ones, 62 = red on R
ICONS = """async () => { const d = wardrobe.debug(), url = performance.getEntriesByType('resource').map(e => e.name).find(n => /\/icons\.json/.test(n));
  const ic = (await (await fetch(url)).json())[d.C.cls], out = { plain: [], red: [] };
  for (const k of ['accessories', 'weapons', 'trinkets'])
    for (const p of d.C.propLists[k] || []) { if (!/^legend/.test(p.name)) continue; const v = ic[k]?.[p.name] || ic[k]?.[p.name.replace(/_[LR]$/, '')];
      if (v?.icon) out[/[a-z0-9][RT](_[LR])?$/.test(p.name) ? 'red' : 'plain'].push(v.icon); }   // (T: ToT's 70ดด, red too)
  const o = ic.outfits?.legend; if (o) { out.plain.push(o.icon); if (d.C.outfits.find(x => x.name === 'legend')?.editions?.R) out.red.push(o.editions?.R || 'no R icon'); }
  return out; }"""
MENU = "() => [...document.querySelectorAll('#pmenu .pm-item')].map(b => b.dataset.a)"
sys.stdout.reconfigure(encoding="utf-8")
fails = []


def check(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


async def main():
    url = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else None
    OUT.mkdir(parents=True, exist_ok=True)
    srv = None
    if not url:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
        srv = subprocess.Popen([sys.executable, str(ROOT / "pipeline" / "wardrobe_serve.py"), str(port)], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        url = f"http://127.0.0.1:{port}/wardrobe/"
    shots = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={"width": 1366, "height": 704})
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            await pg.goto(url)
            await pg.wait_for_function("() => window.wardrobe && wardrobe.debug().C && wardrobe.debug().C.sets", timeout=120000)
            for cls in CLASSES:
                await pg.evaluate("c => wardrobe.show(c, {})", cls)
                await pg.wait_for_function("() => wardrobe.debug().C.sets", timeout=60000)
                pics, wore = [], {}
                for label in ("legend", "legend R"):
                    r = await wear(pg, label)
                    r["at"] = (await pg.evaluate("() => wardrobe.show(wardrobe.debug().C.cls, {})"))["props"]
                    r["tto"] = await pg.evaluate("""() => { const d = wardrobe.debug(), out = {};
                      for (const [k, kind] of [["R", "weapons"], ["L", "weapons"], ["Head", "accessories"], ["Back", "trinkets"]])
                        if (d.C.state[k]) out[k] = !!(d.C.propLists[kind] || []).find(p => p.name === d.C.state[k])?.tto;
                      return out; }""")
                    await pg.wait_for_timeout(800)
                    pics.append(Image.open(io.BytesIO(await pg.locator("canvas").first.screenshot())).convert("RGB"))
                    wore[label] = r
                rs, st = wore["legend R"]["set"], wore["legend R"]["st"]
                has_ed = await pg.evaluate("() => !!wardrobe.debug().C.outfits.find(o => o.name === 'legend')?.editions?.R")
                pieces_ok = all(st[k] == rs[k] for k in ("R", "L", "Head", "Back") if rs.get(k))
                diff = float(np.abs(np.asarray(pics[0], float) - np.asarray(pics[1], float)).mean())
                at0, at1 = wore["legend"]["at"], wore["legend R"]["at"]
                same_place = {k: at0.get(k) == at1.get(k) for k in at1 if k in at0}
                no_plain = all(re.match(r"^legend.*[a-z0-9]R(_[LR])?$", st[k]) for k in ("R", "L", "Head", "Back") if st.get(k))                     and not (cls in ("mole", "penguin", "rabbit") and st.get("Back"))   # their R trinket looks plain: out of the set
                tile = await pg.evaluate("""async () => { const d = wardrobe.debug(), i = d.C.sets.findIndex(s => s.outfit === 'legend' && s.v === 'R');
                  await d.openPicker('set'); const b = document.querySelector(`#pkBody .pk-item[data-s='${i}']`);
                  const r = !!b?.querySelector('img[alt=TTO]'); document.querySelector('#pkClose')?.click(); return r; }""")
                check(tile, f"{cls:9} the 70ดด set tile carries TTO's logo")
                icons = await pg.evaluate(ICONS)
                check(all(i.endswith("61.webp") for i in icons["plain"]) and all(i.endswith("62.webp") for i in icons["red"])
                      and len(icons["plain"]) >= 3 and len(icons["red"]) >= 3,
                      f"{cls:9} star icons: legend {sorted({i.rsplit('/', 1)[1] for i in icons['plain']})}, "
                      f"legend R {sorted({i.rsplit('/', 1)[1] for i in icons['red']})}")
                check(all(same_place.values()) and no_plain,
                      f"{cls:9} legend R pieces placed as the plain ones ({', '.join(f'{k} {at1[k]}' for k in at1)}), "
                      f"every piece a red-star one (no plain one in the set){'' if st.get('Back') else ', no trinket'}")
                check(pieces_ok and st["outfit"] == "legend" and st["edition"] == ("R" if has_ed else "") and diff > 2
                      and (has_ed or cls == "bat"),
                      f"{cls:9} legend R: edition {st['edition'] or '-'}, pieces {[st[k] for k in ('R', 'L', 'Head', 'Back') if rs.get(k)]}, "
                      f"stage differs by {diff:.1f}")
                shots.append((cls, pics))
                if has_ed:
                    await pg.evaluate("() => wardrobe.debug().openPicker('outfit')")
                    tile = pg.locator('#pkBody .pk-item[data-o="legend"][data-e="R"]')
                    plain = pg.locator('#pkBody .pk-item[data-o="legend"][data-e=""]')
                    check(await tile.count() == 1 and await tile.locator(".tto-mark").count() == 1
                          and await plain.locator(".tto-mark").count() == 0, f"{cls:9} legend R tile marked TTO, plain legend not")
                    await pg.keyboard.press("Escape")
                    if "--url" in sys.argv and cls == "wolf":   # TTO_LOCK online: preview only while R is worn
                        for label, want_dl in (("legend R", False), ("legend", True)):
                            await wear(pg, label)
                            await pg.evaluate("() => wardrobe.show('wolf', {})"); await pg.wait_for_timeout(600)
                            await pg.mouse.click(*(await pg.evaluate(POINT))); await pg.wait_for_timeout(300)
                            items = set(await pg.evaluate(MENU))
                            check(bool(items) and ({"png", "glb", "up"} <= items) == want_dl and (want_dl or not {"png", "glb", "up"} & items),
                                  f"wolf {label}: menu {sorted(items)}")
                            await pg.keyboard.press("Escape")
            check(not errors, f"page errors: {errors[:3]}")
            await b.close()
    finally:
        if srv:
            srv.terminate()
    w, h = 300, 300
    sheet = Image.new("RGB", (w * 4 + 30, (h + 16) * 6), "white")
    dr = ImageDraw.Draw(sheet)
    for i, (cls, pics) in enumerate(shots):
        x, y = (i % 2) * (w * 2 + 30), (i // 2) * (h + 16)
        dr.text((x, y), cls, fill="black")
        for j, im in enumerate(pics):
            im = im.crop((im.width // 4, 0, im.width * 3 // 4, im.height))   # the hero, not the panels
            im.thumbnail((w, h))
            sheet.paste(im, (x + j * w, y + 14))
    sheet.save(OUT / "sheet.png")
    sys.exit(1 if fails else 0)


asyncio.run(main())

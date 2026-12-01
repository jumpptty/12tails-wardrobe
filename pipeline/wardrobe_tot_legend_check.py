r"""ToT's 70 ดด. (the Legend's red star from ToT, edition T: pipeline/wardrobe_tot_legend_r.py) on the page, per class:
the "legend T" set wears the T outfit edition and only T pieces (ToT's), each placed as its plain piece; the stage
differs from plain legend and from TTO's legend R (mean RGB difference of the renders > 2 of 255); the set tile and the
outfit picker's legend T tile carry ToT's logo, not TTO's (and legend R keeps TTO's); every T icon is the red star (62);
no page error. On a published copy (--url; TTO_LOCK) the outfit's menu offers no download or upload while T is worn.

  uv run --no-project --with playwright==1.65.1 --with pillow --with numpy python -I pipeline/wardrobe_tot_legend_check.py [--url <copy>]

Serves this folder on a free port unless --url names a copy. Renders: checks/tot_legend/sheet.png (plain | TTO R | ToT T).
Exit 1 on a failure.
"""
import asyncio
import io
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "checks" / "tot_legend"
CLASSES = ["bat", "bison", "cat", "chameleon", "mole", "monkey", "panda", "penguin", "rabbit", "sheep", "whale", "wolf"]
SLOTS = ("R", "L", "Head", "Back")
STATE = """label => { const d = wardrobe.debug(), s = d.C.sets.find(x => x.label === label);
  return { set: s, st: { outfit: d.C.state.outfit, edition: d.C.state.edition || "", R: d.C.state.R, L: d.C.state.L, Head: d.C.state.Head, Back: d.C.state.Back } }; }"""
POINT = """() => { const { pieceAt, renderer } = wardrobe.debug(), r = renderer.domElement.getBoundingClientRect(), hits = [];
  for (let y = r.top + r.height * .3; y < r.bottom; y += 8) for (let x = r.left + r.width * .3; x < r.right - r.width * .2; x += 8) { const t = pieceAt(x, y); if (t?.slot === 'outfit') hits.push([x, y]); }
  return hits.length ? hits[Math.floor(hits.length / 2)] : null; }"""
ICONS = """async () => { const d = wardrobe.debug(), url = performance.getEntriesByType('resource').map(e => e.name).find(n => /\\/icons\\.json/.test(n));
  const ic = (await (await fetch(url)).json())[d.C.cls], out = [];
  for (const k of ['accessories', 'weapons', 'trinkets'])
    for (const p of d.C.propLists[k] || []) if (/^legend.*[a-z0-9]T(_[LR])?$/.test(p.name)) {
      const v = ic[k]?.[p.name] || ic[k]?.[p.name.replace(/_[LR]$/, '')]; out.push(p.name + ' ' + (v?.icon || 'none')); }
  out.push('outfit ' + (ic.outfits?.legend?.editions?.T || 'none'));
  return out; }"""
MENU = "() => [...document.querySelectorAll('#pmenu .pm-item')].map(b => b.dataset.a)"
sys.stdout.reconfigure(encoding="utf-8")
fails = []


def check(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


async def wear(pg, label):
    i = await pg.evaluate("l => wardrobe.debug().C.sets.findIndex(x => x.label === l)", label)
    if i < 0:
        return None
    await pg.evaluate("() => wardrobe.debug().openPicker('set')")
    await pg.click(f'#pkBody .pk-item[data-s="{i}"]')
    await pg.wait_for_timeout(1500)
    await pg.keyboard.press("Escape")
    return await pg.evaluate(STATE, label)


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
                for label in ("legend", "legend R", "legend T"):
                    r = await wear(pg, label)
                    if r is None:
                        check(False, f"{cls:9} no '{label}' set")
                        continue
                    r["at"] = (await pg.evaluate("() => wardrobe.show(wardrobe.debug().C.cls, {})"))["props"]
                    r["tot"] = await pg.evaluate("""() => { const d = wardrobe.debug(), out = {};
                      for (const [k, kind] of [["R", "weapons"], ["L", "weapons"], ["Head", "accessories"], ["Back", "trinkets"]])
                        if (d.C.state[k]) out[k] = !!(d.C.propLists[kind] || []).find(p => p.name === d.C.state[k])?.tot;
                      return out; }""")
                    await pg.wait_for_timeout(800)
                    pics.append(Image.open(io.BytesIO(await pg.locator("canvas").first.screenshot())).convert("RGB"))
                    wore[label] = r
                if "legend T" not in wore:
                    continue
                ts, st = wore["legend T"]["set"], wore["legend T"]["st"]
                worn = [st[k] for k in SLOTS if st.get(k)]
                pieces_ok = all(st[k] == ts[k] for k in SLOTS if ts.get(k)) and len(worn) >= 2
                all_t = all(re.match(r"^legend.*[a-z0-9]T(_[LR])?$", n) for n in worn) and all(wore["legend T"]["tot"].values())
                at0, at2 = wore["legend"]["at"], wore["legend T"]["at"]
                same_place = {k: at0.get(k) == at2.get(k) for k in at2 if k in at0}
                d_plain = float(np.abs(np.asarray(pics[0], float) - np.asarray(pics[2], float)).mean())
                d_r = float(np.abs(np.asarray(pics[1], float) - np.asarray(pics[2], float)).mean())
                check(pieces_ok and all_t and st["outfit"] == "legend" and st["edition"] == "T",
                      f"{cls:9} legend T: edition {st['edition'] or '-'}, pieces {worn} (all ToT's)")
                check(all(same_place.values()), f"{cls:9} T pieces placed as the plain ones ({', '.join(f'{k} {at2[k]}' for k in at2)})")
                check(d_plain > 2 and d_r > 2, f"{cls:9} the stage differs from legend by {d_plain:.1f}, from legend R by {d_r:.1f}")
                marks = await pg.evaluate("""async () => { const d = wardrobe.debug(), out = {};
                  await d.openPicker('set');
                  for (const v of ['T', 'R']) { const i = d.C.sets.findIndex(s => s.outfit === 'legend' && s.v === v);
                    const b = document.querySelector(`#pkBody .pk-item[data-s='${i}']`);
                    out[v] = [...(b?.querySelectorAll('img.tto-mark') || [])].map(m => m.alt); }
                  document.querySelector('#pkClose')?.click(); return out; }""")
                check(marks["T"] == ["ToT"] and marks["R"] == ["TTO"], f"{cls:9} set tiles: legend T {marks['T']}, legend R {marks['R']}")
                await pg.evaluate("() => wardrobe.debug().openPicker('outfit')")
                tmark = await pg.locator('#pkBody .pk-item[data-o="legend"][data-e="T"] .tto-mark').evaluate_all("ms => ms.map(m => m.alt)")
                rmark = await pg.locator('#pkBody .pk-item[data-o="legend"][data-e="R"] .tto-mark').evaluate_all("ms => ms.map(m => m.alt)")
                await pg.keyboard.press("Escape")
                check(tmark == ["ToT"] and rmark == ["TTO"], f"{cls:9} outfit tiles: legend T {tmark}, legend R {rmark}")
                icons = await pg.evaluate(ICONS)
                check(all(i.endswith("62.webp") for i in icons) and len(icons) >= 3, f"{cls:9} T icons {[i.rsplit('/', 1)[-1] for i in icons]}")
                shots.append((cls, pics))
                if url and "--url" in sys.argv and cls == "wolf":   # TTO_LOCK online: preview only while T is worn
                    await wear(pg, "legend T")
                    await pg.evaluate("() => wardrobe.show('wolf', {})"); await pg.wait_for_timeout(600)
                    await pg.mouse.click(*(await pg.evaluate(POINT))); await pg.wait_for_timeout(300)
                    items = set(await pg.evaluate(MENU))
                    check(bool(items) and not {"png", "glb", "up"} & items, f"wolf legend T: menu {sorted(items)}")
                    await pg.keyboard.press("Escape")
            check(not errors, f"page errors: {errors[:3]}")
            await b.close()
    finally:
        if srv:
            srv.terminate()
    w, h = 240, 300
    sheet = Image.new("RGB", (w * 6 + 30, (h + 16) * 6), "white")
    dr = ImageDraw.Draw(sheet)
    for i, (cls, pics) in enumerate(shots):
        x, y = (i % 2) * (w * 3 + 30), (i // 2) * (h + 16)
        dr.text((x, y), f"{cls}: plain | TTO R | ToT T", fill="black")
        for j, im in enumerate(pics):
            im = im.crop((im.width * 3 // 10, 0, im.width * 7 // 10, im.height))
            im.thumbnail((w, h))
            sheet.paste(im, (x + j * w, y + 14))
    sheet.save(OUT / "sheet.png")
    sys.exit(1 if fails else 0)


asyncio.run(main())

r"""ToT's student set on a published copy (user 2026-12-01: "please Add ToT student uniform to the live deployment too"): for the Cat
and the Whale the Student set wears from its set tile (outfit, hat, weapon(s)), the outfit's menu has ToT's logo and no download /
upload (preview only, TTO_LOCK), no page error.

  uv run --no-project --with playwright==1.65.1 python -I pipeline/wardrobe_tot_live_check.py <url of a published copy>
"""
import asyncio, sys
from playwright.async_api import async_playwright
URL=sys.argv[1]
POINT = """() => { const { pieceAt, renderer } = wardrobe.debug(), r = renderer.domElement.getBoundingClientRect(), hits = [];
  for (let y = r.top + r.height * .3; y < r.bottom; y += 8) for (let x = r.left + r.width * .3; x < r.right - r.width * .2; x += 8) { const t = pieceAt(x, y); if (t?.slot === 'outfit') hits.push([x, y]); }
  return hits.length ? hits[Math.floor(hits.length / 2)] : null; }"""
async def m():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1366,"height":704}); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_function("() => window.wardrobe && wardrobe.debug().C && wardrobe.debug().C.sets", timeout=120000)
        for c in ["cat","whale"]:
            await pg.evaluate("c => wardrobe.show(c, {})", c); await pg.wait_for_function("() => wardrobe.debug().C.sets")
            await pg.evaluate("() => wardrobe.debug().openPicker('set')"); await pg.wait_for_timeout(500)
            i=await pg.evaluate("() => wardrobe.debug().C.sets.findIndex(s => s.outfit === 'student')")
            await pg.click(f'#pkBody .pk-item[data-s="{i}"]'); await pg.wait_for_timeout(2500); await pg.keyboard.press("Escape")
            st=await pg.evaluate("() => { const s=wardrobe.debug().C.state; return [s.outfit, s.R, s.L, s.Head]; }")
            await pg.evaluate("c => wardrobe.show(c, {})", c); await pg.wait_for_timeout(500)
            await pg.mouse.click(*(await pg.evaluate(POINT))); await pg.wait_for_timeout(300)
            menu=await pg.evaluate("() => [...document.querySelectorAll('#pmenu .pm-item')].map(b => b.dataset.a)")
            head=await pg.evaluate("() => !!document.querySelector('#pmenu img[alt=ToT]')")
            await pg.keyboard.press("Escape")
            print(c, "worn", st, "menu", menu, "ToT logo in menu", head, "OK" if not {"png","glb","up"} & set(menu) and head and st[0]=="student" else "FAIL")
        print("errors", errs); await b.close()
asyncio.run(m())

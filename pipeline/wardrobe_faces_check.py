r"""The face picker per class: 20 TTO faces (23-42) for every class since TTO 2026-11-30 (user 2026-11-30: "each classes
should have a total of 20 TTO exclusive faces"; pipeline/wardrobe_tto_faces.py), each tile's picture loaded, the TTO
ones carrying the TTO mark, and face 42 worn without a page error.

  uv run --no-project --with playwright==1.65.1 python -I pipeline/wardrobe_faces_check.py [--url <a published copy>]

Serves this folder on a free port (never 8771) unless --url names a copy (the dist folder served elsewhere, or the live
site). A screenshot of the Bison's picker goes to checks/faces/. Exit 1 on a failure.
"""
import asyncio
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "checks" / "faces"
CLASSES = ["bat", "bison", "cat", "chameleon", "mole", "monkey", "panda", "penguin", "rabbit", "sheep", "whale", "wolf"]
TILES = """() => [...document.querySelectorAll('[data-f]')].map(b => ({ n: +b.dataset.f, tto: !!b.querySelector('.tto-mark'),
  ok: [...b.querySelectorAll('img:not(.tto-mark)')].every(i => i.complete && i.naturalWidth > 0) }))"""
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
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await (await b.new_context(viewport={"width": 1366, "height": 704})).new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            await pg.goto(url)
            await pg.wait_for_function("() => window.wardrobe && wardrobe.debug().C && wardrobe.debug().C.faces", timeout=120000)
            for cls in CLASSES:
                await pg.evaluate("c => wardrobe.show(c, {})", cls)
                await pg.evaluate("() => wardrobe.debug().openPicker('face')")
                await pg.click('[data-f="42"]')                      # wear the last TTO face from its tile
                await pg.wait_for_function("() => wardrobe.debug().C.state.face === 42", timeout=30000)
                await pg.evaluate("() => document.querySelectorAll('[data-f] img').forEach(i => i.loading = 'eager')")   # tiles load lazily
                await pg.wait_for_function("() => [...document.querySelectorAll('[data-f] img:not(.tto-mark)')].every(i => i.complete)", timeout=60000)
                tiles = await pg.evaluate(TILES)
                tto = sorted(t["n"] for t in tiles if t["n"] >= 23)
                worn = await pg.evaluate("() => wardrobe.debug().C.state.face")
                check(tto == list(range(23, 43)) and all(t["tto"] == (t["n"] >= 23) for t in tiles)
                      and all(t["ok"] for t in tiles) and worn == 42,
                      f"{cls:9} {len(tiles)} faces, TTO {tto[0] if tto else '-'}-{tto[-1] if tto else '-'} ({len(tto)}, "
                      f"{sum(t['tto'] for t in tiles)} marked), {sum(not t['ok'] for t in tiles)} not loaded, worn {worn}")
                if cls == "bison":
                    await pg.screenshot(path=str(OUT / "bison_faces.png"))
                await pg.keyboard.press("Escape")
            check(not errors, f"page errors: {errors[:3]}")
            await b.close()
    finally:
        if srv:
            srv.terminate()
    sys.exit(1 if fails else 0)


asyncio.run(main())

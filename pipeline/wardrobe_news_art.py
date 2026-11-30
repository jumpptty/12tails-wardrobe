r"""Art for the Bible's news pop-ups: one hero wearing one face, rendered by the wardrobe page itself on a transparent
background (2026-11-30; user: "coordinate with 12tails workspace to add a pop-up (TTO exclusive) notifying about the
addition of new faces, use Monkey face 35 as the highlight!").

  uv run --no-project --with playwright==1.65.1 --with pillow python -I pipeline/wardrobe_news_art.py --cls monkey --face 35 --out <dir> [--yaw 15] [--root <the wardrobe folder>]

Serves the wardrobe folder on a free port (read only), shows the class in its idle pose (wardrobe.show), wears the face
from its tile in the face picker, hides every bit of UI and the page's backdrop, and screenshots the canvas at 2x with
no background. Writes <out>/<cls>_face<n>_full.png (the whole hero, cut to its pixels plus a 4 % margin) and
<out>/<cls>_face<n>_head.png (the top HEAD_PART of it: the head and shoulders, square-ish). Exit 1 on a page error.
"""
import argparse
import asyncio
import functools
import http.server
import sys
import threading
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

HEAD_PART = 0.30          # the head crop: this share of the hero's height from the top (12 Tails heroes are big-headed;
                          # the Monkey: hair, face and collar; 0.31+ catches the tip of his raised right hand)


def cut(img, margin=0.04):
    x0, y0, x1, y1 = img.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    m = round(max(x1 - x0, y1 - y0) * margin)
    return img.crop((x0 - m, y0 - m, x1 + m, y1 + m))


async def render(root, cls, face, yaw, out):
    Q = type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    errors = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await (await b.new_context(viewport={"width": 1100, "height": 1100}, device_scale_factor=2)).new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            await pg.goto(f"http://127.0.0.1:{srv.server_port}/wardrobe/")
            await pg.wait_for_function("() => window.wardrobe && wardrobe.debug().C", timeout=120000)
            await pg.evaluate("c => wardrobe.show(c, {})", cls)
            await pg.evaluate("() => wardrobe.debug().openPicker('face')")
            await pg.click(f'[data-f="{face}"]')
            await pg.wait_for_function(f"() => wardrobe.debug().C.state.face === {face}", timeout=30000)
            await pg.keyboard.press("Escape")
            await pg.add_style_tag(content="*{visibility:hidden!important; background:transparent!important; box-shadow:none!important}"
                                           " canvas{visibility:visible!important}")
            await pg.evaluate("([c, y]) => { wardrobe.debug().scene.background = null; return wardrobe.show(c, {}, y); }", [cls, yaw])
            await pg.wait_for_timeout(600)
            raw = out / f"_{cls}_face{face}_raw.png"
            await pg.locator("canvas").first.screenshot(path=str(raw), omit_background=True)
            await b.close()
    finally:
        srv.shutdown()
    full = cut(Image.open(raw).convert("RGBA"))
    raw.unlink()
    full.save(out / f"{cls}_face{face}_full.png", optimize=True)
    w, h = full.size
    cut(full.crop((0, 0, w, round(h * HEAD_PART)))).save(out / f"{cls}_face{face}_head.png", optimize=True)
    return errors, full.size


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cls", required=True)
    ap.add_argument("--face", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--yaw", type=float, default=15)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="the wardrobe folder")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    errors, size = asyncio.run(render(a.root, a.cls, a.face, a.yaw, a.out))
    print(f"{a.cls} face {a.face}: full {size[0]}x{size[1]} -> {a.out}", *(f"pageerror: {e}" for e in errors), sep="\n")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

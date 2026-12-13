"""Test the assembled static guest ZIP with a real service worker on loopback."""

import tempfile, threading, sys
from pathlib import Path
from zipfile import ZipFile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from browser_support import chromium_path
from playwright.sync_api import sync_playwright
from build_web import build

count = 0


def ok(v, name):
    global count
    assert v, name
    count += 1
    print("PASS", name, flush=True)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


with tempfile.TemporaryDirectory() as td:
    path = Path(td)
    if len(sys.argv) > 1:
        bundle = Path(sys.argv[1])
    else:
        bundle = path / "test.zip"
        build(bundle)
    with ZipFile(bundle) as z:
        ok(z.testzip() is None and "index.html" in z.namelist(), "Guest ZIP opens at the site root")
        ok(
            not any(x.endswith((".py", ".sqlite3", ".log")) for x in z.namelist()),
            "No server source, logs or DB",
        )
        z.extractall(path / "guest")
    server = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **kw: Handler(*a, directory=str(path), **kw))
    server.request_queue_size = 128
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(
                executable_path=chromium_path(),
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
            )
            ctx = b.new_context(viewport=dict(width=390, height=844), is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.set_default_timeout(12000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
            url = "http://127.0.0.1:" + str(server.server_port) + "/guest/"
            page.goto(url)
            ok(
                page.evaluate(
                    "!KarmaAccounts.hosted&&KARMA_LOCAL_PREVIEW&&TrojkeDemo.getWallet().credits===10"
                ),
                "Guest configuration and starter credits",
            )
            # Production registers on HTTPS. Loopback is a browser-trusted test origin.
            page.evaluate(
                "async()=>{await navigator.serviceWorker.register('./sw.js');await navigator.serviceWorker.ready}"
            )
            page.wait_for_function("!!navigator.serviceWorker.controller")
            ok(
                page.evaluate("""async()=>{const cache=await caches.open((await caches.keys()).find(k=>k.startsWith('karma-v110-rc2-')));
               const files=[...document.querySelectorAll('script[src],link[rel=stylesheet]')].map(e=>e.src||e.href);
               return (await Promise.all(files.map(p=>cache.match(p)))).every(r=>r?.ok)}"""),
                "Every loaded script and stylesheet cached",
            )
            page.evaluate("KarmaI18n.setLanguage('en');KarmaPlayer.open('tutorial')")
            ok(page.inner_text(".karmaTutorialStart button") == "Start tutorial", "English introduction")
            page.evaluate("KarmaI18n.setLanguage('ru')")
            ok(page.inner_text(".karmaTutorialStart button") == "Начать обучение", "Russian introduction")
            page.click("#kxClose")
            page.evaluate("KarmaI18n.setLanguage('lt');TrojkeDemo.recordOnlineMatch(1,2,'RANKED',true)")
            ok(
                page.evaluate("TrojkeDemo.getProfile().xp===0&&TrojkeDemo.getProfile().stats.matches===0"),
                "Guest Ranked history does not add ordinary XP or matches",
            )
            ctx.set_offline(True)
            page.reload()
            ok(
                page.evaluate(
                    "TrojkeDemo.getProfile().history[0].mode==='ranked' && document.documentElement.lang==='lt'"
                ),
                "Offline reload restores language and Ranked history",
            )
            page.click("#quick")
            page.click("#quickClassic")
            page.click("#quickFree")
            page.wait_for_function("!!TrojkeDemo.getTurnClock()")
            ok(page.locator("#hand .playing").count() == 3, "Offline quick game deals all three hand cards")
            # Swipe the topmost card upwards with a real pointer.
            pos = page.locator("#hand .playing").last.bounding_box()
            x, y = pos["x"] + pos["width"] * 0.60, pos["y"] + pos["height"] * 0.56
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x, y - 131, steps=8)
            page.mouse.up()
            page.wait_for_function("TrojkeDemo.getState().moves===1")
            ok(page.locator(".karmaDragGhost").count() == 0, "Drag plays exactly once and cleans up")
            ok(not errors, "No HTTP or client errors " + str(errors))
            b.close()
    finally:
        server.shutdown()
        server.server_close()
print("ALL PASSED", count)

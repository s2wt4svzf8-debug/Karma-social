"""Two independent Chromium contexts, an isolated SQLite DB and actual HTTP/WS."""

import asyncio
import os
import tempfile
from pathlib import Path
from aiohttp import web
from playwright.async_api import async_playwright
from browser_support import chromium_path

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    KARMA_RANK_DB=str(Path(tmp.name) / "test.sqlite3"),
    KARMA_PUBLIC_URL="",
    KARMA_ALLOWED_ORIGINS="",
    KARMA_REWARD_AD_MODE="off",
    KARMA_OAUTH_PROVIDERS="",
)
import app as server

count = 0


def ok(value, label):
    global count
    assert value, label
    count += 1
    print("PASS", label, flush=True)


async def run():
    runner = web.AppRunner(server.app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    base = "http://127.0.0.1:" + str(site._server.sockets[0].getsockname()[1])
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path=chromium_path(),
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        )
        try:

            async def visit(name=None):
                ctx = await browser.new_context(
                    viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True
                )
                if name:
                    r = await ctx.request.post(
                        base + "/api/accounts/register",
                        data={
                            "email": name + "@example.invalid",
                            "name": name,
                            "password": "TestOnly_483271",
                        },
                    )
                    assert r.ok
                page = await ctx.new_page()
                page.set_default_timeout(8500)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
                await page.goto(base)
                await page.wait_for_function("window.KarmaAccounts?.ready()")
                ok(
                    await page.evaluate("KarmaAccounts.active()") == bool(name),
                    "Correct initial account state",
                )
                return page

            a, b = await asyncio.gather(visit("Asta"), visit("Mantas"))
            await asyncio.gather(a.click("#multiplayer"), b.click("#multiplayer"))
            await a.select_option("#onlineSeats", "2")
            await a.select_option("#onlineTimer", "30")
            await a.click("#onlineCreateRoom")
            await a.wait_for_selector("#onlineRoomCode:visible")
            code = (await a.inner_text("#onlineRoomCode")).strip()
            ok(len(code) == 6 and code in server.ROOMS, "Created private room via UI")
            await b.fill("#onlineJoinCode", code)
            await b.click("[data-online=join]")
            await b.click("#onlineReadyBtn")
            await a.click("#onlineStartBtn")
            await a.wait_for_selector(".karmaDealCard")
            ok(
                await a.is_disabled("#onlinePowerOne") and await b.is_disabled("#onlinePlayBtn"),
                "No play or reveal during opening",
            )
            await a.wait_for_function('!document.querySelector("#onlineClockWrap").hidden')
            ok(
                await a.evaluate("TrojkeOnline.getRoom().players[1].hand===undefined"),
                "Other hand is private",
            )
            await a.click("#onlinePowerOne")
            await a.click('[data-online-target="1"]')
            await a.wait_for_selector("#onlinePowerContent .powerOpponent")
            ok(await a.locator("#onlinePowerContent .playing").count() == 3, "Exact private hand reveal")
            await a.click("[data-online=closePeek]")
            await a.wait_for_function("TrojkeDemo.getWallet().credits===9")
            await a.click("#onlineHand button:last-child")
            await a.click("#onlinePlayBtn")
            await b.wait_for_function("TrojkeOnline.getRoom().moves===1")
            ok(
                await a.evaluate("TrojkeOnline.getRoom().moves===1"),
                "One tap-and-play synchronized on both clients",
            )
            await b.click("#onlineOpenHand")
            await b.evaluate("TrojkeOnline.getSocket().close()")
            await b.wait_for_function("!TrojkeOnline.getRoom()")
            await b.wait_for_function("TrojkeOnline.getRoom()?.phase==='playing'")
            ok(
                not await b.locator("#onlineHandOverlay").evaluate("e=>e.classList.contains('visible')")
                and await b.evaluate("TrojkeOnline.getRoom().moves===1"),
                "Reconnection clears overlay and preserves match",
            )
            await a.set_viewport_size(dict(width=320, height=640))
            await a.wait_for_timeout(300)
            ok(
                await a.evaluate("""()=>{const tray=document.querySelector('#onlineHand'),r=tray.getBoundingClientRect();
                return tray.clientWidth>=100 && tray.scrollWidth<=tray.clientWidth&&[...tray.querySelectorAll('button')].every(c=>{
                const b=c.getBoundingClientRect();return b.left>=r.left-1&&b.right<=r.right+1})}"""),
                "Online hand refits at 320px",
            )
            await b.click("#onlineBack")
            await b.click("#onlineQuitDialog button[value=stay]")
            ok(await b.evaluate("TrojkeOnline.getRoom()?.phase==='playing'"), "Stay does not forfeit")
            # Normal final move, with a known endgame to avoid a randomly long game.
            r = server.ROOMS[code]
            game_id = r["matchId"]
            r.update(turn=0, deck=[], pile=[], moves=21, introUntil=0, lastCards=[])
            r["players"][0].update(hand=[dict(r="K", s="♥", id="K♥")], down=[None] * 3, up=[None] * 3)
            server.clock(r)
            await server.broadcast(r)
            await a.wait_for_function("TrojkeOnline.getRoom().moves===21")
            await a.click("#onlineHand button")
            await a.click("#onlinePlayBtn")
            await b.wait_for_selector("[data-online=rematch]")
            ok(
                await a.evaluate(
                    "TrojkeDemo.getProfile().xp===70 && TrojkeDemo.getProfile().stats.wins===1"
                ),
                "Server records the win and XP",
            )
            await asyncio.gather(a.click("[data-online=rematch]"), b.click("[data-online=rematch]"))
            await b.wait_for_function("TrojkeOnline.getRoom().phase==='playing'")
            ok(
                r["matchId"] != game_id and r["moves"] == 0 and len(r["deck"]) == 34,
                "Two votes begin a clean rematch",
            )
            await b.click("#onlineLeave")
            await b.click("#onlineQuitConfirm")
            await a.wait_for_selector("#onlineEnd:visible")
            await b.wait_for_selector("#menu:visible")
            ok(r["phase"] == "finished" and r["forfeits"] == [1], "Confirmed exit forfeits once")
            await a.click("#onlineEnd [data-online=leave]")
            await a.wait_for_selector("#menu:visible")
            await a.wait_for_timeout(180)
            ok(code not in server.ROOMS, "Room released after both leave")
            await b.wait_for_function("TrojkeDemo.getProfile().stats.forfeits===1")
            ok(
                await b.evaluate("TrojkeDemo.getProfile().xp===50"),
                "Exiting client reloads its loss and gets no extra XP",
            )
            lifetime_xp = await a.evaluate("TrojkeDemo.getProfile().xp")
            for page in (a, b):
                await page.click("#multiplayer")
                await page.click("#onlineRankedMode")
                await page.select_option("#rankedPlayerCount", "2")
                await page.click("#rankedFindMatch")
            await a.wait_for_function("TrojkeOnline.getRoom()?.phase==='playing'")
            await b.wait_for_function("TrojkeOnline.getRoom()?.phase==='playing'")
            ok(
                await a.evaluate("TrojkeOnline.getRoom().rules.ranked")
                and await a.evaluate("TrojkeOnline.getRoom().code")
                == await b.evaluate("TrojkeOnline.getRoom().code"),
                "Both players matched in the same Ranked room",
            )
            await b.wait_for_function('!document.querySelector("#onlineClockWrap").hidden')
            ok(
                await a.is_disabled("#onlinePowerOne") and await b.is_disabled("#onlinePowerAll"),
                "Ranked powers remain disabled after dealing",
            )
            await b.click("#onlineBack")
            await b.click("#onlineQuitConfirm")
            await a.wait_for_selector("#onlineEnd:visible")
            ok(
                await a.evaluate("TrojkeOnline.getRoom().rankSelf.delta===22")
                and await a.evaluate("TrojkeDemo.getProfile().xp") == lifetime_xp,
                "Ranked awards RP with no ordinary XP",
            )
            await a.click("#onlineEnd [data-online=leave]")
            await a.wait_for_selector("#menu:visible")
            await a.evaluate("KarmaCompetitive.profile(KarmaAccounts.get().id)")
            await a.wait_for_selector(".kcTags span")
            ok("Pirmoji pergalė" in await a.inner_text(".kcTags"), "Public profile shows achievement names")
            await a.click("#kcClose")
            await a.click("#quick")
            await a.click("#quickStake")
            await a.fill("#customStake", "50000")
            ok(await a.is_disabled("#stakeStart"), "Custom amount above balance disabled")
            await a.fill("#customStake", "1")
            ok(await a.is_disabled("#stakeStart"), "Amount below minimum disabled")
            await a.fill("#customStake", "475")
            ok(await a.is_enabled("#stakeStart"), "Affordable amount allowed")
            await a.click("#stakeStart")
            await a.wait_for_function("TrojkeOnline.getRoom()?.rules?.stake===475")
            ok(await a.evaluate("TrojkeDemo.getWallet().bank===24525"), "Exact amount reserved by server")
            await a.click("#onlineBack")
            await a.click("#onlineQuitConfirm")
            await a.wait_for_selector("#menu:visible")
            # Verify guest settings and special group counting in the real client.
            g = await visit()
            await g.click("#settings")
            await g.select_option("#playersN", "4")
            await g.uncheck("#animN")
            await g.uncheck("#refillN")
            await g.click("#saveSettings")
            await g.reload()
            await g.wait_for_function("KarmaAccounts.ready()")
            ok(
                await g.evaluate(
                    "TrojkeDemo.settings.players===4&&!TrojkeDemo.settings.animations&&!TrojkeDemo.settings.refill"
                ),
                "Game settings survive reload",
            )
            await g.click("#quick")
            await g.click("#quickFree")
            ok(
                await g.evaluate("TrojkeDemo.getState().players.length===4 && !!TrojkeDemo.getTurnClock()"),
                "Settings used for next guest match",
            )
            await g.evaluate("""()=>{const d=TrojkeDemo,g=d.getState();g.players[0].hand=['♣','♥','♠'].map(s=>({r:'2',s,id:'2'+s}));
              d.render();d.play(0,'hand',null,g.players[0].hand.map(c=>c.id))}""")
            ok(
                await g.evaluate(
                    "TrojkeDemo.getDaily().progress.special===3&&TrojkeDemo.getState().profileRound.special2===3"
                ),
                "Three special cards count three times",
            )
            ok(not errors, "No JavaScript or HTTP errors " + str(errors))
        finally:
            await browser.close()
            await runner.cleanup()
            tmp.cleanup()
    print("ALL PASSED", count)


if __name__ == "__main__":
    asyncio.run(run())

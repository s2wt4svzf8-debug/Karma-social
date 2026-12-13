"""Public room transitions, timeouts, peek billing and rematches."""

import asyncio
from aiohttp import web, ClientSession
from test_karma import a, read_type

count = 0


def ok(v, name):
    global count
    assert v, name
    count += 1
    print("PASS", name, flush=True)


async def main():
    runner = web.AppRunner(a.app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    url = "http://127.0.0.1:" + str(site._server.sockets[0].getsockname()[1]) + "/ws"
    try:
        async with ClientSession() as session:
            w, x, y = [await session.ws_connect(url) for _ in range(3)]
            await w.send_json(dict(op="create", max=3, timer=20, credits=10, refill=True))
            code = (await read_type(w, "session"))["code"]
            room = a.ROOMS[code]
            tokens = []
            for client in (x, y):
                await client.send_json(dict(op="join", code=code, credits=10))
                tokens.append((await read_type(client, "session"))["token"])
                await client.send_json(dict(op="ready", value=True))
                while not (s := await read_type(client, "state"))["players"][s["you"]]["ready"]:
                    pass
            await w.send_json(dict(op="start"))
            while (await read_type(w, "state"))["phase"] != "playing":
                pass
            peek = dict(op="peek", kind="one", target=1, requestId="view_1", matchId=room["matchId"])
            await w.send_json(peek)
            ok(
                (await read_type(w, "error"))["op"] == "peek" and room["players"][0]["credits"] == 10,
                "Opening reveal blocked with no charge",
            )
            room["introUntil"] = a.now() - 1
            await w.send_json(peek)
            ok((await read_type(w, "peek_result"))["credits"] == 9, "First reveal charged once")
            await w.send_json(peek)
            await read_type(w, "error")
            ok(room["players"][0]["credits"] == 9, "Duplicate request does not charge twice")
            room["endAt"] = a.now() + 7
            deadline = room["endAt"]
            await y.send_json(dict(op="leave"))
            await read_type(y, "left")
            ok(
                room["turn"] == 0 and room["endAt"] == deadline and room["phase"] == "playing",
                "Another player leaving cannot reset current deadline",
            )
            await y.send_json(dict(op="join", code=code, token=tokens[-1]))
            ok((await read_type(y, "error"))["op"] == "join", "Explicit leave ends the old session")
            room["created"] = a.now() - a.DISCONNECTED_ROOM_TTL - 10
            await w.close()
            await x.close()
            for _ in range(50):
                if not any(p["ws"] is not None for p in room["players"]):
                    break
                await asyncio.sleep(0.02)
            await a.tick_room(room, a.now())
            ok(
                code in a.ROOMS and room["phase"] == "playing",
                "A long game can recover after a simultaneous disconnect",
            )
            rejoin = await session.ws_connect(url)
            await rejoin.send_json(dict(op="join", code=code, token=tokens[0]))
            await read_type(rejoin, "session")
            ok(
                (await read_type(rejoin, "state"))["you"] == 1 and "emptySince" not in room,
                "Fresh socket restores original seat",
            )
            room["players"][0]["disconnectedAt"] = a.now() - a.RECONNECT_GRACE_SECONDS - 1
            await a.tick_room(room, a.now())
            ok(
                room["phase"] == "finished" and room["order"] == [1, 0, 2],
                "Expired reconnect puts forfeits in the right order",
            )
            await rejoin.send_json(dict(op="restart"))
            while (s := await read_type(rejoin, "state"))["phase"] != "lobby":
                pass
            ok(
                len(s["players"]) == 1 and s["players"][0]["host"] and s["players"][0]["ready"],
                "Connected host can return to lobby",
            )
            ok(
                not s["matchId"]
                and not s["pile"]
                and not s["order"]
                and not s["players"][0]["hand"]
                and s["players"][0]["up"] == []
                and s["deckCount"] == s["moves"] == 0,
                "Fresh lobby has no stale match or cards",
            )
            await rejoin.close()
            await y.close()
            first, second = [await session.ws_connect(url) for _ in range(2)]
            await first.send_json(dict(op="create", max=2, timer=10))
            c = (await read_type(first, "session"))["code"]
            await second.send_json(dict(op="join", code=c))
            await read_type(second, "session")
            await read_type(second, "state")
            await first.send_json(dict(op="leave"))
            await read_type(first, "left")
            new_host = (await read_type(second, "state"))["players"][0]
            ok(
                new_host["host"] and new_host["ready"],
                "An unready guest promoted to host is ready automatically",
            )
            await second.close()
            await first.close()
    finally:
        await runner.cleanup()
    print("ALL PASSED", count)


if __name__ == "__main__":
    asyncio.run(main())

"""Database query budgets and reconnect tests. Local SQLite only."""
import asyncio
import json
import os
import re
from pathlib import Path
import secrets
import tempfile
import time

from aiohttp import ClientSession, WSMsgType, web

tmp = tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE="sqlite", KARMA_RANK_DB=tmp.name+"/qa.sqlite3",
                  KARMA_REQUIRE_CLOUD="", KARMA_PUBLIC_URL="", KARMA_ALLOWED_ORIGINS="")
import app
import accounts as ac
import competitive
import seasons
import social


def query_budget(uid):
    db = ac.DB
    with db:
        for i in range(1, 101):
            other = f'{i:024x}'
            db.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,0,0)",
                       (other, json.dumps(ac.fresh("QA"+str(i)))))
            db.execute("INSERT INTO karma_friends VALUES(?,?,?,1)", (other,uid,uid))
            db.execute("INSERT INTO rank_players VALUES(?,?,10,5)", (ac.rank_id(other),800+i))
            db.execute("INSERT INTO karma_season_rank VALUES(?,?,?,6,3)",
                       (seasons.current(),ac.rank_id(other),500+i))
    statements = []
    db.set_trace_callback(statements.append)
    try:
        friends = social.snapshot(uid)
        assert len(friends["friends"]) == 100 and not friends["gift"]["claimed"]
        assert len(statements) <= 3
        assert {p["rp"] for p in friends["friends"]} == set(range(801,901))
        for read, limit, rp in [(competitive.leaderboard,4,850),(seasons.board,6,550)]:
            statements.clear()
            result = read(f'{50:024x}')
            assert len(statements) <= limit, (read, len(statements))
            assert len(result["items"]) == 100 and result["me"]["position"] == 51
            assert result["items"][50] == result["me"] and result["me"]["rp"] == rp
            assert "email" not in str(result) and "wallet" not in str(result)
        print("PASS 100 friends, lifetime and season tables, query budgets 3/4/6")
    finally:
        db.set_trace_callback(None)


def reaction_catalog():
    public = Path("public")
    keys = set(re.findall(r'data-reaction="(\w+)"', (public/"index.html").read_text()))
    labels = json.loads(re.search(r"const reactions = Object.freeze\((.+)\);", (public/"social.js").read_text())[1])
    assert len(keys) == 25 and keys == set(labels) == set(social.REACTIONS)
    assert all((public/"assets"/"emotes"/(key+".webp")).is_file() for key in keys)
    print("PASS 25 online reactions have buttons, art, metadata and server support")


async def main():
    reaction_catalog()
    runner = web.AppRunner(app.app)
    await runner.setup()
    try:
        site = web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        url = "http://127.0.0.1:%s/ws" % site._server.sockets[0].getsockname()[1]
        db = ac.DB
        uid = "f"*24
        token = secrets.token_urlsafe(32)
        with db:
            db.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,25000,0)",
                       (uid,json.dumps(ac.fresh("SessionQA"))))
            db.execute("INSERT INTO karma_sessions VALUES(?,?,?)",(ac.digest(token),uid,int(time.time())+600))
        query_budget(uid)
        async with ClientSession(headers={"Cookie":ac.COOKIE+"="+token}) as client:
            async with client.ws_connect(url) as old:
                await old.send_json(dict(op="solo",variant="classic",max=3,refill=True))
                session = await old.receive_json()
                game = await old.receive_json()
                room = app.ROOMS[session["code"]]
                async with client.ws_connect(url) as new:
                    await new.send_json(dict(op="join",code=session["code"],token=session["token"]))
                    assert (await new.receive_json())["type"] == "session"
                    assert (await new.receive_json())["matchId"] == game["matchId"]
                    frame = await old.receive()
                    assert frame.type == WSMsgType.CLOSE and frame.data == 4001, frame
                    await new.send_json(dict(op="sync_state"))
                    await new.send_json(dict(op="sync_state",syncId=17))
                    assert (await new.receive_json())["moves"] == 0
                    state = await new.receive_json()
                    assert state["syncId"] == 17 and state["moves"] == 0
                    assert not room["players"][0].get("disconnectedAt")
                    print("PASS socket replacement and consecutive foreground + move recovery")
                    room.update(introUntil=0,endAt=app.now()+60)
                    move = dict(op="move",kind="play",zone="hand",expectedMoves=0,
                                matchId=game["matchId"],ids=[state["players"][0]["hand"][0]["id"]])
                    statements = []
                    db.set_trace_callback(statements.append)
                    await new.send_json(move)
                    update = await new.receive_json()
                    db.set_trace_callback(None)
                    assert update["moves"] == 1 and len(statements) == 1
                    assert update["players"][0]["credits"] == 0
                    assert all("hand" not in p for p in update["players"][1:])
                    await new.send_json(move)
                    assert (await new.receive_json())["type"] == "error"
                    assert (await new.receive_json())["moves"] == 1
                    with db:
                        db.execute("DELETE FROM karma_sessions WHERE user_id=?", (uid,))
                    await new.send_json({**move,"expectedMoves":1})
                    frame = await new.receive()
                    assert frame.type == WSMsgType.CLOSE and frame.data == 1008 and room["moves"] == 1
                    print("PASS one lookup per ordinary solo move, zero credits, duplicate and logout")
    finally:
        await runner.cleanup()


asyncio.run(asyncio.wait_for(main(), 15))

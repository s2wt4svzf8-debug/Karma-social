"""Regression checks against the assembled release. No external accounts."""
import os
import tempfile
from pathlib import Path
import asyncio
from unittest.mock import patch
from aiohttp import web, ClientSession, CookieJar

tmp = tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE="sqlite", KARMA_RANK_DB=str(Path(tmp.name)/"test.sqlite3"),
                  KARMA_REQUIRE_CLOUD="", KARMA_PUBLIC_URL="", KARMA_ALLOWED_ORIGINS="")
import app as a
import accounts as ac
from karma_db import WriterBusy

def card(r):
    return {"r":r,"s":"♣","id":r+"♣"}

def match(variant, layout, n, difficulty=1):
    rules = dict(max=n,variant=variant,layout=layout,difficulty=difficulty,timer=10,
                 refill=layout!="express",equal=True,solo=False)
    if variant == "chaos":
        rules["chaos"]=["switch","shuffle","reverse","freeze"]
    room=dict(code="TEST42",phase="lobby",rules=rules,players=[
        dict(name="QA"+str(i),avatar="🃏",ws=None,token=str(i),bot=True,host=i==0)
        for i in range(n)])
    a.deal(room)
    return room

def static_checks():
    r=match("duo","duo",4)
    r["players"][1]["out"]=True
    r["pile"]=[card("8"),card("9")]
    c2,c3,c4=map(card,["2","3","4"])
    assert a.mode_choice(r,0,[c2,c3],c3)==c2
    r["players"][1]["out"]=False
    assert a.mode_choice(r,0,[c2,c3],c2)==c3
    r=match("adventure","classic",2,3)
    r["pile"]=[card("4")]*4
    assert a.mode_choice(r,0,[c3,c4],c4)==c3
    r["rules"]["difficulty"]=1
    assert a.mode_choice(r,0,[c3,c4],c4)==c4
    print("PASS Duo teammate and opponent decisions, Adventure difficulty")
    r=match("chaos","chaos",3)
    a.apply_chaos(r,0,"5")
    assert a.public_view(r,0)["chaosUsed"]==["switch"]
    assert a.public_view(r,1)["chaosUsed"]==[]
    a.deal(r)
    assert a.public_view(r,0)["chaosUsed"]==[]
    print("PASS Chaos effects are seat-specific and reset on rematch")
    assert a.VERSION=="1.4.2"
    assert "adsbygoogle.js" not in Path("public/index.html").read_text()
    assert "google-adsense-account" in Path("public/index.html").read_text()
    assert "pub-4055430116277748" in Path("public/ads.txt").read_text()
    print("PASS version and AdSense verification preserved")

async def next_packet(ws,kind):
    async with asyncio.timeout(6):
        while True:
            p=await ws.receive_json()
            if p["type"]==kind:return p
            assert p["type"]!="error",p

async def run():
    original=a.init_rank_db
    def acquire():
        if not acquire.released:
            raise WriterBusy("QA")
        original()
    acquire.released=False
    runner=web.AppRunner(a.app)
    with patch.object(a,"init_rank_db",acquire),patch.dict(os.environ,RENDER="true",KARMA_STORAGE="postgresql"):
        await runner.setup()
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        base="http://127.0.0.1:"+str(site._server.sockets[0].getsockname()[1])
        try:
            async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as c:
                assert (await c.get(base+"/health")).status==503
                assert (await c.post(base+"/api/accounts/me",json={})).status==503
                os.environ["KARMA_STORAGE"]="sqlite"
                acquire.released=True
                await asyncio.wait_for(a.app["writer_wait"],6)
                assert (await c.get(base+"/health")).status==200
                print("PASS exclusive writer transition blocks mutations and resumes")
                u=await c.post(base+"/api/accounts/register",json=dict(email="qa142@example.invalid",name="QA142",password="Temporary-Test142!"))
                assert u.status==200,await u.text()
                uid=(await u.json())["account"]["id"]
                async with c.ws_connect(base+"/ws") as w:
                    await w.send_json(dict(op="solo",variant="chaos",chaos=["shuffle"],max=3,stake=50,refill=True,equal=True))
                    ss=await next_packet(w,"session")
                    s=await next_packet(w,"state")
                    assert s["accountState"]["wallet"]==dict(bank=24950,credits=10)
                    room=a.ROOMS[ss["code"]]
                    room["introUntil"]=0
                    room["endAt"]=a.now()+60
                    await w.send_json(dict(op="peek",target=1,kind="one",requestId="qa1",matchId=s["matchId"]))
                    assert (await next_packet(w,"peek_result"))["credits"]==9
                    assert (await next_packet(w,"state"))["accountState"]["wallet"]["credits"]==9
                    await w.send_json(dict(op="peek",target=1,kind="one",requestId="qa1",matchId=s["matchId"]))
                    await next_packet(w,"error")
                    assert ac.user(uid)["wallet"]["credits"]==9
                    hand=s["players"][0]["hand"]
                    first=next((x for x in hand if x["r"] not in ("2","3","10")),hand[0])
                    await w.send_json(dict(op="move",kind="play",zone="hand",ids=[first["id"]],matchId=s["matchId"],expectedMoves=0))
                    compact=await next_packet(w,"state")
                    assert compact["moves"]==1 and compact["accountState"] is None
                    assert compact["players"][0]["credits"]==9 and "hand" not in compact["players"][1]
                    room["endAt"]=a.now()+60
                    print("PASS stake reservation, peek, duplicate request and compact state")
                async with c.ws_connect(base+"/ws") as w:
                    await w.send_json(dict(op="join",code=ss["code"],token=ss["token"]))
                    s=await next_packet(w,"state")
                    assert s["accountState"]["wallet"]==dict(bank=24950,credits=9)
                    await w.send_json(dict(op="leave"))
                    await next_packet(w,"left")
                    assert ac.user(uid)["wallet"]==dict(bank=24950,credits=9)
                    assert ac.user(uid)["profile"]["modeStats"]["chaos"]["matches"]==1
                    print("PASS reconnect refreshes account, one settlement after leave")
        finally:
            await runner.cleanup()

if __name__=="__main__":
    static_checks()
    asyncio.run(run())

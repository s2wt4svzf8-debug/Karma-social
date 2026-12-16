"""Two independent HTTP clients and real WebSockets on restricted local PostgreSQL."""
import asyncio, json, os, secrets
from pathlib import Path
from psycopg import connect,sql
from psycopg.conninfo import conninfo_to_dict,make_conninfo
from aiohttp import web, ClientSession, CookieJar
import karma_db
dsn=os.environ["KARMA_TEST_DATABASE_URL"]
cfg=conninfo_to_dict(dsn)
if cfg.get("host") not in ("localhost","127.0.0.1","::1") or cfg.get("dbname")!="karma_test":
    raise RuntimeError("Requires local disposable karma_test DB")
suffix=secrets.token_hex(6);schema="karma_test_"+suffix;role="karma_qa_"+suffix;password=secrets.token_urlsafe(24)
rt=make_conninfo(dsn,user=role,password=password)
os.environ["KARMA_STORAGE"]="postgresql"
os.environ["KARMA_PUBLIC_URL"]=""
os.environ["KARMA_REWARD_AD_MODE"]="house"
os.environ.pop("KARMA_ADMIN_IDS",None)
import app as a, accounts as ac
from test_karma import read_type

async def run():
    karma_db.connect_cloud=lambda:karma_db.PostgresDB(rt,schema,local_test=True)
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,"127.0.0.1",0);await site.start()
    base="http://127.0.0.1:"+str(site._server.sockets[0].getsockname()[1])
    try:
        async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as x,ClientSession(cookie_jar=CookieJar(unsafe=True)) as y,ClientSession(cookie_jar=CookieJar(unsafe=True)) as z:
            async def req(c,route,data={},status=200):
                async with c.post(base+"/api/accounts/"+route,json=data) as r:
                    assert r.status==status,(route,r.status,await r.text());return await r.json()
            creds=[dict(email="qa1@example.invalid",name="QA One",password="CloudTestPass123!"),dict(email="qa2@example.invalid",name="QA Two",password="CloudTestPass123!")]
            u1=(await req(x,"register",creds[0]))["account"];u2=(await req(y,"register",creds[1]))["account"]
            assert u1["id"]!=u2["id"] and u1["wallet"]==u2["wallet"]==dict(bank=25000,credits=10)
            assert (await req(z,"login",creds[0]))["account"]["id"]==u1["id"]
            await req(y,"change",{"op":"case_admin_open","id":"royal"},403)
            await req(z,"change",{"op":"wallet","bank":999999},400)
            os.environ["KARMA_ADMIN_IDS"]=u2["id"]
            assert "admin" not in (await req(y,"me"))
            await req(y,"owner-setup",{"code":"test"},403)
            await req(y,"admin-grant",{"bank":1},403)
            with a.RANK_DB:
                a.RANK_DB.execute("INSERT INTO karma_owner VALUES(1,?)",(u1["id"],))
            assert (await req(x,"me"))["admin"]
            assert "admin" not in (await req(y,"me"))
            assert "ownerSetup" not in (await req(y,"me"))
            assert "privateActions" not in (await req(y,"me"))
            assert "adminItems" not in (await req(y,"me"))
            assert "privateActions" not in (await req(z,"me")) or (await req(z,"me"))["account"]["id"]==u1["id"]
            assert 'id="kaAdminGrant"' in (await req(x,"me"))["privateActions"]
            async with y.get(base+"/") as response:
                assert response.status==200
                html=await response.text()
                assert 'id="kaAdminPanel"' not in html and 'id="kaOwnerSetup"' not in html
                assert '<meta name="google-adsense-account" content="ca-pub-4055430116277748">' in html.split("</head>",1)[0]
                assert 'pagead2.googlesyndication.com/pagead/js/adsbygoogle.js' not in html
                print("PASS AdSense ownership metadata without automatic ad scripts")
                settings=Path('public/game.js').read_text()
                assert 'href="/privacy"' in settings and 'href="/about"' in settings
            async with z.get(base+"/ads.txt") as response:
                assert response.status==200 and response.content_type=="text/plain"
                assert (await response.text())=="google.com, pub-4055430116277748, DIRECT, f08c47fec0942fa0\n"
            for path in ("about","rules","privacy","terms","support","privacy-settings","robots.txt","sitemap.xml","information.css"):
                async with z.get(base+"/"+path) as response:
                    assert response.status==200,(path,response.status)
                    body=await response.text()
                    assert body and 'kaAdminPanel' not in body and 'adsbygoogle.js' not in body
                    if path in ("about","rules","privacy","terms","support","privacy-settings"):
                        assert 'lang="en"' in body and 'lang="lt"' in body and 'href="/"' in body
            print("PASS public information routes, exact ads.txt, no live advertising or owner controls")
            async with y.get(base+"/owner-panel.html") as response:
                assert response.status==404
            print("PASS private owner markup only in authenticated owner response; public page has no admin controls")
            external="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
            assert ac.link_google_identity(u1["id"],external)
            assert not ac.link_google_identity(u2["id"],external)
            assert ac.user(u1["id"])["method"]=="email" and ac.user(u1["id"])["linkedGoogle"]
            assert ac.user(u1["id"])["wallet"]==dict(bank=25000,credits=10)
            print("PASS exclusive owner, no owner activation, Google linking preserves ID and rejects conflict")
            got=(await req(x,"admin-grant",{"bank":1000,"credits":3}))["account"]
            assert got["wallet"]==dict(bank=26000,credits=13)
            loot=(await req(x,"change",{"op":"case_admin_open","id":"royal"}))["caseReward"]
            assert loot["id"] in (await req(z,"me"))["account"]["profile"]["purchasedSkins"]
            assert (await req(y,"me"))["account"]["wallet"]==u2["wallet"]
            async with x.ws_connect(base+"/ws") as wa,y.ws_connect(base+"/ws") as wb:
                await wa.send_json(dict(op="create",variant="express",max=2,timer=10,refill=True,equal=True))
                ss=await read_type(wa,"session");await read_type(wa,"state")
                await wb.send_json(dict(op="join",code=ss["code"]));await read_type(wb,"session");await read_type(wb,"state");await read_type(wa,"state")
                await wb.send_json(dict(op="ready",value=True));await read_type(wa,"state");await read_type(wb,"state")
                await wa.send_json(dict(op="start"))
                p1=await read_type(wa,"state");p2=await read_type(wb,"state")
                assert p1["phase"]==p2["phase"]=="playing" and p1["rules"]["variant"]=="express" and p1["matchId"]==p2["matchId"]
                # No hidden cards for the other seat; network boundary rejects missing/stale IDs and forged moves.
                assert "hand" not in p1["players"][1] and "hand" not in p2["players"][0]
                room=a.ROOMS[ss["code"]]
                room["introUntil"]=0
                turn=room["turn"]
                actor,other=(wa,wb) if turn==0 else (wb,wa)
                before=room["moves"]
                await actor.send_json(dict(op="move",kind="take"))
                await read_type(actor,"error")
                await actor.send_json(dict(op="move",kind="play",zone="hand",ids=["FAKE"],matchId=room["matchId"],expectedMoves=before))
                await read_type(actor,"error")
                await other.send_json(dict(op="move",kind="take",matchId=room["matchId"],expectedMoves=before))
                await read_type(other,"error")
                await actor.send_json(dict(op="move",kind="take",matchId=room["matchId"],expectedMoves=before+1))
                await read_type(actor,"error")
                await actor.send_json(dict(op="peek",kind="one",target=1-turn,matchId=room["matchId"]))
                await read_type(actor,"error")
                assert room["moves"]==before
                print("PASS network anti-cheat: hidden hands, mandatory match and move IDs, forged card, wrong turn, missing peek request ID")
                # Controlled settlement fixture, not a played match; verify real server persistence.
                room=a.ROOMS[ss["code"]];room["phase"]="finished";room["order"]=[0,1]
                await a.broadcast(room)
                assert (await read_type(wa,"state"))["phase"]=="finished"
                assert (await read_type(wb,"state"))["phase"]=="finished"
                await wa.send_json(dict(op="leave"));await read_type(wa,"left")
                await wb.send_json(dict(op="leave"));await read_type(wb,"left")
            assert (await req(x,"me"))["account"]["profile"]["xp"]==70
            assert (await req(y,"me"))["account"]["profile"]["xp"]==50
            # Reopen the real database connection and verify same session and saved data.
            a.RANK_DB.close();a.RANK_DB=karma_db.PostgresDB(rt,schema,local_test=True)
            ac.init(a.RANK_DB)
            import social,competitive,seasons,rewards
            social.init(a.RANK_DB,a.ROOMS,a.RANK_QUEUE);competitive.init(a.RANK_DB);seasons.init(a.RANK_DB);rewards.init(a.RANK_DB,a.ROOMS,a.RANK_QUEUE)
            p=(await req(z,"me"))["account"]
            assert p["id"]==u1["id"] and p["wallet"]==dict(bank=26000,credits=13) and p["profile"]["xp"]==70 and loot["id"] in p["profile"]["purchasedSkins"]
            # Verify real password changes retain the same owner/account and revoke other cookies.
            await req(y,"password-change",{"current_password":"WrongPassword123!","new_password":"NewPassword123456!"},401)
            await req(x,"password-change",{"current_password":creds[0]["password"],"new_password":"NewPassword123456!"})
            assert (await req(z,"me"))["account"] is None
            assert (await req(x,"me"))["account"]["wallet"]==dict(bank=26000,credits=13)
            await req(z,"login",creds[0],401)
            changed={**creds[0],"password":"NewPassword123456!"}
            assert (await req(z,"login",changed))["account"]["id"]==u1["id"]
            await req(x,"logout-others")
            assert (await req(z,"me"))["account"] is None
            assert (await req(x,"me"))["account"]["id"]==u1["id"]
            assert (await req(y,"me"))["account"]["id"]==u2["id"]
            await req(z,"password-change",{"current_password":"NewPassword123456!","new_password":"AnotherPassword123!"},401)
            for _ in range(8):
                await req(z,"login",{"email":"unregistered@example.invalid","password":"WrongPassword123!"},401)
            await req(z,"login",{"email":"unregistered@example.invalid","password":"WrongPassword123!"},429)
            print("PASS password change, session isolation, owner balance preservation, revoked cookies, account login rate limit")
            async def reward(c,data,status=200):
                async with c.post(base+"/api/rewards",json=data) as r:
                    assert r.status==status,(data,r.status,await r.text());return await r.json()
            state=await reward(y,{"op":"state","compact":True})
            assert "account" not in state and not state["state"]["claimed"]
            await reward(y,{"op":"daily"})
            await reward(y,{"op":"daily"},400)
            token=(await reward(y,{"op":"start","kind":"bank"}))["token"]
            await reward(x,{"op":"finish","token":token},400)
            await reward(y,{"op":"finish","token":token},400)
            # Controlled fixture advances the server-owned ad timestamp without waiting.
            with a.RANK_DB:
                a.RANK_DB.execute("UPDATE karma_ad_attempts SET created=created-10 WHERE token=?",(token,))
            await reward(y,{"op":"finish","token":token})
            await reward(y,{"op":"finish","token":token},400)
            assert (await req(y,"me"))["account"]["wallet"]==dict(bank=26000,credits=10)
            print("PASS compact reward state, duplicate daily, cross-account token, early and replayed ad claim")
            import account_mail as mail
            mail.enabled=lambda:True
            os.environ["KARMA_MAIL_FROM"]="KARMA <onboarding@resend.dev>"
            assert mail.recipient_allowed(u1["id"],creds[0]["email"])
            assert not mail.recipient_allowed(u2["id"],creds[1]["email"])
            os.environ["KARMA_MAIL_TEST_EMAIL"]=creds[1]["email"]
            assert mail.recipient_allowed(u2["id"],creds[1]["email"])
            sent=[]
            async def fake_send(email,kind,token):sent.append((email,kind,token))
            mail.send_mail=fake_send
            async def mailreq(c,op,data,status=200):
                async with c.post(base+"/api/accounts/email/"+op,json=data) as r:
                    assert r.status==status,(op,r.status,await r.text());return await r.json()
            # Verify unlinked account; raw token is not stored; other account cannot verify it.
            await mailreq(y,"request",{"purpose":"verify"})
            token=sent[-1][2]
            assert a.RANK_DB.execute("SELECT digest FROM karma_email_tokens WHERE user_id=?",(u2["id"],)).fetchone()[0]==ac.digest(token)
            await mailreq(x,"confirm",{"purpose":"verify","token":token},401)
            await mailreq(y,"confirm",{"purpose":"verify","token":token})
            await mailreq(y,"confirm",{"purpose":"verify","token":token},400)
            assert mail.verified(u2["id"],creds[1]["email"])
            await mailreq(z,"request",{"purpose":"reset","email":"unknown@example.invalid"})
            assert len(sent)==1
            await mailreq(z,"request",{"purpose":"reset","email":creds[1]["email"]})
            token=sent[-1][2]
            await mailreq(z,"confirm",{"purpose":"reset","token":token,"password":"RecoveredPassword123!"})
            assert (await req(y,"me"))["account"] is None
            await mailreq(z,"confirm",{"purpose":"reset","token":token,"password":"AnotherPassword123!"},400)
            await req(y,"login",creds[1],401)
            recovered=(await req(y,"login",{**creds[1],"password":"RecoveredPassword123!"}))["account"]
            assert recovered["id"]==u2["id"] and recovered["wallet"]==dict(bank=26000,credits=10)
            print("PASS email verification/recovery with mocked delivery, hashed token, wrong account, replay, revoked session, preserved wallet")
            async with z.get(base+"/health") as response:
                h=await response.json();assert response.status==200 and h["storage"]=="postgresql"
            print("PASS restricted PostgreSQL runtime: two accounts, session isolation, admin rewards, real online room and authoritative settlement, reopen persistence")
    finally:await runner.cleanup()

with connect(dsn,autocommit=True) as db:
    db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS").format(sql.Identifier(role),sql.Literal(password)))
    db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    try:
        db.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
        for stmt in Path(__file__).with_name("schema.sql").read_text().split(";"):
            if stmt.strip():db.execute(stmt)
        db.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(sql.Identifier(schema),sql.Identifier(role)))
        db.execute(sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {} TO {}").format(sql.Identifier(schema),sql.Identifier(role)))
        db.execute(sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {} TO {}").format(sql.Identifier(schema),sql.Identifier(role)))
        for table in sorted(karma_db.TABLES|{"karma_email_tokens","karma_email_verified"}):
            ident=sql.Identifier(schema,table)
            db.execute(sql.SQL("ALTER TABLE {} ENABLE ROW LEVEL SECURITY").format(ident))
            db.execute(sql.SQL("CREATE POLICY runtime_access ON {} FOR ALL TO {} USING (true) WITH CHECK (true)").format(ident,sql.Identifier(role)))
        asyncio.run(run())
    finally:
        db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        db.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))

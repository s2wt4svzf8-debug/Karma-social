from pathlib import Path
src=Path('release/test_142.py').read_text().replace('a.VERSION=="1.4.2"','a.VERSION=="1.4.6"')
src=src.replace('                uid=(await u.json())["account"]["id"]','''                uid=(await u.json())["account"]["id"]
                async def grant(status=200,**body):
                    response=await c.post(base+"/api/accounts/admin-grant",json=body)
                    assert response.status==status,await response.text()
                    return (await response.json()).get("account")
                await grant(403,skin="wardrobe-on")
                with ac.DB:ac.DB.execute("INSERT INTO karma_owner(slot,user_id) VALUES(1,?)",(uid,))
                data=await (await c.post(base+"/api/accounts/me",json={})).json()
                assert "kaAdminXP" in data["privateActions"] and "kaAdminXP" not in Path("public/index.html").read_text()
                await grant(400,xp=-1)
                await grant(400,xp=True)
                u1=await grant(bank=1500,credits=3,xp=75,skin="wardrobe-on")
                assert u1["wallet"]==dict(bank=26500,credits=13) and u1["profile"]["xp"]==75
                for body in [dict(op="avatar",value="A09"),dict(op="equip",type="frame",value="legacy"),dict(op="equip",type="title",value="joker"),dict(op="case_admin_open",id="classic")]:
                    res=await c.post(base+"/api/accounts/change",json=body)
                    assert res.status==200,await res.text()
                item=next(iter(ac.CAT["case_items"]))
                u2=await grant(skin=item)
                assert item in u2["profile"]["purchasedSkins"]
                u3=await grant(skin="wardrobe-off")
                assert not u3["profile"]["fullWardrobe"] and u3["profile"]["cosmetics"]["frame"]=="classic"
                assert u3["profile"]["stats"]==u1["profile"]["stats"] and u3["profile"]["avatar"]=="🃏"
                with ac.DB:
                    ac.DB.execute("DELETE FROM karma_owner WHERE slot=1")
                    ac.DB.execute("UPDATE karma_users SET bank=?,credits=? WHERE id=?",(25000,10,uid))
                await grant(403,bank=1)
                print("PASS private owner controls, grants, wardrobe, chest, revocation")''')
src=src.replace('                    room["introUntil"]=0','''                    await w.send_json(dict(op="sync_state"))
                    sync=await next_packet(w,"state")
                    assert sync["moves"]==s["moves"] and "hand" not in sync["players"][1]
                    print("PASS sync without replay")
                    room["introUntil"]=0''')
assert 'PASS sync without replay' in src and 'PASS private owner controls' in src
exec(compile(src,"release/test_146.py","exec"))

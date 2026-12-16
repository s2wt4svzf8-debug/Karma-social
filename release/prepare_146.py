"""KARMA 1.4.6 – room sync and private collection controls."""
from pathlib import Path
import shutil, subprocess
def edit(path,old,new,n=1):
    p=Path(path)
    s=p.read_text()
    assert s.count(old)==n,(path,old[:80],s.count(old))
    p.write_text(s.replace(old,new))
app='app.py'
ac='accounts.py'
js='public/accounts.js'
game='public/game.js'
online='public/online.js'
panel='owner-panel.html'

# One read for the room. Keep per-socket authentication on both directions.
edit(app,'def public_view(room, idx):','def public_view(room, idx, balances=None):')
edit(app,'''        row = accounts.DB.execute("SELECT credits FROM karma_users WHERE id=?", (uid,)).fetchone()
        compact = row and row[0] == seat["credits"]''','''        if balances is None:
            row = accounts.DB.execute("SELECT credits FROM karma_users WHERE id=?", (uid,)).fetchone()
            compact = row and row[0] == seat["credits"]
        else:
            compact = balances.get(uid) == seat["credits"]''')
edit(app,'''    for i, p in enumerate(room["players"]):
        if p.get("ws") is not None and not p["ws"].closed:
            view = public_view(room, i)''','''    balances = None
    if room["phase"] == "playing":
        ids = tuple(p["uid"] for p in room["players"] if p.get("uid") and p.get("ws") is not None
                    and not p["ws"].closed and getattr(p["ws"], "karma_synced", None)==(room.get("matchId"),p["uid"]))
        if ids:
            placeholders = ",".join("?" for _ in ids)
            balances = {r[0]:r[1] for r in accounts.DB.execute(
                f"SELECT id,credits FROM karma_users WHERE id IN ({placeholders})", ids).fetchall()}
    for i, p in enumerate(room["players"]):
        if p.get("ws") is not None and not p["ws"].closed:
            view = public_view(room, i, balances)''')
edit(app,'elif op in ("ready", "start", "move",','elif op in ("sync_state", "ready", "start", "move",')
edit(app,'                    if op == "reaction":','''                    if op == "sync_state":
                        if now()-getattr(ws,"karma_sync_at",0) >= 1:
                            ws.karma_sync_at=now()
                            await send(ws,public_view(room,i))
                        continue
                    if op == "reaction":''')
# Never submit the same move twice. Request the current state if the reply is late.
edit(online,'''    t.retry=setTimeout(()=>{
      if(localThrow===t && t.socket===sock && sock?.readyState===WebSocket.OPEN)
        sock.close(4000,'Move confirmation timeout');
    },8500);''','')
edit(online,'    movePending = snapshot;',"""    movePending = snapshot;
    const peer=sock;
    const pending=()=>movePending===snapshot && room?.matchId===snapshot.matchId &&
      room?.moves===snapshot.moves && room.phase==='playing' && peer===sock &&
      peer?.readyState===WebSocket.OPEN;
    snapshot.sync=setTimeout(()=>{
      if(!pending())return;
      $('onlineStatusLabel').textContent='Tikrinamas ėjimas…';
      send('sync_state');
    },1600);
    snapshot.retry=setTimeout(()=>{
      if(pending())peer.close(4000,'Move confirmation timeout');
    },6500);""")
# Clean up every pending operation on success, error, leave and disconnect.
s=Path(online).read_text()
import re
s=re.sub(r'(?m)^( +)movePending = null;',lambda m:m.group(0) if s[:m.start()].rstrip().endswith(',') else m[1]+'stopMoveWait();',s)
Path(online).write_text(s)
edit(online,'  function submitMove(body,release) {',"""  function stopMoveWait(){
    clearTimeout(movePending?.sync);
    clearTimeout(movePending?.retry);
    movePending=null;
  }
  function submitMove(body,release) {""")
edit(online,"    $('onlineClockSeconds').textContent = left;", """    if($('onlineClockSeconds').textContent!==String(left))$('onlineClockSeconds').textContent=left;""")
edit(online,"  const stored = savedSession();","""  function checkVisibleRoom(){
    if(!document.hidden && room?.phase==='playing' && $('onlineGame').classList.contains('on') &&
       sock?.readyState===WebSocket.OPEN)send('sync_state');
  }
  document.addEventListener('visibilitychange',checkVisibleRoom);
  window.addEventListener('online',checkVisibleRoom);
  const stored = savedSession();""")
# Owner-only grants and reversible full wardrobe access. Chest rolls still use earned inventory.
edit(ac,'async def admin_grant(request):','''def admin_catalog():
    return {**CAT["store"],**CAT.get("case_items",{}),**{x["id"]:x for x in karma_pass.C["items"]}}

def wardrobe_item(t,v):
    if t=="title":
        return isinstance(v,str) and (v in CAT["titles"] or v in karma_pass.C.get("titles",{}) or v=="season-gold")
    return any(x["type"]==t and x["value"]==v for x in [*admin_catalog().values(),*CAT["rewards"].values()])

async def admin_grant(request):''')
edit(ac,'adminItems=[{"id":i,"title":CAT["store"][i].get("title",i)} for i in CAT["store"]]', 'adminItems=[{"id":i,"title":x.get("title",i)} for i,x in admin_catalog().items()]')
edit(ac,'        skin = b.get("skin", "")','''        skin = b.get("skin", "")
        xp = b.get("xp",0)
        if type(xp) is not int or not 0 <= xp <= 1000000:
            return fail("Netinkamas XP kiekis.")''')
edit(ac,'or (skin and skin != "all" and skin not in CAT["store"])','or (skin and skin not in ("all","wardrobe-on","wardrobe-off") and skin not in admin_catalog())')
edit(ac,'or not (bank or credits or skin)','or not (bank or credits or skin or xp)')
edit(ac,'''        p = a["profile"]
        with DB:
            DB.execute(
                "UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?", (bank, credits, uid)
            )
            for i in list(CAT["store"]) if skin == "all" else [skin] if skin else []:
                if i not in p["purchasedSkins"]:
                    p["purchasedSkins"].append(i)
            write_profile(uid, p)''','''        p = a["profile"]
        if p["xp"]+xp>100000000:
            return fail("Pasiekta XP riba.")
        p["xp"]+=xp
        if skin in ("wardrobe-on","wardrobe-off"):
            p["fullWardrobe"]=skin=="wardrobe-on"
            if not p["fullWardrobe"]:
                for t,v in {"frame":"classic","back":"navy","table":"classic","title":"none"}.items():
                    if not owned(p,t,p["cosmetics"].get(t,v)):
                        p["cosmetics"][t]=v
                avatar=p.get("avatar")
                if (avatar=="A09" and avatar not in p.get("passAvatars",[])) or (avatar!="A09" and CAT["avatars"].get(avatar,9999)>level(p["xp"])):
                    p["avatar"]="🃏"
        else:
            for i in list(CAT["store"]) if skin=="all" else [skin] if skin else []:
                if i not in p["purchasedSkins"]:
                    p["purchasedSkins"].append(i)
        with DB:
            DB.execute("UPDATE karma_users SET bank=bank+?,credits=credits+?,profile=? WHERE id=?",
                       (bank,credits,json.dumps(p,ensure_ascii=False),uid))''')
edit(ac,'(uid, int(time.time()), bank, credits, skin),','(uid, int(time.time()), bank, credits, skin+(f"|xp={xp}" if xp else "")),')
edit(ac,'                if (v == "A09" and v not in p.get("passAvatars", [])) or (','''                if p.get("fullWardrobe") and (v in CAT["avatars"] or v=="A09"):
                    pass
                elif (v == "A09" and v not in p.get("passAvatars", [])) or (''')
edit(ac,'or not owned(p, t, v):','or not (owned(p,t,v) or (p.get("fullWardrobe") and wardrobe_item(t,v))):')
edit(game,"    if (value.startsWith('pass-')) return","    if(p?.fullWardrobe && COLLECTION_TITLES.some(t=>t.id===value))return true;\n    if (value.startsWith('pass-')) return")
edit(game,"    if (PROFILE_DEFAULT_COSMETICS.includes(item)) return true;", "    if (p?.fullWardrobe || PROFILE_DEFAULT_COSMETICS.includes(item)) return true;")
edit(game,'owned:cosmeticOwned(r.type,r.value,level,p)','owned:cosmeticOwned(r.type,r.value,level,p.fullWardrobe?{...p,fullWardrobe:false}:p)')
edit(game,'a.level <= level && (!a.pass || (p.passAvatars || []).includes(a.emoji))','p.fullWardrobe || (a.level <= level && (!a.pass || (p.passAvatars || []).includes(a.emoji)))',2)
edit(game,'lv.level < a.level || (a.pass && !(p.passAvatars || []).includes(a.emoji))','!p.fullWardrobe && (lv.level < a.level || (a.pass && !(p.passAvatars || []).includes(a.emoji)))',2)
edit(game,'''      levelInfo(playerProfile.xp).level < a.level ||
      (a.pass && !(playerProfile.passAvatars || []).includes(emoji))''','''      (!playerProfile.fullWardrobe && (levelInfo(playerProfile.xp).level < a.level ||
      (a.pass && !(playerProfile.passAvatars || []).includes(emoji))))''')
edit(game,"    PASS_ITEMS.filter((x) => x.type === 'frame').forEach(add);","    [...PASS_ITEMS,...CASE_ITEMS].filter((x) => x.type === 'frame').forEach(add);")
edit(panel,'<strong>KARMA · ADMIN</strong><small>Virtualūs žetonai ir kreditai. Tik tavo paskyrai.</small>',"""<strong>Mano paskyros valdymas</strong><small id="kaAdminSummary"></small>
<label>Patirtis · XP<input id="kaAdminXP" type="text" inputmode="numeric" maxlength="7" value="0"></label>""")
edit(panel,'<label>Daiktas<select','''<label>Kolekcija<select''')
edit(panel,'Pridėti nemokamai','Taikyti pakeitimus')
edit(panel,'<button class="kaBtn primary" id="kaAdminGrant"', '''<small>Visa kosmetika leidžia naudoti kortas, stalus, rėmelius, avatarus ir titulus. Išjungus liks uždirbti ir pridėti daiktai. Skrynios ir toliau skiria prizus.</small><button class="kaBtn primary" id="kaAdminGrant"''')
with Path("public/accounts.css").open("a") as f:
    f.write("""
#kaAdminPanel{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;padding:14px;min-width:0}
#kaAdminPanel>*{grid-column:1/-1;min-width:0}
#kaAdminPanel label:has(#kaAdminBank),#kaAdminPanel label:has(#kaAdminCredits){grid-column:auto}
#kaAdminPanel :is(input,select,button){min-width:0;box-sizing:border-box;width:100%;font-size:16px;min-height:44px}
#kaAdminPanel small{line-height:1.45;color:#d4cbb7}
#kaAdminPanel #kaAdminSummary{color:#eac67e;font-variant-numeric:tabular-nums}
#kaAdminPanel #kaAdminStatus{margin:0;line-height:1.4;overflow-wrap:anywhere}
#kaAdminPanel #kaAdminStatus:empty{display:none}
#kaAdminPanel[data-saving] :is(button,input,select){opacity:.65}
#kaAdminPanel[data-saving] #kaAdminGrant{opacity:1}
""")
edit(js,'  function bindPrivateActions(){',"""  function describeOwner(){
    if(!current || !$('kaAdminSummary'))return;
    $('kaAdminSummary').textContent=current.profile.xp.toLocaleString('lt-LT')+' XP · Visa kosmetika '+(current.profile.fullWardrobe?'įjungta':'išjungta');
  }
  function bindPrivateActions(){""")
edit(js,"      const select = $('kaAdminSkin');","      describeOwner();\n      const select = $('kaAdminSkin');")
edit(js,"        new Option('Visi parduotuvės daiktai', 'all'),","""        new Option('Įjungti visą kosmetiką','wardrobe-on'),
        new Option('Išjungti visą kosmetiką','wardrobe-off'),
        new Option('Pridėti visus parduotuvės daiktus', 'all'),""")
edit(js,"      skin = $('kaAdminSkin').value;", "      xp = adminNumber('kaAdminXP'),\n      skin = $('kaAdminSkin').value;")
edit(js,"      (!bank && !credits && !skin)","      !Number.isInteger(xp) || xp<0 || xp>1000000 || (!bank && !credits && !skin && !xp)")
edit(js,"'Pasirink kiekį arba daiktą.'","'Pasirink daiktą arba įvesk kiekį. Iki 1 000 000 žetonų ar XP ir 10 000 kreditų.'")
s=Path(js).read_text()
a=s.index("    $('kaAdminGrant').disabled = true;")
b=s.index('  });',s.index("      $('kaAdminGrant').disabled = false;",a))
edit(js,s[a:b],"""    const host=$('kaAdminPanel'), status=$('kaAdminStatus'), submit=$('kaAdminGrant');
    const controls=[...host.querySelectorAll('input,select,button')];
    const label=$('kaAdminSkin').selectedOptions[0]?.textContent;
    host.dataset.saving='';controls.forEach(n=>n.disabled=true);
    submit.textContent='Saugoma…';status.textContent='';
    try {
      const r=await api('admin-grant',{bank,credits,skin,xp});
      if(!r.account || r.account.id!==current?.id)throw Error('Patikrink prisijungimą.');
      receive(r.account);
      describeOwner();
      for(const id of ['kaAdminBank','kaAdminCredits','kaAdminXP'])$(id).value='0';
      $('kaAdminSkin').value='';
      const fmt=n=>n.toLocaleString('lt-LT');
      status.textContent='Išsaugota. '+[bank?'+'+fmt(bank)+' ◆':'',credits?'+'+fmt(credits)+' ◈':'',xp?'+'+fmt(xp)+' XP':'',skin?label:''].filter(Boolean).join(' · ')+'. Balansas '+fmt(r.account.wallet.bank)+' ◆ · '+fmt(r.account.wallet.credits)+' ◈';
    } catch (e) {
      status.textContent=msg(e);
    } finally {
      busy=false;delete host.dataset.saving;
      submit.textContent='Taikyti pakeitimus';controls.forEach(n=>n.disabled=false);
    }
""")
# Re-check ownership after the network read, before any mutations.
edit(ac,'        bank = b.get("bank", 0)','''        if identity(request)!=uid or not is_admin(uid):
            return fail("Prieiga negalima.",403)
        bank = b.get("bank", 0)''')
edit(online,'    const peer=sock;',"""    if(body.kind==='take'){
      $('onlinePickupBtn').setAttribute('aria-busy','true');
      $('onlineStatusLabel').textContent=({lt:'PAIMAMA KRŪVA…',en:'PICKING UP…',ru:'ЗАБИРАЕМ КАРТЫ…'})[document.documentElement.lang]||'PAIMAMA KRŪVA…';
      if(animationsOn())$('onlinePile').animate?.([{scale:'1'},{scale:'.96'},{scale:'1'}],{duration:145,easing:'ease-out'});
    }
    const peer=sock;""")
edit(online,'    clearTimeout(movePending?.sync);',"""    $('onlinePickupBtn')?.removeAttribute('aria-busy');
    clearTimeout(movePending?.sync);""")
edit(online,"$('onlineStatusLabel').textContent='Tikrinamas ėjimas…';","$('onlineStatusLabel').textContent=({lt:'Tikrinamas ėjimas…',en:'Checking move…',ru:'Проверяем ход…'})[document.documentElement.lang]||'Tikrinamas ėjimas…';")
# Avoid interleaving layout reads and writes for multi-card flights.
edit(online,"      cards.forEach((c,i)=>boardFlight(shot.sources[i],motionRect(pile),", """      const targetRect=motionRect(pile);
      cards.forEach((c,i)=>boardFlight(shot.sources[i],targetRect,""")
edit(online,"      for(let k=0;k<Math.min(n,4);k++)\n        track(boardFlight(origin,motionRect(seatNode(i,packet.you)),","""      if(n<=0)return;
      const targetRect=motionRect(seatNode(i,packet.you));
      for(let k=0;k<Math.min(n,4);k++)
        track(boardFlight(origin,targetRect,""")
edit(online,"      : `ŽAIDŽIA ${room.players[room.turn]?.name?.toUpperCase() || 'PRIEŠININKAS'}`;", """      : arrival && room.turn===room.you
        ? ({lt:'KORTOS DALINAMOS…',en:'DEALING…',ru:'РАЗДАЧА…'})[document.documentElement.lang]||'KORTOS DALINAMOS…'
        : `ŽAIDŽIA ${room.players[room.turn]?.name?.toUpperCase() || 'PRIEŠININKAS'}`;""")
for path in (app,'public/index.html',online,'public/karma-config.js','public/sw.js'):
    p=Path(path)
    p.write_text(p.read_text().replace('1.4.5','1.4.6').replace('karma-v145','karma-v146'))
for path in (ac,app):
    compile(Path(path).read_text(),path,'exec')
if shutil.which('node'):
    for path in (js,game,online,'public/sw.js'):
        subprocess.run(['node','--check',path],check=True)
print('1.4.6 owner controls and room sync ready')

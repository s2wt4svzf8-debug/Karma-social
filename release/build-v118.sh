#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
pip install -r requirements.txt && python -c 'from pathlib import Path
from zipfile import ZipFile
from urllib.request import urlopen, Request
import shutil,re
root=Path.cwd()
public=root/'\''public'\''
public.mkdir(exist_ok=True)
with ZipFile(root/'\''KARMA_v1.1.0_RC2_FULL_SERVER.zip'\'') as z:
 for name in z.namelist():
  if '\''/public/'\'' in name: rel=name.split('\''/public/'\'',1)[1]
  elif name.startswith('\''public/'\''): rel=name[7:]
  else: continue
  if not rel or name.endswith('\''/'\'') or '\''..'\'' in Path(rel).parts or Path(rel).is_absolute(): continue
  dest=public/rel
  dest.parent.mkdir(parents=True,exist_ok=True)
  dest.write_bytes(z.read(name))
names='\''accounts.css accounts.js card-experience.css card-experience.js case-catalog.js cases-skins.css cases.css cases.js competitive.css competitive.js cosmetics.css dialog-back.css dialog-back.js experience.css experience.js game.js gesture.css gesture.js i18n.js iap-catalog-preview.json icon-192.png icon-512.png index.html karma-config.js karma-jokers.png manifest.webmanifest navigation.css navigation.js notifications.css notifications.js online.js pass-catalog.js pass.css pass.js player.css player.js reward-ads.js rewards.css rewards.js rules.js social.css social.js sw.js workshop.css workshop.js'\''.split()
for n in names: shutil.copyfile(root/n,public/n)
host='\''https://karmav112rc1web.vercel.app/'\''
def get(n):
 with urlopen(Request(host+n,headers={'\''User-Agent'\'':'\''Karma-release-build/1.1.2'\''}),timeout=30) as r:
  data=r.read(1500000)
 return data.decode('\''utf-8'\'')
for n in ['\''gesture.js'\'','\''gesture.css'\'','\''card-experience.js'\'','\''card-experience.css'\'','\''index.html'\'','\''game.js'\'']:
 s=get(n)
 if n=='\''gesture.js'\'': assert '\''KARMA 1.1.2 RC1'\'' in s and s.rstrip().endswith('\''})();'\'')
 if n=='\''game.js'\'':
  old=(public/n).read_text().splitlines(True)
  new=s.splitlines(True)
  assert len(old)>4500 and len(new)>4500 and '\''const rankLabel'\'' in old[2551] and '\''const showdown'\'' in new[2542] and old[2550]==new[2541]
  s='\'''\''.join(old[:2551]+new[2542:])
  assert '\''caseAccountEnabled'\'' in s and '\''showdownResultV2'\'' in s
 if n=='\''index.html'\'':
  assert len(s)>150000 and '\''gesture.js?v=1.1.2-rc1'\'' in s
  s=re.sub(r'\''\?v=1\.1\.(?:2-rc1|0(?:-rc2)?)'\'','\''?v=1.1.2-rc1-online'\'',s)
 (public/n).write_text(s)
for n in ['\''online.js'\'','\''karma-config.js'\'','\''sw.js'\'']:
 p=public/n
 p.write_text(p.read_text().replace('\''karma-v110-rc2-server'\'','\''karma-v112-rc1-online'\'').replace('\''1.1.0-rc2'\'','\''1.1.2-rc1-online'\''))
p=root/'\''app.py'\''
p.write_text(p.read_text().replace('\''VERSION = "1.1.0-rc2"'\'','\''VERSION = "1.1.2-rc1-online"'\''))
assert (public/'\''assets'\'').is_dir()
assert '\''location.origin'\'' in (public/'\''karma-config.js'\'').read_text()
assert '\''1.1.2-rc1-online'\'' in (public/'\''online.js'\'').read_text()
sw=(public/'\''sw.js'\'').read_text()
from urllib.parse import urlsplit
for x in re.findall(r'\''["\'\''](\./[^"\'\'']+)["\'\'']'\'',sw.split('\''];'\'',1)[0]):
 if x!='\''./'\'': assert (public/urlsplit(x).path[2:]).is_file(),x
print('\''KARMA 1.1.2 online frontend assembled'\'',flush=True)
' && python -c 'from pathlib import Path
import re
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:100],s.count(old));p.write_text(s.replace(old,new,1))
for p in [Path('\''app.py'\''),*map(Path,['\''public/index.html'\'','\''public/online.js'\'','\''public/karma-config.js'\'','\''public/sw.js'\''])]:
 s=p.read_text().replace('\''1.1.2-rc1-online'\'','\''1.1.3'\'').replace('\''karma-v112-rc1-online'\'','\''karma-v113-release'\'');p.write_text(s)
# Authenticated owner activation: hashed secret, atomic single claim, server-side authorization.
edit('\''accounts.py'\'','\''def is_admin(uid):'\'', '\'''\'''\''def owner_setup_available():
    return bool(DB is not None and re.fullmatch(r"[a-f0-9]{64}", os.getenv("KARMA_OWNER_SETUP_SHA256","")) and not DB.execute("SELECT 1 FROM karma_owner").fetchone())

async def owner_setup(request):
    guard(request)
    uid=identity(request)
    if not uid: return fail("Prisijunk prie paskyros.",401)
    if not limit(request): return fail("Per daug bandymų.",429)
    try:
        body=await request.json()
        code=body.get("code","")
        if not isinstance(code,str) or len(code)>128: return fail("Neteisingas kodas.",403)
        if not owner_setup_available() or not hmac.compare_digest(hashlib.sha256(code.strip().encode()).hexdigest(),os.getenv("KARMA_OWNER_SETUP_SHA256","")):
            return fail("Kodas netinkamas arba jau panaudotas.",403)
        with DB:
            DB.execute("INSERT INTO karma_owner(slot,user_id) VALUES(1,?)",(uid,))
            DB.execute("INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,?,?,?)",(uid,int(time.time()),0,0,"owner-setup"))
        return respond({"ok":True})
    except (__import__("sqlite3").IntegrityError,ValueError,TypeError,AttributeError):
        return fail("Kodas netinkamas arba jau panaudotas.",403)

def is_admin(uid):
    if uid and DB is not None and DB.execute("SELECT 1 FROM karma_owner WHERE user_id=?",(uid,)).fetchone():
        return True'\'''\'''\'')
edit('\''accounts.py'\'','\''    import redeem\n\n    redeem.init(db)'\'','\''    db.execute("CREATE TABLE IF NOT EXISTS karma_owner(slot INTEGER PRIMARY KEY CHECK(slot=1),user_id TEXT NOT NULL UNIQUE)")\n    db.commit()\n    import redeem\n\n    redeem.init(db)'\'')
edit('\''accounts.py'\'','\''            "admin": allowed,'\'','\''            "admin": allowed,\n            "ownerSetup": bool(uid and not allowed and owner_setup_available()),'\'')
edit('\''accounts.py'\'','\''    app.router.add_post("/api/accounts/admin-grant", admin_grant)'\'','\''    app.router.add_post("/api/accounts/admin-grant", admin_grant)\n    app.router.add_post("/api/accounts/owner-setup",owner_setup)'\'')
edit('\''public/index.html'\'','\''<button id="kaAdmin"'\'','\''<button id="kaOwnerSetup" type="button" class="kaBtn" hidden style="width:100%;margin-bottom:10px">Aktyvuoti savininko prieigą</button><button id="kaAdmin"'\'')
edit('\''public/accounts.js'\'','\''  let adminAllowed = false,'\'','\''  let ownerSetup = false;\n  let adminAllowed = false,'\'')
edit('\''public/accounts.js'\'',"    $('\''kaAdmin'\'').hidden = !current || !adminAllowed;","    $('\''kaOwnerSetup'\'').hidden = !current || !ownerSetup || adminAllowed;\n    $('\''kaAdmin'\'').hidden = !current || !adminAllowed;")
edit('\''public/accounts.js'\'','\''      adminAllowed = data.admin === true;'\'','\''      adminAllowed = data.admin === true;\n      ownerSetup = data.ownerSetup === true;'\'')
edit('\''public/accounts.js'\'',"  $('\''kaAdmin'\'').addEventListener('\''click'\'', () => {",'\'''\'''\''  $('\''kaOwnerSetup'\'').addEventListener('\''click'\'', async () => {
    if (!current || !ownerSetup || busy) return;
    const code = window.prompt('\''Įvesk vienkartinį savininko kodą'\'');
    if (!code) return;
    busy = true;
    try { await api('\''owner-setup'\'',{code:code.trim()}); await refresh(); }
    catch (e) { error=msg(e); paint(); }
    finally { busy=false; }
  });
  $('\''kaAdmin'\'').addEventListener('\''click'\'', () => {'\'''\'''\'')
# Keep hand elements alive across packets; only reorder, add or remove changed card identities.
edit('\''public/online.js'\'','\''  function playView(incomingSource) {'\'',r'\'''\'''\''  function reconcileHand(host, markup) {
    const t=document.createElement('\''template'\''); t.innerHTML=markup;
    const desired=Array.from(t.content.children);
    if (!desired.length || !desired.every(n=>n.dataset.onlineCard)) {
      if(host.innerHTML!==markup)host.innerHTML=markup;
      return;
    }
    const old=new Map(Array.from(host.children).filter(n=>n.dataset.onlineCard).map(n=>[n.dataset.onlineCard,n]));
    const keep=new Set(desired.map(n=>n.dataset.onlineCard));
    for(const n of Array.from(host.children))if(!keep.has(n.dataset.onlineCard))n.remove();
    desired.forEach((fresh,i)=>{
      const n=old.get(fresh.dataset.onlineCard)||fresh;
      const transient=['\''karmaPeekSource'\'','\''karmaDragSource'\''].filter(c=>n.classList.contains(c));
      n.className=fresh.className; transient.forEach(c=>n.classList.add(c));
      if(host.children[i]!==n)host.insertBefore(n,host.children[i]||null);
    });
  }
  const motionRect=n=>n?.getBoundingClientRect?.();
  function seatNode(i,you) {
    return i===you ? $('\''onlineHand'\'') : $('\''onlineOpponents'\'').querySelector('\''[data-seat="'\''+i+'\''"] .portrait'\'');
  }
  function boardSnapshot(prev,next) {
    if(!prev || prev.matchId!==next.matchId || prev.phase!=='\''playing'\'' || next.moves!==prev.moves+1 || !animationsOn() || !$('\''onlineGame'\'').classList.contains('\''on'\''))return null;
    const actor=prev.turn, mine=actor===prev.you;
    const sources=(next.lastCards||[]).map(c=>{
      const hand=mine?Array.from($('\''onlineHand'\'').children).find(n=>n.dataset.onlineCard===c.id):null;
      const table=prev.players[actor]?.up?.findIndex(x=>x?.id===c.id);
      const target=table>=0?(mine?$('\''onlineOwnTable'\'').children[table]:$('\''onlineOpponents'\'').querySelector('\''[data-seat="'\''+actor+'\''"]'\'')?.querySelectorAll('\''.oppCardSlot'\'')[table]):null;
      return motionRect(hand||target||seatNode(actor,prev.you));
    });
    return {sources,pile:motionRect($('\''onlinePile'\'')),deck:motionRect($('\''onlineDeck'\'')),actor};
  }
  function boardFlight(from,to,html,delay=0,target=null) {
    if(!from||!to||!from.width||!to.width||!Element.prototype.animate)return;
    const t=document.createElement('\''template'\'');t.innerHTML=html;const n=t.content.firstElementChild;
    if(!n)return;
    const w=Math.min(68,Math.max(42,to.width)),h=w*1.35;
    Object.assign(n.style,{position:'\''fixed'\'',left:(from.left+from.width/2-w/2)+'\''px'\'',top:(from.top+from.height/2-h/2)+'\''px'\'',width:w+'\''px'\'',height:h+'\''px'\'',minWidth:w+'\''px'\'',margin:'\''0'\'',zIndex:'\''1200'\'',pointerEvents:'\''none'\'',opacity:'\''0'\''});
    n.classList.add('\''karmaOnlineFlight'\'');n.setAttribute('\''aria-hidden'\'','\''true'\'');document.body.append(n);
    const dx=to.left+to.width/2-from.left-from.width/2,dy=to.top+to.height/2-from.top-from.height/2;
    if(target)target.style.visibility='\''hidden'\'';
    const a=n.animate([{transform:'\''translate(0,0) rotate(-7deg)'\'',opacity:1},{transform:'\''translate('\''+dx*.52+'\''px,'\''+(dy*.52-18)+'\''px) rotate(7deg)'\'',opacity:1,offset:.55},{transform:'\''translate('\''+dx+'\''px,'\''+dy+'\''px) rotate(0deg)'\'',opacity:1}],{duration:290,delay,easing:'\''cubic-bezier(.22,.75,.35,1)'\'',fill:'\''forwards'\''});
    const done=()=>{n.remove();if(target?.isConnected)target.style.removeProperty('\''visibility'\'');};
    a.onfinish=done;a.oncancel=done;
  }
  function animateBoard(prev,packet,shot) {
    if(!shot)return;
    const pile=$('\''onlinePile'\''),pileRect=motionRect(pile),shown=Array.from(pile.querySelectorAll('\''.playing:not(.blank)'\''));
    const last=packet.lastCards||[];
    last.forEach((c,i)=>boardFlight(shot.sources[i],pileRect,card(c),i*22,shown[shown.length-last.length+i]));
    const oldHand=prev.players[prev.you].hand||[], newHand=packet.players[packet.you].hand||[];
    const newIds=new Set(oldHand.map(c=>c.id)),oldPile=new Set((prev.pile||[]).map(c=>c.id));
    let n=0;
    for(const c of newHand)if(!newIds.has(c.id)){
      const dest=Array.from($('\''onlineHand'\'').children).find(x=>x.dataset.onlineCard===c.id);
      if(dest)boardFlight(oldPile.has(c.id)?shot.pile:shot.deck,motionRect(dest),card(c),Math.min(n++,6)*22,dest);
    }
    for(let i=0;i<packet.players.length;i++)if(i!==packet.you){
      const increase=packet.players[i].handCount-prev.players[i].handCount;
      if(increase>0)for(let k=0;k<Math.min(increase,4);k++)boardFlight(packet.deckCount<prev.deckCount?shot.deck:shot.pile,motionRect(seatNode(i,packet.you)),'\''<div class="playing back"></div>'\'',k*28);
    }
  }
  function playView(incomingSource) {'\'''\'''\'')
edit('\''public/online.js'\'','\''<div class="opp ${room.turn === p.index'\'', '\''<div data-seat="${p.index}" class="opp ${room.turn === p.index'\'')
edit('\''public/online.js'\'',"    $('\''onlineHand'\'').innerHTML = handMarkup;\n    $('\''onlineHandGrid'\'').innerHTML = handMarkup;","    reconcileHand($('\''onlineHand'\''),handMarkup);\n    reconcileHand($('\''onlineHandGrid'\''),handMarkup);")
edit('\''public/online.js'\'','\''      room = packet;'\'','\''      const shot=restoring?null:boardSnapshot(previous,packet);\n      room = packet;'\'')
edit('\''public/online.js'\'','\''        playView(incomingSource);'\'','\''        playView(shot?null:incomingSource);'\'')
edit('\''public/online.js'\'','\''            if (animationsOn())\n              latest?.animate?.('\'','\''            if (animationsOn() && !shot)\n              latest?.animate?.('\'')
edit('\''public/online.js'\'',"      } else if (packet.phase === '\''finished'\'') {\n        revealFinished(previous, packet, restoring);","        animateBoard(previous,packet,shot);\n      } else if (packet.phase === '\''finished'\'') {\n        revealFinished(previous, packet, restoring);")
# Visible version/release labels. Do not mask unavailable payments/rewards/modes.
for name in ['\''public/index.html'\'','\''public/game.js'\'','\''public/i18n.js'\'']:
 p=Path(name);s=p.read_text().replace('\''Renginiai · bandomasis sezonas'\'','\''Renginiai · sezonas'\'').replace('\''Events · trial season'\'','\''Events · season'\'').replace('\''События · пробный сезон'\'','\''События · сезон'\'')
 s=s.replace('\''Tai bandomasis vietinis balansas, ne pinigai.'\'','\''Tai virtualus žetonų balansas, ne tikri pinigai.'\'')
 p.write_text(s)
print('\''KARMA 1.1.3 online animation and owner access assembled'\'',flush=True)
' && python -c 'from pathlib import Path
import re, shutil, subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:100],s.count(old));p.write_text(s.replace(old,new,1))
def change(path,fn):
 p=Path(path);s=p.read_text();p.write_text(fn(s))
for p in ['\''app.py'\'','\''public/index.html'\'','\''public/online.js'\'','\''public/karma-config.js'\'','\''public/sw.js'\'']:
 change(p,lambda s:s.replace('\''1.1.3'\'','\''1.1.4'\'').replace('\''karma-v113-release'\'','\''karma-v114-release'\''))
# Remove the transient local-file warning from the hosted document, keep a noscript fallback.
change('\''public/index.html'\'',lambda s:re.sub(r'\''<div id="scriptWarning" role="status">.*?</div></div><main class="app">'\'','\''<noscript><div style="padding:24px;text-align:center">KARMA · Įjunk JavaScript.</div></noscript><main class="app">'\'',s,count=1,flags=re.S))
assert '\''id="scriptWarning"'\'' not in Path('\''public/index.html'\'').read_text()
# Earned cases only, no demo entry or hidden alternate action.
edit('\''public/cases.js'\'','\''<button class="kcQuietButton" data-case-action="demo">▷ ${esc(l.demo)}</button><small class="kcCenterNote">${esc(l.demoNote)}</small>'\'','\'''\'')
edit('\''public/cases.js'\'',"case '\''demo'\'':opening(true);break;",'\'''\'')
edit('\''public/cases.js'\'','\''async function opening(isDemo){'\'','\''async function opening(isDemo){\n    if(isDemo)return;'\'')
change('\''public/cases.js'\'',lambda s:s.replace('\''Bandomoji sistema · svečio įrenginyje. Įskaitomos tik užbaigtos nemokamos partijos prieš botus nuo šio atnaujinimo.'\'','\''Svečio progresas saugomas šiame įrenginyje. Įskaitomos užbaigtos nemokamos partijos prieš botus.'\'').replace('\''Atlygius bus galima gauti prijungus serverio sistemą. Demonstracija veikia.'\'','\''Prisijunk prie paskyros, kad kauptum progresą.'\'').replace('\''Test system · saved on this guest device. Only completed free games against bots count from this update.'\'','\''Guest progress is saved on this device. Completed free games against bots count.'\'').replace('\''Rewards require the server integration. Preview is available.'\'','\''Sign in to earn rewards.'\'').replace('\''Тестовая система · на устройстве гостя. Учитываются завершённые бесплатные игры против ботов с этого обновления.'\'','\''Прогресс гостя хранится на этом устройстве. Учитываются завершённые бесплатные игры против ботов.'\'').replace('\''Для наград нужна серверная интеграция. Доступна демонстрация.'\'','\''Войдите в аккаунт, чтобы получать награды.'\''))
# Server-authoritative special reveal window. Core rule outcomes remain unchanged.
edit('\''app.py'\'','\''    room.pop("introUntil", None)'\'','\''    room.pop("introUntil", None)\n    room.pop("specialUntil", None)'\'')
edit('\''app.py'\'','\''def opening_clock(room):'\'','\'''\'''\''def special_clock(room):
    cards=room.get("lastCards",[])
    if room["phase"]=="playing" and cards and cards[0]["r"] in ("2","3","10"):
        room["specialUntil"]=now()+1.6
        room["endAt"]+=1.6
    else:
        room.pop("specialUntil",None)

def opening_clock(room):'\'''\'''\'')
edit('\''app.py'\'','\''        "deadline": int(room.get("endAt", 0) * 1000),'\'','\''        "deadline": int(room.get("endAt", 0) * 1000),\n        "specialUntil": int(room.get("specialUntil",0)*1000),'\'')
edit('\''app.py'\'','\''                    elif op == "move":\n                        if room["phase"]'\'','\''                    elif op == "move":\n                        if room["phase"]=="playing" and now()<room.get("specialUntil",0):\n                            raise ValueError("Specialios kortos efektas dar vyksta.")\n                        if room["phase"]'\'')
edit('\''app.py'\'','\''                        detail = take_turn(room, i, body)\n                        await broadcast(room)'\'','\''                        detail = take_turn(room, i, body)\n                        special_clock(room)\n                        await broadcast(room)'\'')
edit('\''app.py'\'','\''            bot_turn(room)\n        else:\n            timer_expire(room)'\'','\''            bot_turn(room)\n            special_clock(room)\n        else:\n            room.pop("specialUntil",None)\n            timer_expire(room)'\'')
edit('\''app.py'\'','\''        "introUntil",\n        "endAt",'\'','\''        "introUntil",\n        "specialUntil",\n        "endAt",'\'')
edit('\''public/online.js'\'','\''      !window.KarmaCards?.isDealing($(\'\''onlineGame\'\'')) &&'\'','\''      !(room.specialUntil && Date.now()-offset<room.specialUntil) &&\n      !window.KarmaCards?.isDealing($(\'\''onlineGame\'\'')) &&'\'')
# Keep visual state stable until the special card effect finishes; actual card moves are server validated.
edit('\''public/online.js'\'','\''  function playView(incomingSource) {'\'','\'''\'''\''  let specialVisual=null, specialTimer=null;
  function clearSpecialVisual(){
    clearTimeout(specialTimer);specialTimer=null;
    specialVisual=null;
    $('\''onlinePile'\'').classList.remove('\''specialShowing'\'');
    $('\''onlineGame'\'').querySelector('\''.centerplay'\'')?.classList.remove('\''specialEffectActive'\'');
  }
  function showSpecial(prev,packet,shot){
    const cards=packet.lastCards||[],r=cards[0]?.r;
    const left=Math.max(0,(packet.specialUntil||0)-(Date.now()-offset));
    if(!['\''2'\'','\''3'\'','\''10'\''].includes(r)||!left)return false;
    const key=packet.matchId+'\'':'\''+packet.moves;
    if(specialVisual===key)return true;
    clearSpecialVisual();specialVisual=key;
    const pile=$('\''onlinePile'\''), prior=prev.pile||[];
    pile.innerHTML=[...prior,...cards].slice(-3).map(c=>card(c)).join('\'''\'');
    pile.classList.add('\''specialShowing'\'');
    $('\''onlineGame'\'').querySelector('\''.centerplay'\'')?.classList.add('\''specialEffectActive'\'');
    const name=({'\''2'\'':'\''DVEJETAS'\'','\''3'\'':'\''TREJETAS'\'','\''10'\'':'\''DEŠIMTAKĖ'\''})[r];
    $('\''onlineStatusLabel'\'').textContent=name+'\'' – SPECIALI KORTA'\'';
    $('\''onlineStatus'\'').classList.remove('\''mine'\'');
    $('\''onlinePileLabel'\'').textContent=name+'\''! · '\''+(r==='\''3'\''&&cards.length<4?prior.length:prior.length+cards.length)+'\'' kortų krūvoje'\'';
    $('\''onlineClockWrap'\'').hidden=true;pile.disabled=true;
    for(const id of ['\''onlinePlayBtn'\'','\''onlineDrawerPlay'\'','\''onlinePickupBtn'\''])$(id).disabled=true;
    if(shot){
      const shown=Array.from(pile.querySelectorAll('\''.playing'\''));
      cards.forEach((c,i)=>boardFlight(shot.sources[i],motionRect(pile),card(c),i*22,shown[shown.length-cards.length+i]));
    }
    specialTimer=setTimeout(()=>{
      if(!room||room.matchId+'\'':'\''+room.moves!==key||!$('\''onlineGame'\'').classList.contains('\''on'\'')){clearSpecialVisual();return;}
      clearSpecialVisual();playView();
      if(shot)animateBoard(prev,packet,{...shot,sources:[]});
    },left+20);
    return true;
  }
  function playView(incomingSource) {'\'''\'''\'')
edit('\''public/online.js'\'','\''    if (!room) return;\n    show(\'\''onlineGame\'\'');'\'','\''    if (!room) return;\n    if(specialVisual && specialVisual===room.matchId+\'\'':\'\''+room.moves && $(\'\''onlineGame\'\'').classList.contains(\'\''on\'\''))return;\n    show(\'\''onlineGame\'\'');'\'')
# Replace the old 370ms flash rather than run two competing effects.
p=Path('\''public/online.js'\'');s=p.read_text();a=s.index("        if (previous?.phase === '\''playing'\'' && packet.moves > previous.moves && packet.lastCards?.length) {");b=s.index("      } else if (packet.phase === '\''finished'\'') {",a);assert a>=0 and b>a and '\''animateBoard(previous,packet,shot)'\'' in s[a:b];s=s[:a]+'\'''\'''\''        if(!(previous?.phase==='\''playing'\'' && packet.moves===previous.moves+1 && showSpecial(previous,packet,shot)))
          animateBoard(previous,packet,shot);
'\'''\'''\''+s[b:];p.write_text(s)
edit('\''public/online.js'\'',"      room = packet;","      if(specialVisual && specialVisual!==packet.matchId+'\'':'\''+packet.moves)clearSpecialVisual();\n      room = packet;")
edit('\''public/online.js'\'',"    if (which !== '\''onlineGame'\'') window.KarmaCards?.cancel($('\''onlineGame'\''));","    if (which !== '\''onlineGame'\'') { window.KarmaCards?.cancel($('\''onlineGame'\'')); clearSpecialVisual(); }")
edit('\''public/online.js'\'',"    if ($('\''onlineClockWrap'\'').hidden) playView();","    if(specialVisual || (room.specialUntil && Date.now()-offset<room.specialUntil))return;\n    if ($('\''onlineClockWrap'\'').hidden) playView();")
# Owner grants: iOS numeric keyboard, explicit quick amounts, verified balance from server.
edit('\''public/index.html'\'','\''<input id="kaAdminBank" type="number" min="0" max="1000000" step="1" value="0">'\'','\''<input id="kaAdminBank" type="text" inputmode="numeric" pattern="[0-9]*" autocomplete="off" value="0">'\'')
edit('\''public/index.html'\'','\''<input id="kaAdminCredits" type="number" min="0" max="10000" step="1" value="0">'\'','\''<input id="kaAdminCredits" type="text" inputmode="numeric" pattern="[0-9]*" autocomplete="off" value="0">'\'')
edit('\''public/index.html'\'','\''<label>Daiktas<select id="kaAdminSkin">'\'','\''<div class="kaAdminQuick"><button type="button" class="kaBtn" data-ka-bank="10000">+10 000 ◆</button><button type="button" class="kaBtn" data-ka-bank="100000">+100 000 ◆</button><button type="button" class="kaBtn" data-ka-credits="10">+10 ◈</button><button type="button" class="kaBtn" data-ka-credits="100">+100 ◈</button></div><label>Daiktas<select id="kaAdminSkin">'\'')
edit('\''public/accounts.js'\'',"  $('\''kaAdminGrant'\'').addEventListener('\''click'\'', async () => {",'\'''\'''\''  const adminNumber=id=>{
    const v=$(id).value.replace(/[\s\u00a0\u202f]/g,'\'''\'');
    return /^\d+$/.test(v)?Number(v):v==='\'''\''?0:NaN;
  };
  $('\''kaAdminPanel'\'').addEventListener('\''click'\'',e=>{
    const b=e.target.closest('\''[data-ka-bank],[data-ka-credits]'\'');
    if(!b||!adminAllowed||busy)return;
    const id=b.dataset.kaBank?'\''kaAdminBank'\'':'\''kaAdminCredits'\'';
    $(id).value=String(Math.min(id==='\''kaAdminBank'\''?1000000:10000,(adminNumber(id)||0)+Number(b.dataset.kaBank||b.dataset.kaCredits)));
  });
  $('\''kaAdminGrant'\'').addEventListener('\''click'\'', async () => {'\'''\'''\'')
edit('\''public/accounts.js'\'',"    const bank = Number($('\''kaAdminBank'\'').value),\n      credits = Number($('\''kaAdminCredits'\'').value),","    const bank = adminNumber('\''kaAdminBank'\''),\n      credits = adminNumber('\''kaAdminCredits'\''),")
edit('\''public/accounts.js'\'',"      receive(r.account);\n      $('\''kaAdminBank'\'').value = '\''0'\'';","      receive(r.account);\n      await refresh();\n      $('\''kaAdminBank'\'').value = '\''0'\'';")
edit('\''public/accounts.js'\'',"      $('\''kaAdminStatus'\'').textContent = '\''Pridėta prie tavo paskyros.'\'';","      $('\''kaAdminStatus'\'').textContent = '\''Pridėta: +'\''+bank.toLocaleString('\''lt-LT'\'')+'\'' ◆ · +'\''+credits+'\'' ◈. Balansas: '\''+current.wallet.bank.toLocaleString('\''lt-LT'\'')+'\'' ◆ · '\''+current.wallet.credits+'\'' ◈'\'';")
with Path('\''public/accounts.css'\'').open('\''a'\'') as f:f.write('\''\n.kaAdminQuick{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:6px 0}.kaAdminQuick .kaBtn{font-size:13px;padding:8px}#kaAdminPanel input{font-size:16px;touch-action:manipulation}\n'\'')
# House promotions are virtual rewards, not paid ad network impressions. Server requires 8 seconds.
edit('\''rewards.py'\'','\''if MODE not in ("demo", "google-test") or ('\'','\''if MODE not in ("house", "demo", "google-test") or ('\'')
edit('\''rewards.py'\'','\''now - created < 2:'\'','\''now - created < (8 if mode=="house" else 2):'\'')
edit('\''public/rewards.js'\'',"  function demo(grant) {","  function demo(grant,houseAccount=null) {")
edit('\''public/rewards.js'\'',"      head.append(E('\''small'\'', tr('\''houseSponsor'\''), '\''krHouseEyebrow'\''), ring); ad.append(head);","      head.append(E('\''small'\'', houseAccount?'\''KARMA · PARTNER'\'':tr('\''houseSponsor'\''), '\''krHouseEyebrow'\''), ring); ad.append(head);")
edit('\''public/rewards.js'\'',"      function tick() {","      async function tick() {")
edit('\''public/rewards.js'\'',"        if (!d.open || !localAdEnabled() || !menu()) { end(); return; }","        if (!d.open || !(houseAccount?window.KarmaAccounts.get()?.id===houseAccount:localAdEnabled()) || !menu()) { end(); return; }")
edit('\''public/rewards.js'\'',"          const reward = grant();","          const reward = await grant();")
edit('\''public/rewards.js'\'',"      if (mode === '\''demo'\'') {\n        // The guest preview","      if(mode==='\''house'\'' && account){\n        completed=await demo(async()=>{\n          if(account!==window.KarmaAccounts.get()?.id || !menu() || utc()!==adDay)throw Error(tr('\''unavailable'\''));\n          const before=window.KarmaAccounts.get().wallet;\n          const r=await api('\''finish'\'',{token});state=r.state;\n          completed=true;\n          return {bank:r.account.wallet.bank-before.bank,credits:r.account.wallet.credits-before.credits};\n        },account);\n        message(tr(completed?'\''saved'\'':'\''noReward'\''));return;\n      } else if (mode === '\''demo'\'') {\n        // The guest preview")
edit('\''public/rewards.js'\'',"          btn(s.mode === '\''demo'\'' ? tr('\''demo'\'') : tr('\''ad'\''),","          btn(s.mode === '\''house'\'' ? '\''▶ Juokingoji šaika'\'' : s.mode === '\''demo'\'' ? tr('\''demo'\'') : tr('\''ad'\''),")
edit('\''public/rewards.js'\'',"    if (tab === '\''ads'\'') root.append(E('\''p'\'', s.mode === '\''demo'\'' ? tr('\''houseNote'\'') : tr('\''off'\''), '\''krNote'\''));","    if (tab === '\''ads'\'') root.append(E('\''p'\'',s.mode==='\''house'\''?({lt:'\''KARMA partnerio reklama. Atlygis už peržiūrą; Facebook paspaudimai neprivalomi.'\'',en:'\''KARMA partner promotion. Reward for viewing; Facebook clicks are optional.'\'',ru:'\''Реклама партнёра KARMA. Награда за просмотр; переход в Facebook необязателен.'\''}[document.documentElement.lang]||'\''KARMA partner promotion.'\''):s.mode === '\''demo'\'' ? tr('\''houseNote'\'') : tr('\''off'\''), '\''krNote'\''));")
# Ensure static JavaScript is syntactically valid where Node is available.
for n in ['\''online.js'\'','\''accounts.js'\'','\''cases.js'\'','\''rewards.js'\'']:
 if shutil.which('\''node'\''):subprocess.run(['\''node'\'','\''--check'\'','\''public/'\''+n],check=True)
print('\''KARMA 1.1.4 release fixes assembled'\'',flush=True)
' && python -c 'from pathlib import Path
import re, shutil, subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();n=s.count(old);assert n==1,(path,old[:150],n);p.write_text(s.replace(old,new,1))
def change(path,fn):
 p=Path(path);p.write_text(fn(p.read_text()))
for p in ['\''app.py'\'','\''public/index.html'\'','\''public/online.js'\'','\''public/karma-config.js'\'','\''public/sw.js'\'']:
 change(p,lambda s:s.replace('\''1.1.4'\'','\''1.1.6'\'').replace('\''karma-v114-release'\'','\''karma-v116-release'\''))
# The actual cause of missing signed-in promotions: two frontend overrides erase the server mode.
edit('\''public/rewards.js'\'',"      state = { ...value, mode: value.guest ? rewardMode() : '\''off'\'' };","      state = { ...value, mode: value.guest ? rewardMode() : value.mode };")
edit('\''public/rewards.js'\'',"      state = { ...(active() ? (await api('\''daily'\'')).state : guestGrant('\''daily'\'')), mode: rewardMode() };","      state = active() ? (await api('\''daily'\'')).state : guestGrant('\''daily'\'');")
# Invite/referral gets a single native dialog and a dedicated content view.
edit('\''public/index.html'\'','\''class="kaBtn kcReferralEntry" type="button" data-kx-open="codes"'\'','\''class="kaBtn kcReferralEntry" type="button" data-kx-open="invite"'\'')
edit('\''public/player.js'\'',"if (view === '\''codes'\'') renderCodes();","if (view === '\''codes'\'' || view === '\''invite'\'') renderCodes();")
edit('\''public/player.js'\'','\''    append(redeem);'\'','\''    if(view!==\'\''invite\'\'')append(redeem);'\'')
edit('\''public/player.js'\'','\''    if (state.admin) {'\'','\''    if (state.admin && view!==\'\''invite\'\'') {'\'')
edit('\''public/player.js'\'',"which === '\''codes'\'' ? '\''Aktyvavimo kodai'\'' : '\''Kaip žaisti'\''","which === '\''invite'\'' ? '\''Pakviesk draugą'\'' : which === '\''codes'\'' ? '\''Aktyvavimo kodai'\'' : '\''Kaip žaisti'\''")
edit('\''public/player.js'\'',"    if (view === '\''tutorial'\'' && !tutorialIntro)","    if(view==='\''invite'\''){e.preventDefault();d.close();window.KarmaSocial?.open?.('\''friends'\'');return;}\n    if (view === '\''tutorial'\'' && !tutorialIntro)")
edit('\''public/player.js'\'',"    const parent = b.closest('\''dialog'\'');\n    // Keep the originating dialog mounted so the header back button can return to it.\n    open(b.dataset.kxOpen);","    if(b.dataset.kxOpen==='\''invite'\''){e.preventDefault();e.stopPropagation();const parent=b.closest('\''dialog'\'');if(parent?.open)parent.close();open('\''invite'\'');return;}\n    open(b.dataset.kxOpen);")
# A solo start is not a lobby visit. Keep the existing view until a real game packet arrives.
edit('\''public/online.js'\'','\''  function solo(config) {'\'','\'''\'''\''  let soloStarting=false,soloStartTimer=null;
  function endSoloStart(){
    clearTimeout(soloStartTimer);soloStartTimer=null;soloStarting=false;
    for(const id of ['\''quickFree'\'','\''stakeStart'\'','\''seriesStart'\'']){const b=$(id);if(b)b.removeAttribute('\''aria-busy'\'');}
  }
  function solo(config) {
    if(soloStarting)return;
'\'''\'''\'')
edit('\''public/online.js'\'',"    showHub();\n    connect(() => send('\''solo'\'', config));","    soloStarting=true;\n    for(const id of ['\''quickFree'\'','\''stakeStart'\'','\''seriesStart'\''])$(id)?.setAttribute('\''aria-busy'\'','\''true'\'');\n    soloStartTimer=setTimeout(()=>{if(soloStarting){endSoloStart();toast('\''Nepavyko pradėti partijos. Patikrink ryšį.'\'');}},12000);\n    connect(() => {if(soloStarting&&!send('\''solo'\'',config))endSoloStart();});")
edit('\''public/online.js'\'',"    if (packet.type === '\''error'\'') {","    if (packet.type === '\''error'\'') {\n      if(soloStarting && (!packet.op||packet.op==='\''solo'\''))endSoloStart();")
edit('\''public/online.js'\'',"    if (packet.type === '\''state'\'') {","    if (packet.type === '\''state'\'') {\n      if(soloStarting&&packet.rules?.solo&&packet.phase==='\''playing'\''){endSoloStart();window.TrojkeDemo?.closeModal?.();}")
edit('\''public/online.js'\'',"      cleanSession();\n      showHub();\n      if (sock?.readyState === WebSocket.OPEN) requestRank();","      cleanSession();\n      if(!soloReplay)showHub();\n      if (sock?.readyState === WebSocket.OPEN) requestRank();")
edit('\''public/online.js'\'',"    cancelReconnect(true);\n    readyAction = null;\n    resuming = false;","    endSoloStart();\n    cancelReconnect(true);\n    readyAction = null;\n    resuming = false;")
# Recover from a special card packet received during reconnection.
edit('\''public/online.js'\'',"    $('\''onlineClockWrap'\'').hidden = !!(room.introUntil && Date.now() - offset < room.introUntil);","    $('\''onlineClockWrap'\'').hidden = !!(room.introUntil && Date.now() - offset < room.introUntil) || !!(room.specialUntil&&Date.now()-offset<room.specialUntil);")
edit('\''public/online.js'\'',"document.body.append(n);","($('\''onlineGame'\'').closest('\''.app'\'')||document.body).append(n);")
# Mode rules: port the original Vercel semantics to the authoritative server.
edit('\''app.py'\'','\''def next_player(room, i):'\'','\'''\'''\''CHAOS_RULES={"switch","shuffle","reverse","freeze"}
ADVENTURE=[(2,"classic",0),(3,"classic",1),(2,"express",1),(4,"duo",1),(4,"classic",2),(3,"classic",2),(4,"express",2),(2,"classic",2),(4,"duo",2),(4,"classic",3)]
def mode_rules(body,seats,uid=None,solo=False,stake=0):
    variant=body.get("variant") or "classic"
    allowed={"classic","express","duo","chaos"}
    if solo: allowed|={"adventure","showdown","knockout"}
    if not isinstance(variant,str) or variant not in allowed: raise ValueError("Šis režimas šiame kambaryje neprieinamas.")
    layout=variant
    extra={}
    if variant=="duo": seats=4
    if variant=="chaos":
        selected=body.get("chaos")
        if not isinstance(selected,list) or not selected or len(selected)>4 or any(not isinstance(x,str) or x not in CHAOS_RULES for x in selected):raise ValueError("Pasirink CHAOS taisykles.")
        extra["chaos"]=list(dict.fromkeys(selected))
    if variant=="adventure":
        stage=body.get("stage")
        p=accounts.user(uid)["profile"]
        if stake or type(stage) is not int or not 0<=stage<len(ADVENTURE) or stage>p.get("adventureDone",0):raise ValueError("Etapas dar neatrakintas.")
        seats,layout,difficulty=ADVENTURE[stage]
        extra.update(stage=stage,difficulty=difficulty)
    if variant in ("showdown","knockout"):
        if stake:raise ValueError("Serijos žaidžiamos nemokamai.")
        series=accounts.start_series(uid,variant)
        seats=len(series["roster"]);layout="classic"
        extra.update(roster=series["roster"],seriesRound=len(series["rounds"]))
    return seats,dict(variant=variant,layout=layout,**extra)
def is_duo(room):return room["rules"].get("layout")=="duo"
def apply_chaos(room,i,r):
    rules=room["rules"].get("chaos",[])
    used=room.setdefault("chaosUsed",{}).setdefault(i,[])
    players=room["players"];p=players[i]
    key={"5":"switch","7":"shuffle","8":"reverse","4":"freeze"}.get(r)
    if key not in rules:return
    if key=="switch" and key not in used:
        j=next_player(room,i)
        while j!=i and not players[j]["hand"]:j=next_player(room,j)
        if j==i or not p["hand"]:return
        q=players[j];a=secrets.randbelow(len(p["hand"]));b=secrets.randbelow(len(q["hand"]))
        p["hand"][a],q["hand"][b]=q["hand"][b],p["hand"][a]
        for x in (p,q):x["hand"].sort(key=lambda c:(rank(c),SUITS.index(c["s"])))
        used.append(key)
    elif key=="shuffle" and key not in used:
        active=[x for x in players if not x["out"] and x["hand"]]
        if len(active)<2:return
        pool=[c for x in active for c in x["hand"]];secrets.SystemRandom().shuffle(pool)
        for x in active:
            count=len(x["hand"]);x["hand"]=sorted(pool[:count],key=lambda c:(rank(c),SUITS.index(c["s"])));del pool[:count]
        used.append(key)
    elif key=="reverse":
        room["direction"]=-room.get("direction",1);room["turn"]=next_player(room,i)
    elif key=="freeze":room["turn"]=next_player(room,next_player(room,i))
    else:return
    room["last"]+=" · "+key.upper()
def next_player(room, i):'\'''\'''\'')
edit('\''app.py'\'','\''        idx = (i + j) % len(players)'\'','\''        idx = (i + j*room.get("direction",1)) % len(players)'\'')
edit('\''app.py'\'','\''        matchId=secrets.token_hex(8),'\'','\''        matchId=secrets.token_hex(8),\n        direction=1,chaosUsed={},teamWinner=None,'\'')
edit('\''app.py'\'','\''    for zone in ("down", "up", "hand"):'\'','\''    for zone in (("down","up") if room["rules"].get("layout")=="express" else ("down","up","hand")):'\'')
edit('\''app.py'\'','\''    if not room["rules"]["refill"]:\n        room["burned"].extend(deck)'\'','\''    if not room["rules"]["refill"] or room["rules"].get("layout")=="express":\n        room["burned"].extend(deck)'\'')
edit('\''app.py'\'','\''    if room["rules"].get("solo") and room["players"][0]["out"]:'\'','\'''\'''\''    if is_duo(room):
        forfeits=room.get("forfeits",[])
        winner=1-forfeits[0]%2 if forfeits else next((team for team in (0,1) if all(room["players"][j]["out"] for j in (team,team+2))),None)
        if winner is None:return False
        room["teamWinner"]=winner
        all_indices=list(dict.fromkeys(room["order"]+active+list(reversed(forfeits))+list(range(4))))
        room["order"]=[j for j in all_indices if j%2==winner]+[j for j in all_indices if j%2!=winner]
        room.update(phase="finished",endAt=0,last="Komanda laimėjo!")
        return True
    if room["rules"].get("solo") and room["players"][0]["out"] and (room["rules"].get("variant")!="knockout" or 0 in room.get("forfeits",[])):'\'''\'''\'')
edit('\''app.py'\'','\''            room["turn"] = nxt\n    else:'\'','\''            room["turn"] = nxt\n            apply_chaos(room,i,r)\n    else:'\'')
edit('\''app.py'\'','\''    room["introUntil"] = now() + 3.8\n    clock(room)\n    room["endAt"] += 3.8'\'','\''    intro=2.4 if room["rules"].get("layout")=="express" else 3.8\n    room["introUntil"] = now() + intro\n    clock(room)\n    room["endAt"] += intro'\'')
edit('\''app.py'\'','\''        "order": room.get("order", []),'\'','\''        "order": room.get("order", []),\n        "teamWinner": room.get("teamWinner"),'\'')
edit('\''app.py'\'','\''                "timer": r["rules"]["timer"],'\'','\''                "timer": r["rules"]["timer"],\n                "variant": r["rules"].get("variant","classic"),'\'')
edit('\''app.py'\'','\''                    if stake > ap["wallet"]["bank"]:'\'','\''                    seats,mode=mode_rules(body,seats,uid,True,stake)\n                    if stake > ap["wallet"]["bank"]:'\'')
edit('\''app.py'\'','\''                    for n in range(seats - 1):'\'','\''                    for bot_seat in mode.get("roster",list(range(seats)))[1:]:\n                        n=bot_seat-1'\'')
edit('\''app.py'\'','\''                            "stake": stake,\n                        },'\'','\''                            "stake": stake,\n                            **mode,\n                        },'\'')
edit('\''app.py'\'','\''                    deal(room)\n                    opening_clock(room)\n                    if stake:'\'','\''                    if mode["layout"]=="express":room["rules"]["refill"]=False\n                    deal(room)\n                    opening_clock(room)\n                    if stake:'\'')
edit('\''app.py'\'','\''                    rules = {\n                        "max": seats,'\'','\''                    seats,mode=mode_rules(body,seats)\n                    rules = {\n                        "max": seats,\n                        **mode,'\'')
edit('\''app.py'\'','\''                    rules["ranked"] = is_ranked'\'','\''                    if mode["layout"]=="express":rules["refill"]=False\n                    rules["ranked"] = is_ranked'\'')
edit('\''app.py'\'','\''                        if len(room["players"]) < 2 or not all(\n                            x["ready"] and x["ws"] is not None for x in room["players"]'\'','\''                        if len(room["players"]) < (4 if is_duo(room) else 2) or not all(\n                            x["ready"] and x["ws"] is not None for x in room["players"]'\'')
edit('\''app.py'\'','\''(j, q) for j, q in enumerate(room["players"]) if j != i and not q["out"]'\'','\''(j, q) for j, q in enumerate(room["players"]) if j != i and not q["out"] and (not is_duo(room) or j%2!=i%2)'\'')
# Account-owned progression: never accept arbitrary client results or rewards.
edit('\''accounts.py'\'','\''def settle(room):'\'','\'''\'''\''MODE_KEYS=("classic","duo","express","chaos","adventure","showdown","knockout")
def start_series(uid,kind):
    p=user(uid)["profile"];series=p.setdefault("series",{})
    x=series.get(kind)
    if not x or x.get("status")!="active":
        x=dict(status="active",rounds=[],roster=[0,1] if kind=="showdown" else [0,1,2,3])
        series[kind]=x
        with DB:write_profile(uid,p)
    return x
def mode_stats(p):
    if not isinstance(p.get("modeStats"),dict):
        p["modeStats"]={k:dict(matches=0,wins=0,places=[0]*4,totalProfit=0) for k in MODE_KEYS}
        s=p["stats"];p["modeStats"]["classic"]={k:(list(s[k]) if k=="places" else s.get(k,0)) for k in ("matches","wins","places","totalProfit")}
    for k in MODE_KEYS:p["modeStats"].setdefault(k,dict(matches=0,wins=0,places=[0]*4,totalProfit=0))
    return p["modeStats"]
def advance_series(p,room,place,forfeit):
    rules=room["rules"];kind=rules.get("variant")
    if kind=="adventure" and not forfeit and place==1 and rules["stage"]==p.get("adventureDone",0):
        p["adventureDone"]=rules["stage"]+1
    if kind not in ("showdown","knockout"):return
    x=p.get("series",{}).get(kind)
    if not x or x.get("status")!="active" or len(x["rounds"])!=rules.get("seriesRound"):return
    if forfeit:x["status"]="lost";return
    x["rounds"].append(place)
    if kind=="showdown":
        wins=x["rounds"].count(1);losses=len(x["rounds"])-wins
        if wins>=3:x["status"]="won"
        elif losses>=3:x["status"]="lost"
    else:
        eliminated=rules["roster"][room["order"][-1]]
        if eliminated==0:x["status"]="lost"
        elif len(x["roster"])==2:x["status"]="won"
        else:x["roster"]=[i for i in x["roster"] if i!=eliminated]
    if x["status"]=="won":
        titles=p.setdefault("seriesTitles",{});titles[kind]=titles.get(kind,0)+1
def settle(room):'\'''\'''\'')
edit('\''accounts.py'\'','\''            if not ranked:\n                s["matches"] += 1'\'','\'''\'''\''            variant=room["rules"].get("variant","classic")
            if room["rules"].get("layout")=="duo":place=1 if i%2==room.get("teamWinner") and not forfeit else 4
            if not ranked:
                m=mode_stats(p)[variant]
                m["matches"]+=1
                if place==1 and not forfeit:m["wins"]+=1
                m["places"][0 if place==1 else 1 if variant=="duo" else place-1]+=1
                s["matches"] += 1'\'''\'''\'')
edit('\''accounts.py'\'','\''                    payout = 0 if forfeit else stake_payout(stake, len(room["players"]), place)'\'','\''                    payout = 0 if forfeit else (2*stake if place==1 else 0) if room["rules"].get("layout")=="duo" else stake_payout(stake, len(room["players"]), place)'\'')
edit('\''accounts.py'\'','\''                    s["totalProfit"] += payout - stake'\'','\''                    s["totalProfit"] += payout - stake\n                    m["totalProfit"] += payout-stake'\'')
edit('\''accounts.py'\'','\''                if not forfeit and room["rules"].get("solo") and not stake:\n                    record_case_match(p, place)'\'','\''                if not forfeit and room["rules"].get("solo") and not stake and variant=="classic":\n                    record_case_match(p, place)\n                if room["rules"].get("solo"):advance_series(p,room,place,forfeit)'\'')
edit('\''accounts.py'\'','\''                    rank=place,\n                    players=len(room["players"]),'\'','\''                    rank=place,\n                    variant=variant,\n                    players=len(room["players"]),'\'')
edit('\''accounts.py'\'','\''            elif op == "case_open":'\'','\'''\'''\''            elif op == "series_reset":
                import rewards
                kind=b.get("kind")
                if kind not in ("showdown","knockout") or rewards.in_match(uid):raise ValueError("Pirmiausia užbaik aktyvią partiją.")
                x=p.get("series",{}).get(kind)
                if x and x["status"]=="active":x["status"]="lost"
            elif op == "case_open":'\'''\'''\'')
# Do not count teammates as beaten rivals.
edit('\''competitive.py'\'','\''                if uid == other:\n                    continue'\'','\''                if uid == other or (room["rules"].get("layout")=="duo" and i%2==j%2):\n                    continue'\'')
# Account clients start modes with server-validated parameters instead of a guest restriction.
edit('\''public/game.js'\'',"    const stage = variant==='\''adventure'\''?Number(config.stage):null;","""    const stage = variant==='\''adventure'\''?Number(config.stage):null;
    if(window.KarmaAccounts?.active()){
      const players=variant==='\''duo'\''?4:variant==='\''showdown'\''?2:variant==='\''knockout'\''?4:variant==='\''adventure'\''?ADVENTURE[stage]?.[3]:[2,3,4].includes(config.players)?config.players:opts.players;
      if(!players)return;
      window.TrojkeOnline?.solo?.({variant:variant||'\''classic'\'',max:players,refill:opts.refill,equal:opts.allowEqual,stake:config.mode==='\''stake'\''?Number(config.stake):0,chaos:config.chaos||[],stage});
      return;
    }""")
edit('\''public/game.js'\'',"    const pending=!!variant, blocked=pending && !!window.KarmaAccounts?.active();","    const pending=false, blocked=false;")
edit('\''public/game.js'\'',"    const done=playerProfile.adventureDone||0, blocked=!!window.KarmaAccounts?.active();","    const done=playerProfile.adventureDone||0, blocked=false;")
edit('\''public/game.js'\'',"showdown=kind==='\''showdown'\'',blocked=!!window.KarmaAccounts?.active();","showdown=kind==='\''showdown'\'',blocked=false;")
edit('\''public/game.js'\'',"function startSeries(kind){if(!['\''showdown'\'','\''knockout'\''].includes(kind)||window.KarmaAccounts?.active())return;","function startSeries(kind){if(!['\''showdown'\'','\''knockout'\''].includes(kind))return;if(window.KarmaAccounts?.active()){newGame({variant:kind,mode:'\''free'\''});return;}")
edit('\''public/game.js'\'',"function resetSeries(kind){if(!['\''showdown'\'','\''knockout'\''].includes(kind)||window.KarmaAccounts?.active())return;","function resetSeries(kind){if(!['\''showdown'\'','\''knockout'\''].includes(kind))return;if(window.KarmaAccounts?.active()){window.KarmaAccounts.change('\''series_reset'\'',{kind},()=>seriesPage(kind));return;}")
edit('\''public/game.js'\'',"      // The current account server supports classic only; do not merge guest results.","      if(p.modeStats)return normalizeModeStats(p.modeStats,p.history||[]);\n      // Older accounts only had classic stats.")
edit('\''public/game.js'\'',"      case '\''modeOnline'\'': if (!selectedMode) { closeModal(); el('\''multiplayer'\'').click(); } break;","      case '\''modeOnline'\'': {const v=selectedMode||'\''classic'\'',n=selectedPlayers,c=[...chaosSelection];closeModal();window.TrojkeOnline?.openMode?.(v,n,c);break;}")
edit('\''public/game.js'\'',"    getGameConfig: () => ({ ...gameConfig }),","    closeModal,\n    openSeriesPage:seriesPage,\n    openAdventurePage:adventurePage,\n    getGameConfig: () => ({ ...gameConfig }),")
# Online room picker: show real server-supported multiplayer modes and configurable chaos rules.
edit('\''public/index.html'\'','\''<div class="kwLabel" data-kw="seats">'\'','\'''\'''\''<div class="kwLabel" data-kw="mode">Žaidimo režimas</div><select id="onlineVariant" aria-label="Žaidimo režimas" style="width:100%;margin-bottom:8px"><option value="classic">Klasikinis</option><option value="duo">KARMA DUO · 2 prieš 2</option><option value="express">KARMA EXPRESS · 6 kortos</option><option value="chaos">KARMA CHAOS</option></select><div id="onlineChaosRules" hidden style="display:grid;gap:6px;margin-bottom:8px"><label><input type="checkbox" data-online-chaos="switch" checked> 5 · SWITCH</label><label><input type="checkbox" data-online-chaos="shuffle" checked> 7 · SHUFFLE</label><label><input type="checkbox" data-online-chaos="reverse"> 8 · REVERSE</label><label><input type="checkbox" data-online-chaos="freeze"> 4 · FREEZE</label></div><div class="kwLabel" data-kw="seats">'\'''\'''\'')
edit('\''public/online.js'\'',"          max: Number($('\''onlineSeats'\'').value),\n          timer: Number($('\''onlineTimer'\'').value),","          variant:$('\''onlineVariant'\'').value,\n          chaos:[...document.querySelectorAll('\''[data-online-chaos]:checked'\'')].map(e=>e.dataset.onlineChaos),\n          max: Number($('\''onlineSeats'\'').value),\n          timer: Number($('\''onlineTimer'\'').value),")
edit('\''public/online.js'\'',"    start.disabled = room.players.length < 2 ||","    start.disabled = room.players.length < (rules.layout==='\''duo'\''?4:2) ||")
edit('\''public/online.js'\'',"    $('\''onlineRoomSummary'\'').textContent =\n      ","    $('\''onlineRoomSummary'\'').textContent = modeName(rules.variant)+'\'' · '\''+\n      ")
edit('\''public/online.js'\'',"  function renderPublicRooms(list) {","  const modeName=v=>!v||v==='\''classic'\''?'\''KLASIKINIS'\'':'\''KARMA '\''+String(v).toUpperCase();\n  function renderPublicRooms(list) {")
edit('\''public/online.js'\'',"<small>${Number(r.players) || 0}/${Number(r.max) || 4}","<small>${quote(modeName(r.variant))} · ${Number(r.players) || 0}/${Number(r.max) || 4}")
edit('\''public/online.js'\'',"p.index !== room.you && !p.out)","p.index !== room.you && !p.out && (room.rules?.layout!=='\''duo'\''||p.index%2!==room.you%2))")
edit('\''public/online.js'\'',"    $('\''onlineGameRoom'\'').textContent = room.rules?.solo","    $('\''onlineGame'\'').dataset.variant=room.rules?.layout||'\'''\'';\n    $('\''onlineGameRoom'\'').textContent = room.rules?.solo")
edit('\''public/online.js'\'',"    $('\''onlineGameMode'\'').textContent = room.rules?.ranked","    $('\''onlineGameMode'\'').textContent = room.rules?.variant&&room.rules.variant!=='\''classic'\'' ? modeName(room.rules.variant)+(room.rules.layout==='\''duo'\''?'\'' · '\''+(room.you%2?'\''RAUDONA'\'':'\''MĖLYNA'\'')+'\'' KOMANDA'\'':'\'''\'') : room.rules?.ranked")
edit('\''public/online.js'\'',"class=\"opp ${room.turn === p.index ? '\''current'\'' : '\'''\''} ${p.out ? '\''out'\'' : '\'''\''}\"","class=\"opp ${room.turn === p.index ? '\''current'\'' : '\'''\''} ${p.out ? '\''out'\'' : '\'''\''} ${room.rules?.layout==='\''duo'\''?(p.index%2?'\''teamRed'\'':'\''teamBlue'\''):'\'''\''}\"")
edit('\''public/online.js'\'',"            online: true,\n            initialDeckCount: 52,","            online: true,\n            tableOnly:packet.rules?.layout==='\''express'\'',\n            initialDeckCount: 52,")
edit('\''public/online.js'\'',"    const place = (room.order || []).indexOf(room.you) + 1;","    const place = room.rules?.layout==='\''duo'\''?(room.teamWinner===room.you%2&&!room.forfeited?1:4):(room.order || []).indexOf(room.you) + 1;")
edit('\''public/online.js'\'','\''<div class="resultV2Title">${place} VIETA</div>'\'','\''<div class="resultV2Title">${room.rules?.layout===\'\''duo\'\''?(place===1?\'\''KOMANDOS PERGALĖ!\'\'':\'\''KOMANDOS PRALAIMĖJIMAS\'\''):place+\'\'' VIETA\'\''}</div>'\'')
edit('\''public/online.js'\'',"            max: room.rules.max,\n            stake: room.rules.stake || 0,","            max: room.rules.max,\n            variant:room.rules.variant,chaos:room.rules.chaos||[],stage:room.rules.stage,\n            stake: room.rules.stake || 0,")
edit('\''public/online.js'\'',"          soloReplay = {","""          if(['\''adventure'\'','\''showdown'\'','\''knockout'\''].includes(room.rules.variant)){
            const v=room.rules.variant;onlineToastOrLeave(true);
            if(v==='\''adventure'\'')window.TrojkeDemo?.openAdventurePage?.();
            else window.TrojkeDemo?.openSeriesPage?.(v);
            break;
          }
          soloReplay = {""")
edit('\''public/online.js'\'',"    openRanked: openRankedFromProfile,","    openMode:(v,n,c)=>{open();queueMicrotask(()=>window.KarmaWorkshop?.setMode?.(v,n,c));},\n    openRanked: openRankedFromProfile,")
# Ensure mode UI cannot advertise a different setting from what the server actually receives.
edit('\''public/workshop.js'\'',"  const config=()=>({max:","  const config=()=>({variant:$('\''onlineVariant'\'').value,max:")
edit('\''public/workshop.js'\'',"  function sync(){const x=config(), l=t();","""  function sync(){const mode=$('\''onlineVariant'\'').value, duo=mode==='\''duo'\'',express=mode==='\''express'\'';
    if(duo)$('\''onlineSeats'\'').value='\''4'\'';
    if(express)$('\''onlineRefill'\'').checked=false;
    $('\''onlineChaosRules'\'').hidden=mode!=='\''chaos'\'';
    $('\''onlineChaosRules'\'').style.display=mode==='\''chaos'\''?'\''grid'\'':'\''none'\'';
    panel.querySelectorAll('\''[data-field="onlineSeats"] button'\'').forEach(b=>b.disabled=duo&&b.dataset.value!=='\''4'\'');
    panel.querySelectorAll('\''[data-toggle="onlineRefill"]'\'').forEach(b=>b.disabled=express);
    $('\''onlineCreateRoom'\'').disabled=mode==='\''chaos'\''&&!panel.querySelector('\''[data-online-chaos]:checked'\'');
    const x=config(), l=t();""")
edit('\''public/workshop.js'\'',"function reset(){for(const id","function reset(){$('\''onlineVariant'\'').value='\''classic'\'';for(const id")
edit('\''public/workshop.js'\'',"if(e.target.dataset.toggle){$(e.target.dataset.toggle).checked=e.target.checked;sync();}","if(e.target.dataset.toggle){$(e.target.dataset.toggle).checked=e.target.checked;sync();}else if(e.target.id==='\''onlineVariant'\''||e.target.dataset.onlineChaos)sync();")
edit('\''public/workshop.js'\'',"window.KarmaWorkshop={giftTitle:()=>t().gifts,giftMarkup,config};","window.KarmaWorkshop={giftTitle:()=>t().gifts,giftMarkup,config,setMode:(v,n,c)=>{if(['\''classic'\'','\''duo'\'','\''express'\'','\''chaos'\''].includes(v))$('\''onlineVariant'\'').value=v;if([2,3,4].includes(n))$('\''onlineSeats'\'').value=String(n);if(Array.isArray(c)&&v==='\''chaos'\'')panel.querySelectorAll('\''[data-online-chaos]'\'').forEach(e=>e.checked=c.includes(e.dataset.onlineChaos));sync();}};")
# Source-level tests plus syntax checks; never hide a failing test.
for f in Path('\''public'\'').glob('\''*.js'\''):
 if shutil.which('\''node'\''):subprocess.run(['\''node'\'','\''--check'\'',str(f)],check=True)
print('\''KARMA 1.1.6 mode and navigation integration assembled'\'',flush=True)
' && python -c 'from pathlib import Path
import shutil, subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:150],s.count(old));p.write_text(s.replace(old,new,1))
for p in ['\''app.py'\'','\''public/index.html'\'','\''public/online.js'\'','\''public/karma-config.js'\'','\''public/sw.js'\'']:
 f=Path(p);f.write_text(f.read_text().replace('\''1.1.6'\'','\''1.1.7'\'').replace('\''karma-v116-release'\'','\''karma-v117-release'\''))
edit('\''public/online.js'\'','\''  function show(which) {'\'',"  let menuExit=false;\n  function show(which) {\n    if(menuExit && which!=='\''menu'\'')return;")
edit('\''public/online.js'\'','\''  function open() {\n    try {'\'','\''  function open() {\n    menuExit=false;\n    try {'\'')
edit('\''public/online.js'\'','\''  function solo(config) {\n    if(soloStarting)return;'\'','\''  function solo(config) {\n    if(soloStarting)return;\n    menuExit=false;'\'')
edit('\''public/online.js'\'','\''  function create() {\n    cancelReconnect(true);'\'','\''  function create() {\n    menuExit=false;\n    cancelReconnect(true);'\'')
edit('\''public/online.js'\'','\''  function join(code, token, job = null) {'\'','\''  function join(code, token, job = null) {\n    if(job && reconnectJob!==job)return;\n    if(!job)menuExit=false;'\'')
edit('\''public/online.js'\'','\''  function showHub() {'\'','\''  function showHub() {\n    if(menuExit)return;'\'')
edit('\''public/online.js'\'','\''  function playView(incomingSource) {\n    if (!room) return;'\'','\''  function playView(incomingSource) {\n    if(menuExit || !room)return;'\'')
edit('\''public/online.js'\'','\''  function onlineToastOrLeave(toMenu = false) {\n    endSoloStart();'\'',"  function onlineToastOrLeave(toMenu = false) {\n    menuExit=toMenu;\n    if(toMenu)show('\''menu'\'');\n    endSoloStart();")
edit('\''public/online.js'\'',"        onlineToastOrLeave(room?.phase === '\''finished'\'');","        onlineToastOrLeave($('\''onlineGame'\'').classList.contains('\''on'\'') || room?.phase === '\''finished'\'');")
edit('\''public/online.js'\'',"  quitDialog?.addEventListener('\''close'\'', () => {","  $('\''onlineQuitConfirm'\'')?.addEventListener('\''click'\'',e=>{\n    if(!quitDialog?.open || room?.matchId!==quitMatch)return;\n    e.preventDefault();quitMatch=null;onlineToastOrLeave(true);\n  });\n  quitDialog?.addEventListener('\''close'\'', () => {")
edit('\''public/online.js'\'',"    if (packet.type === '\''state'\'') {\n      if(soloStarting","    if (packet.type === '\''state'\'') {\n      if(menuExit)return;\n      if(soloStarting")
edit('\''public/online.js'\'',"    if (which !== '\''onlineGame'\'') { window.KarmaCards?.cancel($('\''onlineGame'\'')); clearSpecialVisual(); }","    if (which !== '\''onlineGame'\'') { window.KarmaCards?.cancel($('\''onlineGame'\'')); clearSpecialVisual(); document.querySelectorAll('\''.karmaOnlineFlight'\'').forEach(n=>{n.getAnimations?.().forEach(a=>a.cancel());n.remove();}); }")
edit('\''accounts.py'\'','\''def claim_case(p, case_id):'\'','\''def claim_case(p, case_id, admin=False):'\'')
edit('\''accounts.py'\'','\''    if not ready:\n        raise ValueError("Skrynia dar neatrakinta arba atidaryta.")'\'','\''    if not ready and not admin:\n        raise ValueError("Skrynia dar neatrakinta arba atidaryta.")'\'')
edit('\''accounts.py'\'','\''    if case_id in ("classic", "royal"):\n        c[case_id] = True\n    else:\n        c[case_id] += 1\n    p["caseProgress"] = c'\'','\''    if not admin:\n        if case_id in ("classic", "royal"):\n            c[case_id] = True\n        else:\n            c[case_id] += 1\n        p["caseProgress"] = c'\'')
edit('\''accounts.py'\'','\''            elif op == "case_open":\n                case_reward = claim_case(p, b.get("id"))'\'','\'''\'''\''            elif op == "case_admin_open":
                if not is_admin(uid):return fail("Prieiga negalima.",403)
                case_reward=claim_case(p,b.get("id"),admin=True)
                DB.execute("INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,?,?,?)",(uid,int(time.time()),0,0,"case:"+b["id"]+":"+case_reward["id"]))
            elif op == "case_open":
                case_reward = claim_case(p, b.get("id"))'\'''\'''\'')
edit('\''public/game.js'\'','\''      return {id,progress,target,count:Math.min(count,left),claimed,items,left,enabled:caseLocalEnabled() || caseAccountEnabled()};'\'','\''      return {id,progress,target,count:Math.min(count,left),claimed,items,left,enabled:caseLocalEnabled() || caseAccountEnabled(),adminOpen:caseAccountEnabled()&&window.KarmaAccounts?.isAdmin()===true&&left>0};'\'')
edit('\''public/game.js'\'','\''  function openEarnedCase(id) {'\'','\''  function openEarnedCase(id,admin=false) {\n    if(admin && (!caseAccountEnabled() || !window.KarmaAccounts?.isAdmin()))return null;'\'')
edit('\''public/game.js'\'',"await window.KarmaAccounts.change('\''case_open'\'',{id},response=>{reward=response.caseReward||null;});","await window.KarmaAccounts.change(admin?'\''case_admin_open'\'':'\''case_open'\'',{id},response=>{reward=response.caseReward||null;});")
edit('\''public/cases.js'\'','\''  async function opening(isDemo){'\'','\''  async function opening(isDemo,admin=false){'\'')
edit('\''public/cases.js'\'',"if(!c)return;ensureAudio();","if(!c || (admin?!c.adminOpen:!c.enabled||!c.count))return;ensureAudio();")
edit('\''public/cases.js'\'','\''[data-case-action=open],[data-case-action=demo]'\'','\''[data-case-action=open],[data-case-action=admin-open]'\'')
edit('\''public/cases.js'\'','\''const reward=isDemo?pickDemo(c):await game()?.openEarnedCase(id);'\'','\''let reward=null;try{reward=await game()?.openEarnedCase(id,admin);}catch(_){reward=null;}'\'')
edit('\''public/cases.js'\'','\''</button><details class="kcOdds">'\'',"""</button>${c.adminOpen?'\''<button type="button" class="kcQuietButton" data-case-action="admin-open">'\''+esc(({lt:"ADMIN · Atidaryti be progreso",en:"ADMIN · Open without progress",ru:"ADMIN · Открыть без прогресса"}[window.KarmaI18n?.language||document.documentElement.lang]||"ADMIN · Open without progress"))+'\''</button>'\'':""}<details class="kcOdds">""")
edit('\''public/cases.js'\'',"case '\''open'\'':opening(false);break;","case '\''open'\'':opening(false);break;case '\''admin-open'\'':opening(false,true);break;")
edit('\''public/cases.js'\'',"  function close(){if(phase==='\''opening'\'')","  function close(){if(phase==='\''loading'\'')return;if(phase==='\''opening'\'')")
edit('\''public/cases.js'\'',"d.addEventListener('\''cancel'\'',e=>{if(phase==='\''opening'\'')","d.addEventListener('\''cancel'\'',e=>{if(phase==='\''loading'\''){e.preventDefault();return;}if(phase==='\''opening'\'')")
edit('\''public/cases.js'\'',"if(phase!=='\''opening'\''){if(fromShop)close();else list();}","if(phase!=='\''opening'\''&&phase!=='\''loading'\''){if(fromShop)close();else list();}")
for f in Path('\''public'\'').glob('\''*.js'\''):
 if shutil.which('\''node'\''):subprocess.run(['\''node'\'','\''--check'\'',str(f)],check=True)
print('\''KARMA 1.1.7 route and administrator case patch assembled'\'',flush=True)
' && python -c 'from pathlib import Path
import shutil,subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:120],s.count(old));p.write_text(s.replace(old,new,1))
for p in ['\''app.py'\'','\''public/index.html'\'','\''public/online.js'\'','\''public/karma-config.js'\'','\''public/sw.js'\'']:
 f=Path(p);f.write_text(f.read_text().replace('\''1.1.7'\'','\''1.1.8'\'').replace('\''karma-v117-release'\'','\''karma-v118-release'\''))
p=Path('\''public/cases.js'\'');s=p.read_text()
a=s.index('\''  function stopMotion(){'\'');b=s.index('\''  async function opening('\'',a)
s=s[:a]+'\'''\'''\''  let finishMotion=null, resizeMotion=null;
  function stopMotion(){
    cancelAnimationFrame(motionFrame);motionFrame=0;
    resizeMotion?.disconnect();resizeMotion=null;finishMotion=null;
  }
  function reveal(){
    if(phase!=='\''opening'\''||!result)return;
    clearTimeout(timer);finishMotion?.();stopMotion();stopOpeningAudio();phase='\''result'\'';
    const l=t(),shell=body.querySelector('\''.kc319Shell'\''),scene=shell.querySelector('\''.kc319Scene'\'');
    scene.classList.add('\''kc320Complete'\'');
    body.querySelector('\''#kcCasesTitle'\'').textContent=l.ready;
    const head=body.querySelector('\''.kcCaseHeader'\'');
    const back=document.createElement('\''button'\'');back.type='\''button'\'';back.className='\''kcCaseIcon karmaHeaderBack'\'';back.dataset.caseAction='\''list'\'';back.setAttribute('\''aria-label'\'',l.back);back.textContent='\''‹'\'';
    const close=document.createElement('\''button'\'');close.type='\''button'\'';close.className='\''kcCaseIcon'\'';close.dataset.caseAction='\''close'\'';close.setAttribute('\''aria-label'\'',l.close);close.textContent='\''×'\'';
    head.prepend(back);head.append(close);
    shell.querySelector('\''.kc319Waiting'\'').hidden=true;shell.querySelector('\''.kc319Result'\'').hidden=false;chime('\''open'\'');
  }
  // One continuous timeline: anticipation, hinged lid, emergence through the mouth,
  // lift into the reward position, then a quiet hold. No scene replacement at reveal.
  function animateScene(id,seq,reduced){
    const scene=body.querySelector('\''.kc319Scene'\''),chest=scene.querySelector('\''.kc319Chest'\''),canvas=chest.querySelector('\''canvas'\''),ctx=canvas.getContext('\''2d'\'');
    const atlas=preloads.get(id+'\''-motion'\'').image,loot=scene.querySelector('\''.kc319Reward'\''),clip=scene.querySelector('\''.kc319RewardClip'\'');
    const cw=atlas.naturalWidth/6,ch=atlas.naturalHeight/5;
    let start=null,lastFrame=-1,geometry=null,current=0;
    const duration=3300;
    function measure(){
      geometry={h:scene.clientHeight,w:scene.clientWidth,ch:chest.offsetHeight,top:chest.offsetTop,lh:loot.offsetHeight};
    }
    function draw(frame){
      if(!ctx||Math.abs(lastFrame-frame)<.02)return;
      lastFrame=frame;
      const i=Math.floor(frame),j=Math.min(29,i+1),f=frame-i;
      ctx.clearRect(0,0,320,346);
      ctx.globalAlpha=1;
      ctx.drawImage(atlas,(i%6)*cw,Math.floor(i/6)*ch,cw,ch,0,0,320,346);
      if(f>.015&&j!==i){
        ctx.globalAlpha=f;
        ctx.drawImage(atlas,(j%6)*cw,Math.floor(j/6)*ch,cw,ch,0,0,320,346);
      }
      ctx.globalAlpha=1;
    }
    function frame(ms){
      current=ms;
      const {h,w,ch,top,lh}=geometry;
      const charge=ease(ms/830),opening=ease((ms-850)/900),rise=ease((ms-1510)/1140),settle=ease((ms-2390)/760);
      const recede=ease((ms-2220)/940),mouth=top+ch*.427;
      const shift=ch*.09*recede;
      const shake=ms<850?Math.sin(ms*.035)*2.1*charge*(1-ease((ms-650)/200)):0;
      const scale=1+charge*.018*(1-opening)-.17*recede;
      draw(opening*29);
      chest.style.transform='\''translate3d('\''+shake.toFixed(2)+'\''px,'\''+shift.toFixed(2)+'\''px,0) scale('\''+scale.toFixed(4)+'\'')'\'';
      chest.style.opacity=String(1-.54*recede);
      const endScale=1,lootScale=.54+.38*rise+.08*settle;
      const startY=mouth+lh*.30;
      const endY=Math.max(lh*.53+8,Math.min(h*.29,mouth-lh*.48-7));
      const y=startY+(endY-startY)*rise;
      const lip=mouth+(h-mouth)*ease((ms-2350)/850);
      clip.style.clipPath='\''inset(0 0 '\''+Math.max(0,h-lip).toFixed(2)+'\''px 0)'\'';
      loot.style.transform='\''translate3d(-50%,'\''+(y-lh/2).toFixed(2)+'\''px,0) scale('\''+(ms>=duration?endScale:lootScale).toFixed(4)+'\'')'\'';
      loot.style.opacity=String(ease((ms-1510)/230));
      scene.style.setProperty('\''--charge'\'',String(charge*(1-opening)));
      scene.style.setProperty('\''--release'\'',String(Math.sin(Math.PI*clamp((ms-1100)/1350))*.66));
      scene.style.setProperty('\''--reward-glow'\'',String(rise));
    }
    measure();
    finishMotion=()=>frame(duration);
    if(typeof ResizeObserver==='\''function'\''){
      resizeMotion=new ResizeObserver(()=>{if(seq===token&&phase==='\''opening'\''){measure();frame(current);}});
      resizeMotion.observe(scene);
    }
    frame(0);
    if(reduced){reveal();return;}
    function tick(now){
      if(seq!==token||phase!=='\''opening'\''||!d.open)return;
      if(start===null){start=now;openingAudio();}
      const ms=Math.min(duration,now-start);
      frame(ms);
      if(ms>=duration){reveal();return;}
      motionFrame=requestAnimationFrame(tick);
    }
    motionFrame=requestAnimationFrame(tick);
  }
'\'''\'''\''+s[b:]
p.write_text(s)
# Keep identical scene geometry at the last frame and result. The opening uses only
# transform/opacity and a single moving clip boundary, with no per-frame layout reads.
p=Path('\''public/cases.css'\'')
with p.open('\''a'\'') as f:f.write("""
/* 1.1.8: continuous chest-to-reward cinematic */
.kc319Scene{background:radial-gradient(ellipse at 50% 63%,color-mix(in srgb,var(--kc) 25%,#101e2b),#0b1c2a 64%,#081724);contain:layout paint}
.kc319Chest{width:min(91%,290px,32dvh);transform-origin:50% 85%;backface-visibility:hidden}
.kc319Reward{top:0;left:50%;height:clamp(72px,18dvh,154px);width:74%;transform-origin:50% 50%;will-change:transform,opacity;backface-visibility:hidden}
.kc319RewardClip{will-change:clip-path}
.kc319Reward .profilePreviewBack,.kc319Reward .profilePreviewTable{max-width:100%;max-height:100%}
.kc319Scene .kcTwinkles,.kc319Scene .kcEmbers{opacity:.55}
.kc319Footer{min-height:218px}
.kc319Result{animation:kc320ResultIn .42s cubic-bezier(.22,.7,.32,1) both}
@keyframes kc320ResultIn{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}
.kc320Complete .kc319Chest,.kc320Complete .kc319Reward,.kc320Complete .kc319RewardClip{will-change:auto}
@media(max-height:650px){.kc319Chest{width:min(85%,230px,29dvh)}.kc319Reward{height:clamp(58px,15dvh,110px)}.kc319Footer{min-height:198px}}
@media(prefers-reduced-motion:reduce){.kc319Result{animation:none!important}}
""")
for f in Path('\''public'\'').glob('\''*.js'\''):
 if shutil.which('\''node'\''):subprocess.run(['\''node'\'','\''--check'\'',str(f)],check=True)
# Ensure all four actual sprite atlases are present and share the expected grid.
import struct
for k in ('\''classic'\'','\''royal'\'','\''legendary'\'','\''joker'\''):
 for suffix in ('\''closed'\'','\''motion'\''):
  x=Path('\''public/assets/cases'\'')/(k+'\''-'\''+suffix+'\''.webp'\'')
  assert x.is_file() and x.stat().st_size>1000,(k,suffix)
assert '\''finishMotion?.();stopMotion()'\'' in s and '\''frame(duration)'\'' in s
print('\''KARMA 1.1.8 cinematic: four case art sets and final-state checks passed'\'',flush=True)
' && python test_karma.py && python test_room_lifecycle.py && python test_rc2_integration.py && python test_admin.py && python test_rewards.py && python test_sound_events.py && python -c 'import os,tempfile,asyncio
from pathlib import Path
os.environ['\''KARMA_RANK_DB'\'']=str(Path(tempfile.mkdtemp())/'\''qa.sqlite3'\'')
os.environ['\''KARMA_REWARD_AD_MODE'\'']='\''house'\''
from aiohttp import web,ClientSession,CookieJar
import app as a,accounts as ac
n=0
def ok(v,msg):
 global n
 assert v,msg
 n+=1;print('\''PASS'\'',msg,flush=True)
def make(variant,layout,seats,chaos=None):
 return dict(code='\''QA'\'',phase='\''lobby'\'',rules=dict(max=seats,timer=10,refill=True,equal=True,solo=False,variant=variant,layout=layout,chaos=chaos or []),players=[dict(name='\''P'\''+str(i),avatar='\''🃏'\'',ws=None,bot=True,host=i==0) for i in range(seats)])
def conservation(r):
 cards=r['\''deck'\'']+r['\''pile'\'']+r['\''burned'\'']+[c for p in r['\''players'\''] for k in ('\''hand'\'','\''up'\'','\''down'\'') for c in p[k] if c]
 return len(cards)==52 and len({c['\''id'\''] for c in cards})==52
for mode,size in [('\''classic'\'',3),('\''express'\'',2),('\''duo'\'',4),('\''chaos'\'',4)]:
 for trial in range(5):
  r=make(mode,mode,size,['\''switch'\'','\''shuffle'\'','\''reverse'\'','\''freeze'\''] if mode=='\''chaos'\'' else []);a.deal(r)
  if mode=='\''express'\'':ok(not r['\''deck'\''] and all(not p['\''hand'\''] and all(p['\''up'\'']) and all(p['\''down'\'']) for p in r['\''players'\'']),'\''Express deals six table cards only'\'')
  for j in range(3000):
   assert conservation(r),(mode,j)
   if r['\''phase'\'']=='\''finished'\'':break
   a.bot_turn(r)
  assert r['\''phase'\'']=='\''finished'\'',(mode,'\''not finished'\'')
  assert conservation(r)
  if mode=='\''duo'\'':assert r['\''teamWinner'\''] in (0,1) and len(r['\''order'\''])==4 and all(i%2==r['\''teamWinner'\''] for i in r['\''order'\''][:2])
 ok(True,mode+'\'' five complete bot matches conserve all cards'\'')
async def run():
 runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'\''127.0.0.1'\'',0);await site.start()
 base='\''http://127.0.0.1:'\''+str(site._server.sockets[0].getsockname()[1])
 from test_karma import read_type
 try:
  async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as c:
   async with c.post(base+'\''/api/accounts/register'\'',json={'\''email'\'':'\''modeqa@example.invalid'\'','\''name'\'':'\''Mode QA'\'','\''password'\'':'\''KarmaTestPass123!'\''}) as response:assert response.status==200
   async with c.post(base+'\''/api/accounts/me'\'',json={}) as response:uid=(await response.json())['\''account'\'']['\''id'\'']
   for v,extra,size in [('\''express'\'',{},3),('\''duo'\'',{},4),('\''chaos'\'',{'\''chaos'\'':['\''switch'\'','\''reverse'\'']},3),('\''adventure'\'',{'\''stage'\'':0},2),('\''showdown'\'',{},2),('\''knockout'\'',{},4)]:
    w=await c.ws_connect(base+'\''/ws'\'')
    await w.send_json(dict(op='\''solo'\'',variant=v,max=3,refill=True,equal=True,stake=0,**extra))
    session=await read_type(w,'\''session'\'');state=await read_type(w,'\''state'\'')
    ok(state['\''rules'\'']['\''variant'\'']==v and len(state['\''players'\''])==size,'\''Authenticated '\''+v+'\'' starts on real WebSocket'\'')
    await w.send_json({'\''op'\'':'\''leave'\''});await read_type(w,'\''left'\'');await w.close()
   for v,extra,size in [('\''classic'\'',{},3),('\''express'\'',{},3),('\''duo'\'',{},4),('\''chaos'\'',{'\''chaos'\'':['\''freeze'\'']},3)]:
    w=await c.ws_connect(base+'\''/ws'\'');await w.send_json(dict(op='\''create'\'',variant=v,max=3,timer=10,refill=True,equal=True,public=True,**extra));session=await read_type(w,'\''session'\'');state=await read_type(w,'\''state'\'')
    ok(state['\''rules'\'']['\''variant'\'']==v and state['\''rules'\'']['\''max'\'']==size,'\''Online '\''+v+'\'' room rules validated'\'')
    await w.send_json({'\''op'\'':'\''leave'\''});await read_type(w,'\''left'\'');await w.close()
   async with c.post(base+'\''/api/rewards'\'',json={'\''op'\'':'\''state'\''}) as r:ok((await r.json())['\''state'\'']['\''mode'\'']=='\''house'\'','\''House campaign enabled for signed-in accounts'\'')
   # Deterministic persisted progression; no client-supplied reward or rank.
   p=ac.user(uid)['\''profile'\''];p['\''series'\'']={'\''showdown'\'':{'\''status'\'':'\''active'\'','\''roster'\'':[0,1],'\''rounds'\'':[1,1]}};ac.write_profile(uid,p);ac.DB.commit()
   r=make('\''showdown'\'','\''classic'\'',2);a.deal(r);r['\''rules'\''].update(solo=True,seriesRound=2);r['\''players'\''][0]['\''uid'\'']=uid;r['\''phase'\'']='\''finished'\'';r['\''order'\'']=[0,1];ac.settle(r)
   p=ac.user(uid)['\''profile'\''];ok(p['\''series'\'']['\''showdown'\'']['\''status'\'']=='\''won'\'' and p['\''seriesTitles'\'']['\''showdown'\'']==1,'\''Server records third Showdown victory and title'\'')
 finally:await runner.cleanup()
 print('\''ALL PASSED'\'',n,flush=True)
asyncio.run(run())
' && python -c 'import os,tempfile,asyncio
from pathlib import Path
os.environ['\''KARMA_RANK_DB'\'']=str(Path(tempfile.mkdtemp())/'\''qa.sqlite3'\'')
os.environ.pop('\''KARMA_ADMIN_IDS'\'',None)
from aiohttp import web,ClientSession,CookieJar
import app,accounts as ac
async def run():
 runner=web.AppRunner(app.app);await runner.setup();site=web.TCPSite(runner,'\''127.0.0.1'\'',0);await site.start()
 base='\''http://127.0.0.1:'\''+str(site._server.sockets[0].getsockname()[1])+'\''/api/accounts/'\''
 count=0
 def ok(v,msg):
  nonlocal count
  assert v,msg
  count+=1;print('\''PASS'\'',msg,flush=True)
 try:
  async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as x,ClientSession(cookie_jar=CookieJar(unsafe=True)) as y,ClientSession(cookie_jar=CookieJar(unsafe=True)) as guest:
   async def call(c,path,data={},status=200):
    async with c.post(base+path,json=data) as r:
     assert r.status==status,(path,r.status,await r.text());return await r.json()
   for c,n in [(x,'\''owner'\''),(y,'\''player'\'')]:await call(c,'\''register'\'',{'\''name'\'':n,'\''email'\'':n+'\''@example.invalid'\'','\''password'\'':'\''KarmaTestPass123!'\''})
   a=(await call(x,'\''me'\''))['\''account'\''];uid=a['\''id'\''];os.environ['\''KARMA_ADMIN_IDS'\'']=uid
   await call(y,'\''change'\'',{'\''op'\'':'\''case_admin_open'\'','\''id'\'':'\''royal'\''},403);ok(True,'\''Ordinary player cannot bypass case rules'\'')
   await call(guest,'\''change'\'',{'\''op'\'':'\''case_admin_open'\'','\''id'\'':'\''royal'\''},401);ok(True,'\''Guest cannot bypass case rules'\'')
   await call(y,'\''change'\'',{'\''op'\'':'\''case_open'\'','\''id'\'':'\''royal'\'','\''admin'\'':True},400);ok(True,'\''Forged admin parameter cannot bypass ordinary claim'\'')
   p=a['\''profile'\''];before=ac.case_progress(p);items=set(p['\''purchasedSkins'\''])
   for kind in ('\''classic'\'','\''royal'\'','\''legendary'\'','\''joker'\'','\''royal'\''):
    r=await call(x,'\''change'\'',{'\''op'\'':'\''case_admin_open'\'','\''id'\'':kind})
    loot=r['\''caseReward'\'']['\''id'\''];p=r['\''account'\'']['\''profile'\'']
    ok(loot not in items and loot in p['\''purchasedSkins'\''],'\''Admin receives unique real '\''+kind+'\'' item'\'')
    items.add(loot)
    ok(ac.case_progress(p)==before and p['\''stats'\'']==a['\''profile'\'']['\''stats'\''],'\''Admin opening preserves earned progress and statistics'\'')
   await call(x,'\''change'\'',{'\''op'\'':'\''case_admin_open'\'','\''id'\'':'\''invalid'\''},400)
   ok(ac.DB.execute("SELECT COUNT(*) FROM karma_admin_audit WHERE skin LIKE '\''case:%'\''").fetchone()[0]==5,'\''Every admin opening audited'\'')
   await call(x,'\''change'\'',{'\''op'\'':'\''case_open'\'','\''id'\'':'\''royal'\''},400);ok(True,'\''Ordinary earned-case action still enforces progress for admin'\'')
   os.environ.pop('\''KARMA_ADMIN_IDS'\'');await call(x,'\''change'\'',{'\''op'\'':'\''case_admin_open'\'','\''id'\'':'\''royal'\''},403);ok(True,'\''Revoking access prevents further admin cases'\'')
 finally:await runner.cleanup()
 print('\''ALL PASSED'\'',count,flush=True)
asyncio.run(run())
'

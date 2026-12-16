"""Final cloud build step. Keep legacy assembly tests isolated from the deployed client."""
from pathlib import Path
import re
import shutil
import subprocess

PUBLIC = Path('public')

def edit(filename, old, new):
    p = Path(filename)
    src = p.read_text()
    if src.count(old) != 1:
        raise RuntimeError(f'{p}: unexpected source for {old[:80]!r}')
    p.write_text(src.replace(old, new, 1))

# Apply the same stage and team decisions as the local game. No hidden cards
# are read when scoring another player, only their public remaining count.
edit('app.py', 'def bot_turn(room):', '''def mode_choice(room, i, legal, choice):
    rules = room["rules"]
    target = next_player(room, i)
    remaining = size(room["players"][target])
    three = next((c for c in legal if c["r"] == "3"), None)
    if rules.get("variant") == "adventure" and room.get("moves", 0) < 120:
        difficulty = rules.get("difficulty", 1)
        if difficulty == 0 and secrets.randbelow(2) == 0:
            choice = secrets.choice(legal)
        if difficulty >= 2:
            group = next((c for c in legal if sum(x["r"] == c["r"] for x in legal) >= 3), None)
            if group:
                choice = group
            elif remaining <= 3:
                choice = three or max(legal, key=rank)
            if difficulty == 3 and three and len(room["pile"]) >= 4:
                choice = three
    if not is_duo(room):
        return choice
    if target % 2 == i % 2:
        safe = [c for c in legal if c["r"] != "3"] or legal
        if remaining <= 3:
            return next((c for c in safe if c["r"] in ("2", "10")), min(safe, key=rank))
        return choice if choice in safe else safe[0]
    if room.get("moves", 0) >= 120:
        return choice
    if three and len(room["pile"]) >= 2:
        return three
    return (three or max(legal, key=rank)) if remaining <= 3 else choice


def bot_turn(room):''')
edit('app.py', '            # Break repetitive exchanges without looking at hidden cards.',
     '            c = mode_choice(room, i, legal, c)\n            # Break repetitive exchanges without looking at hidden cards.')
edit('app.py','        "teamWinner": room.get("teamWinner"),',
'''        "teamWinner": room.get("teamWinner"),
        "chaosUsed": list(room.get("chaosUsed", {}).get(idx, ())),''')
edit('app.py','                            raise ValueError("Reikia bent 2 pasiruošusių žaidėjų")',
'''                            if is_duo(room):
                                raise ValueError("DUO reikia 4 pasiruošusių žaidėjų")
                            raise ValueError("Reikia bent 2 pasiruošusių žaidėjų")''')
# A stale packet must never replace a bot turn with the human timeout penalty.
edit('app.py','                        if room["phase"] == "playing" and room.get("endAt") and now() >= room["endAt"]:',
'''                        if room["phase"] != "playing" or room["turn"] != i:
                            raise ValueError("Dabar ne tavo ėjimas")
                        if room.get("endAt") and now() >= room["endAt"]:''')
# Avoid reloading the account profile and daily tasks for every input.
# Keep the independent session checks on both WebSocket directions.
edit('app.py','                if uid:\n                    ap = accounts.user(uid)',
'''                if uid and op in ("solo", "join", "create", "queue_join"):
                    ap = accounts.user(uid)''')
edit('app.py','        await send(p["ws"], public_view(room, i))',
'''        if p.get("ws") is not None and not p["ws"].closed:
            await send(p["ws"], public_view(room, i))''')
# Compact repeated game states for the same live connection. Always send
# the account on initial join, reconnect, credit changes and settlement.
edit('app.py','    owner = accounts.user(room["players"][idx].get("uid"))',
'''    seat = room["players"][idx]
    uid = seat.get("uid")
    peer = seat.get("ws")
    stamp = (room.get("matchId"), uid)
    compact = (uid and peer is not None and room["phase"] == "playing" and
               getattr(peer, "karma_synced", None) == stamp and
               seat.get("credits") == getattr(peer, "karma_credits", None))
    owner = None
    if compact:
        row = accounts.DB.execute("SELECT credits FROM karma_users WHERE id=?", (uid,)).fetchone()
        compact = row and row[0] == seat["credits"]
    if not compact:
        owner = accounts.user(uid)
        if owner and peer is not None and hasattr(peer, "karma_uid") and room["phase"] == "playing":
            seat["credits"] = peer.karma_credits = owner["wallet"]["credits"]
            peer.karma_synced = stamp''')
# Ensure a manual credit purchase and every paid peek sync the wallet.
edit('app.py','                            await send(ws, public_view(room, i))',
'''                            if uid:
                                ws.karma_synced = None
                            await send(ws, public_view(room, i))''')

game = PUBLIC/'game.js'
online = PUBLIC/'online.js'
workshop = PUBLIC/'workshop.js'
# Team and advanced stage tactics must not override the late game cycle breaker.
rotation = """        if (g.moves >= 60 && valid.length > 1 && Math.random() < 0.2)
          choice = valid[Math.floor(Math.random() * valid.length)];
"""
team = "        if (isDuo()) choice = teamBotChoice(ix, valid, choice);\n"
edit(game, "if(gameConfig.variant==='adventure'){const difficulty=", "if(gameConfig.variant==='adventure' && g.moves<120){const difficulty=")
edit(game, "    if (!ally && g.pile.length >= 2", "    if (!ally && g.moves>=120) return fallback;\n    if (!ally && g.pile.length >= 2")
edit(game,rotation,"")
edit(game,team,team+rotation)
edit(game,'function recordOnlineMatch(place, players, code, ranked = false)',"function recordOnlineMatch(place, players, code, ranked = false, variant = 'classic')")
edit(game,"    addModeResult(p.modeStats,'classic',place);\n    p.history.unshift({ rank: place, players, mode: 'online',",
"""    if (!['classic','duo','express','chaos'].includes(variant)) variant='classic';
    addModeResult(p.modeStats,variant,place);
    p.history.unshift({ rank: place, players, variant, mode: 'online',""")
edit(online,'                room.code,\n                !!room.rules?.ranked,',
'''                room.code,
                !!room.rules?.ranked,
                room.rules?.variant,''')
edit(online,'openMode:(v,n,c)=>{open();','openMode:(v,n,c)=>{if(!queued&&!room)setOnlineMode("casual");open();')
# Do not leave disabled Express/Duo settings behind when switching back.
edit(workshop,"  function sync(){const mode=","  let priorMode=null, priorRefill=true, priorSeats='4';\n  function sync(){const mode=")
edit(workshop,"    if(duo)$('onlineSeats').value='4';",
"""    if(priorMode!==mode){
      if(priorMode==='express')$('onlineRefill').checked=priorRefill;
      if(priorMode==='duo')$('onlineSeats').value=priorSeats;
      if(express)priorRefill=$('onlineRefill').checked;
      if(duo)priorSeats=$('onlineSeats').value;
      priorMode=mode;
    }
    if(duo)$('onlineSeats').value='4';""")
edit(workshop,"function reset(){$('onlineVariant').value='classic';",
"""function reset(){priorMode=null;
    panel.querySelectorAll('[data-online-chaos]').forEach(x=>x.checked=x.defaultChecked);
    $('onlineVariant').value='classic';""")
edit(workshop,"if([2,3,4].includes(n))$('onlineSeats').value=String(n);",
"""if([2,3,4].includes(n)){
    if(priorMode==='duo' && v!=='duo')priorSeats=String(n);
    $('onlineSeats').value=String(n);
  }""")

# Apply the same active Chaos markers to hand, drawer and face-up cards.
edit(online, "  function playView(incomingSource) {", """  function chaosClass(c) {
    if (!c || room.rules?.variant !== 'chaos') return '';
    const action = {'5':'switch','7':'shuffle','8':'reverse','4':'freeze'}[c.r];
    return action && room.rules.chaos?.includes(action) && !room.chaosUsed?.includes(action)
      ? ' chaosSpecial' : '';
  }
  function playView(incomingSource) {""")
edit(online, 'card(you.up[i], `up ${canUp', 'card(you.up[i], `up${chaosClass(you.up[i])} ${canUp')
edit(online,"              `${selected.has(c.id) ? 'selected ' : ''}${active && window.KarmaRules.valid",
            "              `${chaosClass(c)} ${selected.has(c.id) ? 'selected ' : ''}${active && window.KarmaRules.valid")
css = PUBLIC/'card-experience.css'
with css.open('a') as out:
    out.write("""
/* Keep playable green and the selected gold state distinct from Chaos. */
:is(#game,#onlineGame,#handOverlay,#onlineHandOverlay) .playing.chaosSpecial,
:is(#game,#onlineGame) .myHand.karmaFanHand>.playing.chaosSpecial {
  box-shadow:inset 0 0 0 3px #a970e9,0 0 8px #a75df477;
}
:is(#game,#onlineGame,#handOverlay,#onlineHandOverlay) .playing.chaosSpecial.pickable:not(.selected),
:is(#game,#onlineGame) .myHand.karmaFanHand>.playing.chaosSpecial.pickable:not(.selected) {
  outline:2px solid #8edab0;outline-offset:0;
  box-shadow:inset 0 0 0 3px #b279ff,0 0 7px #b15dff66;
}
:is(#onlineGame,#onlineHandOverlay) .playing.chaosSpecial.selected {outline:2px solid #edce88;}
#onlineEnd .sdScore{padding:9px 10px;margin:6px 0;}
#onlineEnd .sdScoreLine strong{font-size:27px;}
#onlineEnd .sdScoreLine small{overflow-wrap:anywhere}
#onlineEnd .onlineEndActions button{height:auto;min-height:44px;}
@media(max-height:680px){#onlineEnd .resultV2Icon{font-size:26px;}#onlineEnd .sdScoreLine strong{font-size:21px}}
""")
# Reuse one scoreboard on both game paths. The online result must come
# from the saved server round, not a local prediction of the winner.
edit(game, 'function seriesResultMarkup(x){','function seriesResultMarkup(x, opponent=g?.players?.[1]?.name || "BOT"){')
edit(game, '<small>${esc(g.players[1].name)}</small>','<small>${esc(opponent)}</small>')
edit(game, '    recordOnlineMatch,', '''    recordOnlineMatch,
    seriesResultMarkup,''')
edit(online, '    const rankDelta = rating ?', '''    const seriesKind = room.rules?.variant;
    const series = room.accountState?.profile?.series?.[seriesKind];
    let seriesScore = '';
    if (!room.savingResult && !room.forfeited && room.rules?.solo &&
        ['showdown','knockout'].includes(seriesKind) &&
        series?.rounds?.length === room.rules.seriesRound + 1) {
      const wins = series.rounds.filter(place => place === 1).length;
      seriesScore = window.TrojkeDemo.seriesResultMarkup(
        {...series,kind:seriesKind,wins,losses:series.rounds.length-wins},room.players[1]?.name);
    }
    const rankDelta = rating ?''')
edit(online,' : endStats}<div class="onlineEndActions">',' : endStats}${seriesScore}<div class="onlineEndActions">')
edit(online, ''''<button class="onlineBtnPrimary" data-online="soloAgain">Žaisti dar kartą</button>' ''',
'''`<button class="onlineBtnPrimary" data-online="soloAgain" ${room.savingResult?'disabled':''}>${seriesScore?'Serijos rezultatai':seriesKind==='adventure'?'Etapai':'Žaisti dar kartą'}</button>` ''')
# A fresh room should not inherit the previous match's selections or tab.
edit(online,"      if (packet.phase !== 'playing' || room?.matchId !== packet.matchId) {",
"""      if (room?.matchId === packet.matchId && room?.moves !== packet.moves && room?.turn === room?.you) {
        selected.clear();
        closeHand();
      }
      if (packet.phase !== 'playing' || room?.matchId !== packet.matchId) {""")
edit(online,"Serverio versija neatitinka žaidimo. Atnaujink Render serverį.","Žaidimas atnaujintas. Baigęs partiją atnaujink puslapį.")
edit(online,"Serverį reikia atnaujinti (","Atnaujink puslapį (")
# Claim tabs first so the previous worker cannot recreate a deleted cache
# during navigation. Only obsolete KARMA caches belong to this origin.
edit(PUBLIC/'sw.js',"""    caches
      .keys()
      .then((keys) =>""","""    self.clients.claim()
      .then(() => caches.keys())
      .then((keys) =>""")
edit(PUBLIC/'sw.js',"""      )
      .then(() => self.clients.claim()),""","""      ),""")
# Normalize legacy query strings too, then require a complete service worker manifest.
version = '1.4.2'
for path in ('app.py','public/index.html','public/online.js','public/karma-config.js','public/sw.js'):
    f=Path(path)
    src=f.read_text()
    assert '1.4.1-rc1' in src, path
    src=src.replace('1.4.1-rc1',version).replace('karma-v141-clean-menu-rc1','karma-v142')
    if f.name=='index.html':
        src=re.sub(r'(\./(?:card-experience\.(?:js|css)|game\.js)\?v=)1\.1\.1(?:-rc2)?',r'\g<1>'+version,src)
    f.write_text(src)
sw=(PUBLIC/'sw.js').read_text()
for url in re.findall(r'(?:src|href)="(\./[^"]+\.(?:js|css)(?:\?[^"]*)?)"',(PUBLIC/'index.html').read_text()):
    assert url in sw and url.endswith('?v='+version),url
if shutil.which('node'):
    for path in PUBLIC.glob('*.js'):
        subprocess.run(['node','--check',str(path)],check=True)
print('KARMA 1.4.2 game, account and cache updates assembled',flush=True)


# During a rolling replacement, the old process may still own the DB.
# Expose an honest 503 and a temporary, self-refreshing transition page;
# do not accept logins, rooms or mutations until exclusive startup finishes.
edit('app.py', 'async def start_tick(app):\n    init_rank_db()', '''async def start_tick(app):
    from karma_db import WriterBusy
    try:
        init_rank_db()
    except WriterBusy:
        if not os.getenv("RENDER") or os.getenv("KARMA_STORAGE") != "postgresql":
            raise
        app["writer_wait"] = asyncio.create_task(await_writer(app))
        return
    init_runtime(app)


def init_runtime(app):
    global runtime_ready
''')
edit('app.py','    app["ticker"] = asyncio.create_task(tick(app))',
'''    runtime_tasks["ticker"] = asyncio.create_task(tick(app))
    runtime_ready = True


runtime_ready = False
runtime_tasks = {}


async def await_writer(app):
    from karma_db import WriterBusy
    print("KARMA waiting for previous writer to exit", flush=True)
    while True:
        await asyncio.sleep(2)
        try:
            init_rank_db()
        except WriterBusy:
            continue
        except Exception:
            log.error("KARMA database reconnection failed during release")
            continue
        try:
            init_runtime(app)
        except Exception:
            RANK_DB.close()
            log.error("KARMA runtime initialization failed during release")
            break
        print("KARMA runtime ready after writer handover", flush=True)
        return
    # Failed initialization stays closed. The health endpoint flags the failure.
    return


@web.middleware
async def startup_guard(request, handler):
    if runtime_ready or request.path == "/health":
        return await handler(request)
    headers = {"Retry-After":"4", "Cache-Control":"no-store"}
    if request.path in ("/", "/index.html"):
        return web.Response(status=503, content_type="text/html", headers=headers,
            text='<!doctype html><html lang="lt"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="4"><title>KARMA</title><body style="background:#0b1c2a;color:#f4dfb2;font:17px system-ui;text-align:center;padding:20vh 20px"><h1>KARMA</h1><p>Žaidimas atnaujinamas. Puslapis atsinaujins automatiškai.</p></body></html>')
    return web.json_response({"error":"Žaidimas atnaujinamas. Netrukus bandyk dar kartą."},status=503,headers=headers)''')
edit('app.py','    app["ticker"].cancel()\n    await app["ticker"]',
'''    global runtime_ready
    runtime_ready = False
    for task in (app.get("writer_wait"), runtime_tasks.pop("ticker", None)):
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass''')
edit('app.py', 'app = web.Application(client_max_size=8192)', 'app = web.Application(client_max_size=8192, middlewares=[startup_guard])')
edit('app.py','    db_ready=RANK_DB is not None and', '    db_ready=runtime_ready and RANK_DB is not None and')

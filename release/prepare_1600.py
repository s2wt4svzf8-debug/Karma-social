"""Social / Competitive, weekly cup and same-tab information screens, after 1.40.0."""
from pathlib import Path
import gzip,re
src=Path('release/v1600')
pub=Path('public')
def part(name):return (src/name).read_text()
def swap(old,new):
    global s
    assert s.count(old)==1,(old[:90],s.count(old))
    s=s.replace(old,new,1)
def save(p):
    p=Path(p)
    out=s.replace('1.40.0','1.60.0').replace('karma-v1400','karma-v1600').encode()
    p.write_bytes(out)
    if p.parent==pub and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(out,mtime=0))

s=Path('app.py').read_text()
swap('    season = seasons.current()\n    try:\n        with RANK_DB:', '''    season = seasons.current()
    cup_week = seasons.cup_week()
    try:
        with RANK_DB:''')
swap('                seasons.record(RANK_DB, account, delta, place == 1, season)', '''                seasons.record(RANK_DB, account, delta, place == 1, season)
                if room.get("autoMatch") and not room["rules"].get("solo"):
                    seasons.record_cup(RANK_DB,cup_week,account,len(room["players"]),place,i in room.get("forfeits",()))''')
save('app.py')
s=Path('seasons.py').read_text()+part('cup.py')
swap('WHERE season<? ORDER BY season DESC LIMIT 24','WHERE season<? AND LENGTH(season)=7 ORDER BY season DESC LIMIT 24')
swap('        past=available,','        past=available,\n        unclaimed=[v for v in open_prizes(uid) if v in available],')
save('seasons.py')
s=Path('social.py').read_text()
swap('        if op == "leaderboard":','''        if op == "cup":
            return ac.respond(seasons.cup_board(uid,b.get("previous") is True))
        if op == "leaderboard":''')
swap('                    "player": p,','''                    "player": p,
                    "modes": public_modes(other),''')
swap('def snapshot(uid):','''def public_modes(uid):
    import json
    row=ac.DB.execute("SELECT profile FROM karma_users WHERE id=?",(uid,)).fetchone()
    if not row:return []
    modes=ac.mode_stats(json.loads(row[0]))
    return [dict(mode=k,played=modes[k]["matches"],wins=modes[k]["wins"])
            for k in ac.MODE_KEYS if modes[k]["matches"]]


def snapshot(uid):''')
swap('    friends.sort(key=', '''    if accepted_players:
        for ticket,other,code,expires in ac.DB.execute(
            "SELECT id,recipient,room,expires FROM karma_invites WHERE sender=? AND expires>?",(uid,t)):
            if (other in accepted_players and valid_room(code,uid) and
                not any(p.get("uid")==other for p in ROOMS[code]["players"])):
                accepted_players[other]["sentInvite"]=dict(id=ticket,expires=expires)
    friends.sort(key=''')
swap('        if op in ("join_invite", "decline_invite"):', '''        if op == "withdraw_invite":
            if not isinstance(other,str):raise ValueError("Netinkamas kvietimas.")
            with db:
                if db.execute("DELETE FROM karma_invites WHERE id=? AND sender=?",(other,uid)).rowcount!=1:
                    raise ValueError("Kvietimas nebegalioja.")
            return ac.respond(snapshot(uid))
        if op in ("join_invite", "decline_invite"):''')
save('social.py')
s=Path('karma_progress.py').read_text()
swap('MILESTONES = {','''MILESTONES = {"veteran": ("games", 50, 300), "clearer": ("burns", 25, 150),''')
swap('for k,(n,xp) in WEEKLY.items()],','''for k,(n,xp) in WEEKLY.items()]+[
                        row("clear5",5,100,data["progress"].get("clear5",0),data["claimed"])],''')
swap('    totals = data["totals"]\n    for k, value', '''    data["progress"]["clear5"]=min(5,data["progress"].get("clear5",0)+counts.get("burns",0))
    totals = data["totals"]
    for k, value''')
swap('if weekly and len(data["claimed"]) == len(WEEKLY):','if weekly and goal["id"] in WEEKLY and all(key in data["claimed"] for key in WEEKLY):')
save('karma_progress.py')

# Full top-level navigation retains the existing no-frame and consent boundaries.
bar='''<header class="kGuide"><nav aria-label="KARMA">
<a data-guide-back href="/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg><span>Atgal</span></a>
<a href="/" class="kgBrand">KARMA<small>THE CARD GAME</small></a>
<a data-guide-exit href="/" aria-label="Uždaryti · Meniu" title="Meniu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M6 18L18 6"/></svg></a>
</nav></header>'''
pages=[*pub.glob('info-*.html'),*Path('.').glob('owner-*.html')]
count=0
for p in pages:
    s=p.read_text()
    if '<a class="brand"' not in s:continue
    owner=p.name.startswith('owner-')
    guide=p.stem.removeprefix('owner-').removeprefix('info-').removesuffix('-display')
    if guide in ('modes','ranked-guide'):
        sections={
            'modes':(
                '<h2>Kaip žaisti turnyrą?</h2><p>Pasirink „Greitas žaidimas“ → „KARMA Events“. „Express Cup“ ir „Chaos Weekend“ žaidžiama dviese, o „Duo Cup“ varžosi dvi poros. Seriją laimi pirmieji du kartus laimėję partiją. Gali žaisti su botais arba perduoti privataus kambario kodą draugams. Tarp etapų visi dalyviai turi patvirtinti kitą partiją. Jei nori žaisti iki iškritimo, rinkis „Knockout“ su botais.</p>',
                '<h2>How do I play a tournament?</h2><p>Open Quick Play → KARMA Events. Express Cup and Chaos Weekend are duels. Duo Cup is for two pairs. The first side to win twice takes the cup. Play against bots or share your private room code with friends. Everyone must confirm the next round. For elimination games against bots, choose Knockout.</p>'),
            'ranked-guide':(
                '<h2>Savaitės taurė</h2><p>Nuo pirmadienio 00.00 UTC įskaitomos pirmos 10 užbaigtų „Ranked“ partijų su automatiškai parinktais varžovais. Už pirmą vietą gauni 6 taškus, už paskutinę arba pasitraukimą – 0. Žaidžiant trise antra vieta verta 3 taškų. Žaidžiant keturiese antra vieta verta 4, trečia – 2 taškų. Surinkus po lygiai, aukščiau atsiduria daugiau kartų laimėjęs žaidėjas. Jei ir pergalių po lygiai, žaidėjai dalijasi vietą. Taurės taškai skaičiuojami atskirai nuo RP.</p>',
                '<h2>Weekly Cup</h2><p>The first ten Ranked matchmaking results count each week, starting Monday at midnight UTC. A win scores 6 points. Last place or leaving scores 0. Second place scores 3 at a table of three. At a table of four, second scores 4 and third scores 2. Wins break ties, then players share the rank. Cup points are separate from RP.</p>')}
        for language,section in zip(('lt','en'),sections[guide]):
            end=s.index('</article>',s.index(f'<article id="{language}"'))
            s=s[:end]+section+s[end:]
    header=bar.replace('data-guide-back href="/"','data-guide-back href="/#owner-ads"') if owner else bar
    s,n=re.subn('<header>.*?</header>',header,s,count=1,flags=re.S)
    assert n==1
    swap('</head>','<style>'+part('header.css')+'</style></head>')
    if not owner:swap('</body>','<script>'+part('header.js')+'</script></body>')
    save(p)
    count+=1
assert count==25,count
for name in ['index.html','sw.js','karma-config.js','online.js','dialog-back.js','game.js','accounts.js','cases.js','rewards.js']:
    p=pub/name
    s=p.read_text()
    if name=='index.html':
        swap('<button type="button" id="kcSeasonOpen"', '''<button type="button" id="kcCupOpen" data-no-i18n class="onlineBtnSecondary">Savaitės taurė</button><button type="button" id="kcSeasonOpen"''')
    if name in ('index.html','cases.js','game.js'):
        s=s.replace(' target="_blank" rel="noopener"','').replace(' ↗',' ›')
    if name=='accounts.js':
        swap("a.target='_blank';","a.target='_self';")
        swap("label+' ↗︎'","label+' ›'")
    if name=='rewards.js':
        swap("guide.target='_blank';","guide.target='_self';")
        s=s.replace("+' ↗','koGuide'","+' ›','koGuide'")
    if name=='online.js':
        swap('    restoring:()=>!!reconnectJob?.automatic,','    searching:()=>queued || pendingRankQueue,\n    restoring:()=>!!reconnectJob?.automatic,')
    if name=='dialog-back.js':s+='\n'+part('return.js')
    save(p)

s=Path('app.py').read_text()
swap('def mode_rules(body,seats,uid=None,solo=False,stake=0):',part('events.py')+'\n\ndef mode_rules(body,seats,uid=None,solo=False,stake=0):')
swap('    layout=variant\n    extra={}', '''    if body.get("event") is not None:
        return event_rules(body,variant,uid,solo,stake)
    layout=variant
    extra={}''')
swap('    room.pop("competitiveRecorded", None)\n    room.pop("emptySince", None)', '''    if room["rules"].get("event"):
        rules=room["rules"]
        rules.update(refill=rules["layout"]!="express",equal=True)
        if max(rules["cupScore"])>=2:rules["cupScore"]=[0,0]
    room.pop("competitiveRecorded", None)
    room.pop("emptySince", None)''')
swap('        room["settlementAttemptAt"] = now()', '''        score_event(room)
        room["settlementAttemptAt"] = now()''')
swap('def reset_lobby(room):','''def reset_lobby(room):
    if room["rules"].get("event"):room["rules"]["cupScore"]=[0,0]''')
save('app.py')
s=Path('accounts.py').read_text()
swap('            if not forfeit:\n                karma_progress.record', '''            event=room["rules"].get("event")
            if event:
                mine,other=room["rules"]["cupScore"][::1 if i%2==0 else -1]
                won=mine==2 and not forfeit
                if room["rules"].get("solo"):
                    p.setdefault("cups",{})[event]=dict(score=[mine,other],
                        status="lost" if forfeit or other==2 else "won" if won else "active")
                if won:
                    titles=p.setdefault("cupTitles",{})
                    titles[event]=titles.get(event,0)+1
            if not forfeit:
                karma_progress.record''')
save('accounts.py')

p=pub/'game.js'
s=p.read_text()
a=s.index('  function eventsPage(){')
s=s[:a]+part('events.js')+s[s.index('  function seriesPage(kind){',a):]
swap("      case 'eventKnockout':", """      case 'eventDuo':cupPage('duo');break;
      case 'eventChaos':cupPage('chaos');break;
      case 'eventExpress':cupPage('express');break;
      case 'eventWeekly':window.KarmaCompetitive.cup();break;
      case 'cupBots': {
        const k=btn.dataset.cup;
        if(Object.hasOwn(cupNames,k))newGame({mode:'free',event:k,variant:k,players:k==='duo'?4:2,chaos:k==='chaos'?cupRules:[]});
        break;
      }
      case 'cupFriends':{
        const k=btn.dataset.cup;
        if(Object.hasOwn(cupNames,k)&&window.TrojkeOnline.startCup(k))closeModal();
        break;
      }
      case 'eventKnockout':""")
swap("      restored.series=normalizeSeries(src.series);","""      restored.cups={};restored.cupTitles={};
      for(const k of ['duo','express','chaos']){
        const x=src.cups?.[k];
        if(Array.isArray(x?.score)&&x.score.length===2&&x.score.every(n=>[0,1,2].includes(n))&&
          ['active','won','lost'].includes(x.status))restored.cups[k]=x;
        if(Number.isSafeInteger(src.cupTitles?.[k]))restored.cupTitles[k]=src.cupTitles[k];
      }
      restored.series=normalizeSeries(src.series);""")
swap("solo?.({variant:variant||'classic',max:players", "solo?.({event:config.event,variant:variant||'classic',max:players")
swap('    gameConfig = { mode, stake, variant, layout, chaos, stage, players:', '    gameConfig = { event:config.event, mode, stake, variant, layout, chaos, stage, players:')
swap("    if (!opts.refill || layout === 'express')","    if ((!gameConfig.event && !opts.refill) || layout === 'express')")
swap('const can = (c) => window.KarmaRules.valid(c, top(), opts.allowEqual);','const can = (c) => window.KarmaRules.valid(c, top(), gameConfig.event ? true : opts.allowEqual);')
swap("if (opts.refill) while (p.hand.length", "if (gameConfig.event || opts.refill) while (p.hand.length")
swap("const willRefill = opts.refill &&", "const willRefill = (gameConfig.event || opts.refill) &&")
swap("window.KarmaRules.group(cards, top(), opts.allowEqual)", "window.KarmaRules.group(cards, top(), gameConfig.event ? true : opts.allowEqual)")
swap("      if(['showdown','knockout'].includes(c.variant)", """      if(c.event!=null && (!['duo','chaos','express'].includes(c.event) || c.event!==c.variant ||
          c.mode!=='free' || c.players!==(c.event==='duo'?4:2)))throw Error();
      if(['showdown','knockout'].includes(c.variant)""")
swap("    recordOnlineMatch,", """    recordOnlineMatch,
    awardGuestCup(k){
      if(window.KarmaAccounts?.active()||!Object.hasOwn(cupNames,k))return;
      playerProfile.cupTitles||={};
      playerProfile.cupTitles[k]=(playerProfile.cupTitles[k]||0)+1;
      saveProfile();
    },""")
swap('    profileResult.seriesResult=settleSeries(rank);', '    profileResult.seriesResult=gameConfig.event?localCup(gameConfig.event,rank===1):settleSeries(rank);')
swap("  function seriesResultMarkup(x, opponent=g?.players?.[1]?.name || \"BOT\"){","""  function seriesResultMarkup(x, opponent=g?.players?.[1]?.name || "BOT"){
    if(x.score)return cupSummary(x.kind,x.score);""")
swap("      case 'again':\n        if(gameConfig.variant", """      case 'again':
        if(gameConfig.event){const k=gameConfig.event;menu(true);cupPage(k);break;}
        if(gameConfig.variant""")
swap('    forgetPractice();\n    g.ended=true;', '''    if(gameConfig.event)localCup(gameConfig.event,false,true);
    forgetPractice();
    g.ended=true;''')
swap('id="again">${gameConfig.variant===', '''id="again">${gameConfig.event?cxText('Turnyro eiga','Cup progress','Ход турнира'):gameConfig.variant===''')
swap("    localLabel('gameModeLabel',gameConfig.variant===","    localLabel('gameModeLabel',gameConfig.event?cupNames[gameConfig.event]:gameConfig.variant===")
swap('    seriesResultMarkup,','    seriesResultMarkup,cupSummary,cupPage,')
swap("if(g&&!g.ended&&['showdown','knockout'].includes(gameConfig.variant)&&kind==='restart')","if(g&&!g.ended&&(gameConfig.event||['showdown','knockout'].includes(gameConfig.variant))&&kind==='restart')")
swap("if (!g || g.ended || gameConfig.mode !== 'stake')", "if (!g || g.ended || (gameConfig.mode !== 'stake'&&!gameConfig.event))")
swap("if (!force && g && !g.ended && gameConfig.mode === 'stake')","if (!force && g && !g.ended && (gameConfig.mode === 'stake'||gameConfig.event))")
swap('    if (!g || g.ended || (gameConfig.mode', '''    if(g&&!g.ended&&gameConfig.event){
      showModal(cxText('Palikti turnyrą?','Leave cup?','Покинуть турнир?'),
        '<p>'+cxText('Išėjus serija bus pralaimėta.','Leaving forfeits this series.','Выход означает поражение в серии.')+'</p>','confirmQuit');
      return;
    }
    if (!g || g.ended || (gameConfig.mode''')
save(p)
p=pub/'online.js'
s=p.read_text()
swap("      $('onlineQuitInfo').textContent = room.rules.ranked", """      $('onlineQuitInfo').textContent = room.rules.event
        ? window.KarmaJourney.tr('Išėjus serija bus pralaimėta.','Leaving forfeits the whole series.','Выход означает поражение в серии.')
        : room.rules.ranked""")
swap("        receivedResultKey = serial;", """        if(room.rules?.event && !room.forfeited && room.rules.cupScore[room.you%2]===2)
          window.TrojkeDemo.awardGuestCup(room.rules.event);
        receivedResultKey = serial;""")
swap('    inviteFriend(id){', '''    startCup(k){
      if(room || queued || pendingRankQueue || reconnectJob || soloStarting || !['duo','express','chaos'].includes(k)){
        toast(window.KarmaJourney.tr('Pirmiausia užbaik partiją arba paiešką.','Finish the game or search first.','Сначала заверши игру или поиск.'));
        return false;
      }
      menuExit=false;
      setOnlineMode('casual');
      showHub();
      connect(()=>send('create',{...profile(),accountKey:accountKey(),max:k==='duo'?4:2,
        credits:window.TrojkeDemo.getWallet().credits,timer:15,variant:k,event:k,refill:k!=='express',equal:true,public:false}));
      return true;
    },
    inviteFriend(id){''')
swap("  const modeName=v=>","""  const eventName=k=>({duo:'DUO CUP',express:'EXPRESS CUP',chaos:'CHAOS WEEKEND'})[k];
  const modeName=v=>""")
swap("textContent = modeName(rules.variant)+' · '+","textContent = (eventName(rules.event)||modeName(rules.variant))+' · '+")
swap("setLabel('onlineGameMode',room.rules?.variant", """setLabel('onlineGameMode',room.rules?.event ? eventName(room.rules.event)+' · '+(room.you%2?[...room.rules.cupScore].reverse():room.rules.cupScore).join(' : ')+(room.rules.event==='duo'?(room.you%2?' 🔴':' 🔵'):'') : room.rules?.variant""")
swap("    const rankDelta = rating ?", """    if(room.rules?.event && !room.savingResult){
      const score=[...room.rules.cupScore];
      if(room.you%2)score.reverse();
      seriesScore=window.TrojkeDemo.cupSummary(room.rules.event,score);
    }
    const rankDelta = rating ?""")
swap("      case 'soloAgain':","""      case 'soloAgain':
        if(room?.rules?.solo && room.rules.event){
          const k=room.rules.event;
          onlineToastOrLeave(true);
          window.TrojkeDemo.cupPage(k);
          break;
        }""")
swap("window.KarmaJourney.tr('Siūlyti revanšą','Rematch','Реванш')","""room.rules.event?(Math.max(...room.rules.cupScore)===2?window.KarmaJourney.tr('Naujas turnyras','New cup','Новый турнир'):window.KarmaJourney.tr('Kitas etapas','Next round','Следующий этап')):window.KarmaJourney.tr('Siūlyti revanšą','Rematch','Реванш')""")
save(p)
p=pub/'game.js'
s=p.read_text()
swap("'</p>','confirmQuit');","'</p>','confirmQuit');\n      el('confirmQuit').dataset.action='menu';")
save(p)

p=pub/'social.js'
s=p.read_text()
swap("3 savaitės su visais atsiimtais atlygiais","3 savaites atsiimk visus 4 pagrindinius atlygius")
swap("Claim all weekly rewards in 3 weeks","Claim all 4 core rewards in 3 weeks")
swap("Забери все недельные награды за 3 недели","Забери 4 основные награды за каждую из 3 недель")
swap('    debut:[',"""    clear5:['Premija · Sudegink krūvą 5 kartus','Bonus · Burn the pile 5 times','Бонус · Сожги стопку 5 раз'],
    veteran:['Sužaisk 50 partijų','Play 50 games','Сыграй 50 игр'],
    clearer:['Sudegink krūvą 25 kartus','Burn the pile 25 times','Сожги стопку 25 раз'],
    debut:[""")
swap('if(!room() && p.online && !p.activity){',"""if(p.sentInvite)e.append(button(tr('Atšaukti kvietimą','Withdraw invite','Отозвать приглашение'),
          ()=>act('withdraw_invite',{id:p.sentInvite.id},tr('Kvietimas atšauktas.','Invitation withdrawn.','Приглашение отозвано.'))));
        if(!room() && !p.sentInvite && p.online && !p.activity){""")
swap('if (canInvite() && !p.activity)','if (canInvite() && !p.activity && !p.sentInvite)')
save(p)
p=pub/'competitive.js'
s=p.read_text()
swap('let friendsOnly=false;', 'let friendsOnly=false,previousCup=false;')
swap('season, friends:friendsOnly','season, previous:previousCup, friends:friendsOnly')
swap('target,selectedSeason,friendsOnly]', 'target,selectedSeason,friendsOnly,previousCup]')
swap('  function renderBoard(data) {',part('board.js')+'  function renderBoard(data) {')
swap("        season: tr(","        cup: cupLabel(),\n        season: tr(")
swap("      else if (view === 'profile')","      else if(view==='cup')renderCup(data);\n      else if (view === 'profile')")
swap('    root.append(stats);\n    if (p.achievements.length)', '    root.append(stats);\n    profileExtras(data);\n    if (p.achievements.length)')
swap('    renderBoard(data);\n    root.append(reward);',"""    for(const month of data.unclaimed||[]){
      if(month!==data.season)root.append(button(tr('Atsiimti už ','Claim for ','Забрать за ')+month,()=>{selectedSeason=month;load();},'kaBtn primary'));
    }
    if(data.me&&!data.claimed){
      reward.append(E('strong',Math.min(data.me.rankPlayed,5)+' / 5 · '+Math.min(data.me.rp,400)+' / 400 RP'));
    }
    root.append(reward);
    renderBoard(data);""")
swap('    for (const p of data.items) list.append(playerRow(p));',"""    const filter=E('input',null,'kBoardFilter');
    filter.type='search';filter.placeholder=tr('Ieškoti lentelėje','Search this board','Поиск в таблице');
    filter.setAttribute('aria-label',filter.placeholder);
    const rows=data.items.map(playerRow);
    filter.oninput=()=>{
      const q=filter.value.trim().toLocaleLowerCase();
      list.replaceChildren(...rows.filter((row,i)=>data.items[i].name.toLocaleLowerCase().includes(q)||q==='#'+data.items[i].position));
      if(!list.children.length)list.append(E('p',tr('Nerasta','No results','Нет результатов')));
    };
    if(rows.length>1)root.append(filter);
    list.append(...rows);""")
swap('  window.KarmaCompetitive = {',"""  const cupLabel=()=>tr('Savaitės taurė','Weekly Cup','Кубок недели');
  const updateLabel=()=>$('kcCupOpen').textContent=cupLabel();
  window.addEventListener('karma-language-changed',updateLabel);
  updateLabel();
  const cup=()=>{previousCup=false;open('cup');};
  $('kcCupOpen').onclick=cup;
  window.KarmaCompetitive = {
    cup,""")
save(p)
p=pub/'competitive.css'
s=p.read_text()+'\n'+part('style.css')
save(p)

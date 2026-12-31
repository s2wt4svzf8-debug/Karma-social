"""Apply to v1.10.0 only, keeping the existing service worker asset list."""
import gzip, shutil
from pathlib import Path
src=Path("release/v1200")
pub=Path("public")

def save(p,s):
    p.write_text(s)
    if p.parent == pub and p.name != 'sw.js':
        Path(str(p)+".gz").write_bytes(gzip.compress(s.encode(),mtime=0))

def edit(name,*pairs):
    p=Path(name)
    s=p.read_text()
    for before,after in pairs:
        assert s.count(before)==1,(name,before[:72],s.count(before))
        s=s.replace(before,after)
    save(p,s)

for p in [Path("app.py"),*(pub/n for n in ("index.html","online.js","sw.js","karma-config.js"))]:
    s=p.read_text()
    assert "1.10.0" in s
    save(p,s.replace("1.10.0","1.20.0").replace("karma-v1100","karma-v1200"))
shutil.copyfile(src/"progress.py","karma_progress.py")
edit("accounts.py",
     ("import karma_pass\n","import karma_pass\nimport karma_progress\n"),
     ("        profile=json.loads(r[3]),","        profile=(profile := json.loads(r[3])),\n        goals=karma_progress.goals(profile),"),
     ('            elif op == "claim":','''            elif op == "journey":
                karma_progress.claim(p,b,uid)
                achievements(p)
            elif op == "claim":'''),
     ('                karma_pass.earn(p, place, ranked)','''                karma_progress.record(p, room["rules"], place, q.get("accountRound",{}))
                karma_pass.earn(p, place, ranked)'''))
edit("social.py",
     ("def snapshot(uid):",(src/"presence.py").read_text()+"\n\ndef snapshot(uid):\n    live = activity()"),
     ("            accepted_players[other] = player",'''            if other in live:
                player.update(online=True,activity=live[other])
            accepted_players[other] = player'''),
     ('                invites.append({"id": i, "sender": accepted_players[sender], "expires": expires})','''                room = ROOMS[code]
                if not any(p.get("uid")==uid for p in room["players"]):
                    invites.append(dict(id=i, sender=accepted_players[sender], expires=expires,
                                        variant=room["rules"].get("variant","classic"),
                                        seats=len(room["players"]), capacity=room["rules"]["max"]))'''),
     ('        op = b.get("op")','''        op = b.get("op")
        if op == "friends_board":
            return ac.respond(friends_board(uid,b.get("season")))'''),
     ('    uid = ac.identity(request)','''    try:
        b = await request.json()
    except ValueError:
        return ac.fail("Netinkama užklausa.")
    uid = ac.identity(request)'''),
     ('        b = await request.json()\n        op =','        op ='))
edit("app.py",
     ('        "rematchVoted": room["players"][idx]["token"] in room.get("rematchVotes", set()),','''        "rematchVoted": room["players"][idx]["token"] in room.get("rematchVotes", set()),
        "rematchSeats": [i for i,p in enumerate(room["players"]) if p["token"] in room.get("rematchVotes",set())] if room["phase"]=="finished" else [],'''),
     ('                        votes.add(token)','''                        if body.get("cancel") is True:
                            votes.discard(token)
                        else:
                            votes.add(token)'''))
def section(path,start,end,new):
    s=Path(path).read_text()
    i=s.index(start)
    edit(path,(s[i:s.index(end,i)],new))

section("social.py",'                    code = b.get("room")','            return ac.respond(snapshot(uid))',
        '                    invite(uid,other,b.get("room"))\n')
edit("app.py",('''                    await send(ws, {"type": "session", "code": room["code"], "token": token})
                    await broadcast(room)
                elif op == "join":''','''                    if "inviteFriend" in body:
                        try:
                            if not uid or not social.rate(uid):
                                raise ValueError("Pakviesti nepavyko.")
                            with accounts.DB:
                                social.invite(uid,body["inviteFriend"],room["code"])
                        except Exception:
                            ROOMS.pop(room["code"],None)
                            room = token = None
                            raise
                        await send(ws,{"type":"invited"})
                    await send(ws, {"type": "session", "code": room["code"], "token": token})
                    await broadcast(room)
                elif op == "join":'''))
edit(pub/'online.js',
    ('    create,\n    solo,','''    create,
    inviteFriend(id){
      if(room || queued || reconnectJob || !window.KarmaAccounts?.active())return false;
      menuExit=false;
      setOnlineMode("casual");
      showHub();
      connect(()=>send("create",{...profile(),accountKey:accountKey(),max:2,timer:15,
        variant:"classic",refill:true,equal:true,public:false,inviteFriend:id}));
      return true;
    },
    solo,'''),
    ("    if (packet.type === 'state') {","""    if (packet.type === 'invited') {
      toast(window.KarmaJourney.tr('Kvietimas išsiųstas','Invitation sent','Приглашение отправлено'));
      return;
    }
    if (packet.type === 'state') {"""),
    ("send('rematch', { matchId: room?.matchId });","send('rematch', { matchId: room?.matchId, cancel:!!room?.rematchVoted });"),
    ("room.savingResult || room.rematchVoted || room.players.some","room.savingResult || (!room.rematchVoted && room.players.some"),
    ("!p.connected) ? 'disabled' : ''}>\u0024{room.rematchVoted ? 'Laukiama žaidėjų' : 'Siūlyti revanšą'}","!p.connected)) ? 'disabled' : ''}>\u0024{room.rematchVoted ? window.KarmaJourney.tr('Atšaukti balsą','Withdraw vote','Отозвать голос') : window.KarmaJourney.tr('Siūlyti revanšą','Rematch','Реванш')}"),
    ("    if (ranked && rating) {\n      rankInfo",'''    const vote=$('onlineEnd').querySelector('[data-online="rematch"]');
    if(vote && room.rematchVotes){
      const label=document.createElement('small');
      label.className='kjVoters';
      label.textContent='✓ '+(room.rematchSeats||[]).map(i=>room.players[i]?.name).join(' · ');
      vote.before(label);
    }
    if (ranked && rating) {
      rankInfo'''))
edit(pub/"game.js",
     ("  function openDailyQuests() {","""  function openDailyQuests() {
    if(window.KarmaAccounts?.get()?.goals && window.KarmaJourney)return window.KarmaJourney.open();"""),
     ("      `<p>Kiekvienam žaidėjui:",'''      `<button id="kjTrain" class="kaBtn primary" type="button" data-no-i18n>${cxText("Treniruotė su kortomis","Card practice","Тренировка с картами")}</button><p>Kiekvienam žaidėjui:'''),
     ("      case 'menuRules':","""      case 'kjTrain':
        window.KarmaJourney.practice();
        break;
      case 'menuRules':"""))
edit(pub/"social.js",
    ("  const active = () =>",'''  const tr=(...args)=>window.KarmaJourney.tr(...args);
  const active = () =>'''),
    ("    link.className = 'ksProfileLink';","""    link.className = 'ksProfileLink';
    link.setAttribute('data-no-i18n','');
    if(window.KarmaAvatar){
      const icon=E('span',null,'kjAvatar');
      icon.innerHTML=window.KarmaAvatar(p.avatar);
      e.append(icon);
    }"""),
    ("\u0060LEVEL \u0024{p.level} · \u0024{p.rankPlayed >= 5 ? p.rp + ' RP' : 'Nereitinguotas'}\u0060","""`${tr('Lygis','Level','Уровень')} ${p.level} · ${p.rankPlayed >= 5 ? p.rp + ' RP' : tr('Nereitinguotas','Unranked','Без ранга')}`"""),
    ("p.online ? '● Prisijungęs' : '○ Neaktyvus'","""p.activity==='playing'?tr('● Žaidžia','● In game','● В игре'):
        p.activity==='lobby'?tr('● Kambaryje','● In lobby','● В комнате'):
        p.online ? tr('● Prisijungęs','● Online','● В сети') : tr('○ Atsijungęs','○ Offline','○ Не в сети')"""),
    ("    if (mini) mini.textContent = `${state.friends.length} draugai${count ? ' · ' + count + ' nauji' : ''}`;","""    if (mini) mini.textContent=tr('Prisijungę','Online','В сети')+' '+state.friends.filter(p=>p.online).length+'/'+state.friends.length+(count?' · +'+count:'');"""),
    ("    inbox.textContent = `Užklausos", """    inbox.textContent = `${tr('Užklausos','Inbox','Входящие')}"""),
    ("        if (canInvite())","""        if(!room() && p.online && !p.activity){
          e.append(button(tr('Kviesti 1×1','Invite 1v1','Звать 1×1'),()=>{
            if(busy)return;
            if(window.TrojkeOnline?.inviteFriend(p.id)){d.close();return;}
            message(tr('Pirmiausia užbaik aktyvią partiją.','Finish your current game first.','Сначала заверши партию.'));
          },true));
        }
        if (canInvite() && !p.activity)"""),
    ("        const e = row(i.sender);","""        const e = row(i.sender);
        e.querySelector('.ksInfo').append(E('small',i.variant.toUpperCase()+' · '+i.seats+'/'+i.capacity+' · '+tr('iki ','until ','до ')+new Date(1000*i.expires).toLocaleTimeString(window.KarmaI18n?.language||'lt',{hour:'2-digit',minute:'2-digit',second:'2-digit'})));"""),
    ("    if (tab === 'friends')\n      list('Draugai',","""    if(tab==='friends'){
      root.append(button(tr('Draugų reitingas','Friends ranking','Рейтинг друзей'),()=>window.KarmaCompetitive.friends()));
      if(!state.friends.length)root.append(button(tr('Rasti draugą','Find a friend','Найти друга'),()=>{tab='search';paint();$('ksSearch').focus();},true));
    }
    if (tab === 'friends')
      list(tr('Draugai','Friends','Друзья'),"""),
    ("    if (!d.open) d.showModal();\n    paint();","""    if (!d.open) d.showModal();
    const intro=d.querySelector('.kcReferralEntry + p');
    if(intro)intro.textContent=tr('1×1 sukuria privatų klasikinį kambarį. Ėjimui skiriama 15 s. Būseną mato tik draugai.','1v1 creates a private classic room with 15 s turns. Only friends see your status.','1×1 создаёт закрытую классическую комнату. На ход 15 с. Статус видят только друзья.');
    paint();"""))
save(pub/"social.js",(pub/"social.js").read_text()+'\n'+(src/"journey.js").read_text())
save(pub/"social.css",(pub/"social.css").read_text()+'\n'+(src/"journey.css").read_text())
section(pub/"notifications.js","    add(\n      'news:1.0.29',","    return a;","""    const account=window.KarmaAccounts?.get();
    if(account?.goals && window.KarmaJourney){
      for(const track of ['weekly','badges']){
        const ready=window.KarmaJourney.available(account,track);
        if(ready.length)add('goals:'+track+':'+account.goals.week+':'+ready.map(g=>g.id).join(','),
          'reward',track==='weekly'?tr('Savaitės misijos','Weekly missions','Задания недели'):tr('Nauji pasiekimai','New achievements','Новые достижения'),
          '+'+ready.reduce((n,g)=>n+g.xp,0)+' XP',()=>action(()=>window.KarmaJourney.open(track)));
      }
    }
    add('news:1.20.0','news',tr('Treniruotė su kortomis','Card practice','Тренировка с картами'),
      tr('Išbandyk keturis ėjimus be žetonų.','Try four moves without spending chips.','Попробуй четыре хода без фишек.'),
      ()=>action(()=>window.KarmaJourney.practice()));
""")
edit("social.py",('            return ac.respond(seasons.board(uid, b.get("season")))','''            info = seasons.board(uid,b.get("season"))
            if b.get("friends") is True:
                info.update(friends_board(uid,info["season"]))
            return ac.respond(info)'''))
edit(pub/"competitive.js",
    ("  const rankNames = {","""  const tr=(...args)=>window.KarmaJourney.tr(...args);
  let friendsOnly=false;
  const rankNames = {"""),
    ("body: JSON.stringify({ op, id, season }),","body: JSON.stringify({ op, id, season, friends:friendsOnly }),"),
    ("[uid,view,target,selectedSeason]","[uid,view,target,selectedSeason,friendsOnly]"),
    ("api(view,target,selectedSeason)","api(view==='leaderboard' && friendsOnly?'friends_board':view,target,view==='season'?selectedSeason:null)"),
    ("  function renderBoard(data) {","""  function renderBoard(data) {
    const tabs=E('div',null,'kjSwitch');
    for(const [friends,label] of [[false,tr('Pasaulis','World','Мир')],[true,tr('Draugai','Friends','Друзья')]]){
      const b=button(label,()=>{if(friends!==friendsOnly){friendsOnly=friends;load();}});
      b.setAttribute('aria-pressed',String(friends===friendsOnly));
      tabs.append(b);
    }
    root.append(tabs);"""),
    ("    root.append(E('p', `TOP 100 · ${fmt(data.total)} kvalifikaciją baigę žaidėjai`));","""    root.append(E('p',(friendsOnly?'':'TOP 100 · ')+tr('Kvalifikaciją baigė ','Qualified players · ','Прошли отбор · ')+fmt(data.total)));"""),
    ("`${me.rankPlayed} / 5 kvalifikacinių partijų`","me.rankPlayed+' / 5 '+tr('kvalifikacinių partijų','placement games','отборочных игр')"),
    ("      root.append(self);","""      root.append(self);
      const stats=E('div',null,'kjRank');
      const rate=me.rankPlayed?Math.round(me.rankWins*100/me.rankPlayed)+'%':'—';
      stats.append(E('small',tr('Pergalės','Wins','Победы')+' · '+me.rankWins+' / '+me.rankPlayed+' · '+rate));
      const placed=me.rankPlayed>=5, next=200*(1+Math.floor(me.rp/200));
      if(!placed || next<=1200){
        stats.append(window.KarmaJourney.bar(placed?me.rp%200:me.rankPlayed,placed?200:5));
        stats.append(E('small',placed?tr('Iki kitos lygos','Next league','До следующей лиги')+' · '+(next-me.rp)+' RP':tr('Kvalifikacija','Placements','Квалификация')));
      }
      root.append(stats);"""),
    ("    root.append(reward);\n    renderBoard(data);","    renderBoard(data);\n    root.append(reward);"),
    ("    row.setAttribute('aria-label',", """    if(p.id===window.KarmaAccounts?.get()?.id)row.classList.add('kjSelf');
    row.setAttribute('aria-label',"""),
    ("    view = v;", """    if(v!=='profile' && view!=='profile' && !d.open)friendsOnly=false;
    view = v;"""),
    ("    profile: (id) =>", """    friends:()=>{friendsOnly=true;selectedSeason=null;view='season';from=target=null;if(!d.open)d.showModal();load();},
    profile: (id) =>"""),
    ("    title(\n      {","""    $('kcRefresh').textContent=tr('↻ Atnaujinti','↻ Refresh','↻ Обновить');
    $('kcBack').textContent=tr('‹ Atgal','‹ Back','‹ Назад');
    title(
      {"""),
    ("leaderboard: 'Pasaulinis reitingas',","leaderboard: friendsOnly?tr('Draugų reitingas','Friends ranking','Рейтинг друзей'):tr('Pasaulinis reitingas','Global ranking','Мировой рейтинг'),"),
    ("'Iki ' + new Date(data.endAt).toLocaleString('lt-LT'", "tr('Iki ','Until ','До ') + new Date(data.endAt).toLocaleString(window.KarmaI18n?.language||'lt'"),
    (" · LEVEL \u0024{p.level}"," · \u0024{tr('Lygis','Level','Уровень')} \u0024{p.level}"))
def localize(file,strings):
    p=pub/file
    s=p.read_text()
    for line in strings.strip().splitlines():
        lt,en,ru=line.split('|')
        assert repr(lt) in s,lt
        s=s.replace(repr(lt),f'tr({lt!r},{en!r},{ru!r})')
    save(p,s)
localize("competitive.js","""
Ranked sezonai|Ranked seasons|Рейтинговые сезоны
TAVO POZICIJA|YOUR POSITION|ТВОЯ ПОЗИЦИЯ
RANKED · SEZONAS|RANKED · SEASON|РЕЙТИНГ · СЕЗОН
Sezonas|Season|Сезон
Sezonas baigtas|Season ended|Сезон завершён
Sezono apdovanojimas|Season reward|Награда сезона
5 000 žetonų + SEASON GOLD titulas. Reikia bent 5 Ranked partijų ir 400 sezono RP sezono pabaigoje.|Finish the season with 5 ranked games and at least 400 RP for 5,000 chips and the SEASON GOLD title.|Заверши сезон с 5 рейтинговыми играми и минимум 400 RP, чтобы получить 5 000 фишек и титул SEASON GOLD.
Bendras RP ir pasiekimai nesikeičia. Kiekvieną UTC kalendorinį mėnesį sezono RP prasideda nuo 0.|Season RP resets each month at midnight UTC. Lifetime RP and achievements stay with you.|Сезонные RP обнуляются в начале месяца по UTC. Общие RP и достижения сохраняются.
Atlygis atsiimtas|Reward claimed|Награда получена
Atsiimti apdovanojimą|Claim reward|Забрать награду
Reitingas dar tuščias. Sužaisk 5 Ranked partijas, kad patektum į lentelę.|Play 5 ranked games to join the leaderboard.|Сыграй 5 рейтинговых партий, чтобы попасть в таблицу.
Žaidėjo profilis|Player profile|Профиль игрока
Pakviesk draugą|Invite a friend|Пригласи друга
Įkeliama…|Loading…|Загрузка…
Nereitinguotas|Unranked|Без ранга
Bronza|Bronze|Бронза
Sidabras|Silver|Серебро
Auksas|Gold|Золото
Smaragdas|Emerald|Изумруд
Rubinas|Ruby|Рубин
Deimantinis|Diamond|Алмаз
Legenda|Legend|Легенда
LEVEL|LEVEL|УРОВЕНЬ
Ranked pergalių %|Ranked win rate|Победы в рейтинге, %
Ranked partijos|Ranked games|Рейтинговые игры
Paprastos partijos|Casual games|Обычные игры
Paprastos pergalės|Casual wins|Обычные победы
Pasiekimai|Achievements|Достижения
Tarpusavio rezultatai|Head to head|Личные встречи
Paprastos|Casual|Обычные
Tu : varžovas|You vs opponent|Ты и соперник
Skaičiuojama, kas užėmė aukštesnę vietą. Duomenys kaupiami nuo v1.0.20.|Higher finishes since v1.0.20.|Кто занял место выше, начиная с версии 1.0.20.
Prisijunk prie KARMA paskyros, kad matytum tikrus serverio duomenis.|Sign in to see live rankings.|Войди, чтобы увидеть рейтинг.
Prisijungti|Sign in|Войти
Atidaryti KARMA serverį|Open KARMA|Открыть KARMA
""")
localize("social.js","""
Pašalinti|Remove|Удалить
Pakviesti|Invite|Пригласить
Pakvietimas išsiųstas.|Invitation sent.|Приглашение отправлено.
Paieškos rezultatai|Search results|Результаты поиска
Kol kas tuščia.|Nothing here yet.|Здесь пока пусто.
+ Pridėti|+ Add|+ Добавить
Draugas|Friend|Друг
Išsiųsta|Sent|Отправлено
Gauta|Received|Получено
Pakvietimai į partiją|Game invites|Приглашения в игру
Žaisti|Play|Играть
Atmesti|Decline|Отклонить
Priimti|Accept|Принять
Atšaukti|Cancel|Отменить
Gautos draugystės užklausos|Friend requests|Заявки в друзья
Išsiųstos užklausos|Sent requests|Отправленные заявки
Atnaujinta.|Updated.|Обновлено.
""")
edit("accounts.py",('''                q = b.get("id")
                d = daily(uid)''','''                q = b.get("id")
                d = daily(uid)
                if b.get("accountId",uid)!=uid or b.get("day",d["day"])!=d["day"]:
                    raise ValueError("Atnaujink užduočių langą.")'''))
edit(pub/"competitive.js",("  const rankNames = {","  const rankNames = () => ({"),
     ("  };\n  const fmt = (n) => Number(n).toLocaleString('lt-LT');","  });\n  const fmt = (n) => Number(n).toLocaleString(window.KarmaI18n?.language||'lt');"))
save(pub/"competitive.js",(pub/"competitive.js").read_text().replace("rankNames[p.rank]","rankNames()[p.rank]"))
edit(pub/"social.js",
     ("    const intro=d.querySelector('.kcReferralEntry + p');","""    $('ksTitle').textContent=tr('Draugai','Friends','Друзья');
    d.querySelector('[data-ks-tab="friends"]').textContent=tr('Draugai','Friends','Друзья');
    d.querySelector('[data-ks-tab="search"]').textContent=tr('Paieška','Search','Поиск');
    d.querySelector('.kcReferralEntry').textContent=tr('🎁 Pakvietimo kodas','🎁 Referral code','🎁 Код приглашения');
    $('ksRefresh').textContent=tr('↻ Atnaujinti','↻ Refresh','↻ Обновить');
    $('ksSearch').placeholder=tr('Ieškoti žaidėjo','Find player','Найти игрока');
    $('ksSearchForm').querySelector('label').firstChild.textContent=tr('Slapyvardis arba KARMA ID','Nickname or KARMA ID','Имя или KARMA ID');
    $('ksSearchForm').querySelector('button').textContent=tr('Ieškoti','Search','Найти');
    const intro=d.querySelector('.kcReferralEntry + p');"""),
     ("if (confirm('Pašalinti ' + p.name + ' iš draugų?'))","if (confirm(tr('Pašalinti '+p.name+' iš draugų?','Remove '+p.name+' from friends?','Удалить '+p.name+' из друзей?')))"),
     ("'Užklausa išsiųsta.'","tr('Užklausa išsiųsta.','Request sent.','Заявка отправлена.')"),
     ("        d.close();\n        window.TrojkeOnline.join(r.room);","""        d.close();
        if(state){state.invites=state.invites.filter(i=>i.id!==body.id);paint();}
        window.TrojkeOnline.join(r.room);"""),
     ("() => act('invite', { id: p.id, room: room().code }","() => canInvite() && act('invite', { id: p.id, room: room().code }"))
edit(pub/"game.js",("      m.textContent = `${d.claimed.length} / ${DAILY_QUESTS.length} atsiimta`;","""      const a=window.KarmaAccounts?.get();
      if(a?.goals && window.KarmaJourney){
        const ready=['weekly','badges'].flatMap(track=>window.KarmaJourney.available(a,track)).length+
          DAILY_QUESTS.filter(q=>!d.claimed.includes(q.id) && d.progress[q.id]>=q.max).length;
        m.setAttribute('data-no-i18n','');
        m.textContent=ready?cxText('Atsiimti ','Claim ','Забрать ')+ready:cxText('Diena ','Daily ','День ')+d.claimed.length+'/4';
      }else m.textContent = `${d.claimed.length} / ${DAILY_QUESTS.length} atsiimta`;"""))
print('KARMA 1.20.0 social, ranked and progression ready')

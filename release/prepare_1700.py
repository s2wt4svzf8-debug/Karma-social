"""Apply the final presentation and responsiveness changes on the verified 1.60 build."""
from pathlib import Path
import gzip, json, re
src=Path('release/v1700')
pub=Path('public')
def part(name):return (src/name).read_text()
def swap(old,new):
    global s
    assert s.count(old)==1,(old[:90],s.count(old))
    s=s.replace(old,new,1)
def save(p):
    data=s.replace('1.60.0','1.70.0').replace('karma-v1600','karma-v1700').encode()
    p.write_bytes(data)
    if p.parent==pub and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(data,mtime=0))
for p in [Path('app.py'),pub/'sw.js',pub/'karma-config.js']:
    s=p.read_text()
    save(p)
s=(pub/'game.js').read_text()
swap('  function localLabel(id,text){',"""  function localDisabled(id,value){
    const n=el(id);
    if(n.disabled!==!!value)n.disabled=!!value;
  }
  function localLabel(id,text){""")
s=re.sub(r"el\('(play|drawerPlay|pickup|powerOne|powerAll|pile)'\)\.disabled = ([^;]+);",r"localDisabled('\1',\2);",s)
for key in ['play','drawerPlay']:
    s,n=re.subn(r"el\('"+key+r"'\)\.textContent = (sel\.length [^;]+);",r"localLabel('"+key+r"',\1);",s)
    assert n==1
swap("el('tip').textContent = !myturn","const tipText = !myturn")
swap("if(gameConfig.variant==='chaos'&&notice&&notice.until>Date.now()&&!sel.length&&!g.ended)el('tip').textContent=notice.text;", "localLabel('tip',gameConfig.variant==='chaos'&&notice&&notice.until>Date.now()&&!sel.length&&!g.ended?notice.text:tipText);")
swap("function updateHandSelection(p){","function updateHandSelection(p){\n    zoneCache.delete(el('handGrid'));")
swap("""if(gridOpen)el('handGrid').innerHTML=faces||'<p class="tip">Ranka tuščia – žaisk nuo stalo.</p>';""","""if(gridOpen)mountZone(el('handGrid'),faces||'<p class="tip">Ranka tuščia – žaisk nuo stalo.</p>');""")
swap("el('gameModeLabel').title=gameConfig","const modeTitle=gameConfig")
swap("    localLabel('gameStakeLabel',","    if(el('gameModeLabel').title!==modeTitle)el('gameModeLabel').title=modeTitle;\n    localLabel('gameStakeLabel',")
swap("function powerCanOpen(cost, count) {","function powerCanOpen(cost, count, choices) {")
swap("availablePowerTargets().length >= count &&\n      availablePowerTargets().some","(choices || (choices=availablePowerTargets())).length >= count &&\n      choices.some")
swap("powerEnabled = powerCanOpen(0, 0)","powerEnabled = powerCanOpen(0, 0, powerTargets)")
swap(" Dėl šios taisyklės galėsim nuspręsti atskirai.","")
swap("['express','chaos'].includes(variant) && [2,3,4].includes(config.players) ? config.players : opts.players;","config.training===true ? 2 : ['express','chaos'].includes(variant) && [2,3,4].includes(config.players) ? config.players : opts.players;")
save(pub/'game.js')
s=(pub/'online.js').read_text()
swap("""      const n=$(id);
      if(n.textContent!==label)n.textContent=label;""","      setLabel(id,label);")
swap("    setDisabled($('onlinePowerOne'),!canPeek || !targets().length","    const peekCount=canPeek?targets().length:0;\n    setDisabled($('onlinePowerOne'),!canPeek || !peekCount")
swap("!canPeek || targets().length < 2","!canPeek || peekCount < 2")
for key,prop in [('onlinePowerOne','title'),('onlinePowerAll','title'),('onlineClockWrap','hidden'),('onlineEnd','hidden')]:
    start=s.index("    $('"+key+"')."+prop+" = ",s.index("const peekCount="))
    old=s[start:s.index(';',start)+1]
    swap(old,"    {const node=$('"+key+"'), value="+old.split(' = ',1)[1]+" if(node."+prop+"!==value)node."+prop+"=value;}")
save(pub/'online.js')
s=(pub/'index.html').read_text()
swap("let frame=0,lastHeight=0;","let frame=0,lastHeight=0,lastWidth=0;")
swap("""    lastHeight=height;
    const width=Math.max(240,Math.round(window.innerWidth));""","""    const width=Math.max(240,Math.round(window.innerWidth));
    if(lastWidth===width&&lastHeight===height)return;
    lastWidth=width;lastHeight=height;""")
swap("if(frame)cancelAnimationFrame(frame);frame=requestAnimationFrame(syncViewport);","if(!frame)frame=requestAnimationFrame(syncViewport);")
save(pub/'index.html')
s=(pub/'online.js').read_text()
swap("    if(which==='onlineGame' && $('onlineGame').classList.contains('on'))return;","""    watchTurn(which==='onlineGame');
    if(which==='onlineGame' && $('onlineGame').classList.contains('on'))return;""")
swap("  timer = setInterval(() => {","""  function watchTurn(visible){
    if(!visible || document.hidden || room?.phase!=='playing'){
      if(timer!==null)clearInterval(timer);
      timer=null;
      return;
    }
    if(timer!==null)return;
  timer = setInterval(() => {""")
swap("  }, 200);\n  let probe=", """  }, 200);
  }
  document.addEventListener('visibilitychange',()=>watchTurn($('onlineGame').classList.contains('on')));
  let probe=""")
save(pub/"online.js")
s=(pub/'game.js').read_text()
swap("""<div class="oppinfo">""","""<div class="oppinfo" data-seat-label="${isDuo() ? (i===1?'Draugas · ':'Varžovas · ') : ''}${visibleHandSize(i+1)} rankoje">""")
save(pub/'game.js')
s=(pub/'player.js').read_text()
swap("    invalidate();\n    busy = true;","    invalidate();\n    const ticket=++revision;\n    busy = true;")
swap("      state = await request(op, data);\n      rememberCodes(uid,state);","""      const result=await request(op,data);
      if(uid!==identity())return false;
      rememberCodes(uid,result);
      if(ticket!==revision || !d.open)return false;
      state=result;""")
swap("      msg(e.message);\n      if(!state","      if(ticket!==revision || !d.open || uid!==identity())return false;\n      msg(e.message);\n      if(!state")
swap("  function renderTutorialIntro() {","""  function botButton(){
    const b=btn('Prieš botą · Nemokamai',()=>{
      if(busy)return;
      d.close();
      window.TrojkeDemo.closeModal();
      window.TrojkeDemo.newGame({mode:'free',players:2,training:true});
    });
    b.classList.add('kjBotStart');
    return b;
  }
  function renderTutorialIntro() {""")
swap("    wrap.append(start);","    start.append(botButton());\n    wrap.append(start);")
swap("    body.replaceChildren();\n    if (tutorialIntro)","""    body.replaceChildren();
    d.scrollTop=0;
    body.scrollTop=0;
    if (tutorialIntro)""")
swap("          tutorialIntro = false;","          answers=[];\n          tutorialIntro = false;")
swap("        answers.push(i);","        answers[step]=i;")
swap("        E('p', 'Dabar esi pasiruošęs žaisti. Už pirmą užbaigimą – 1 000 ◆.'),","""        E('p', hosted()&&!active()?'Prisijunk ir pakartok apmokymą, kad gautum paskyros apdovanojimą.':'Dabar esi pasiruošęs žaisti. Už pirmą užbaigimą – 1 000 ◆.'),""")
s=s.replace("                E('strong', 'Apmokymas užbaigtas'),","                E('strong', 'Apmokymas užbaigtas'),\n                botButton(),")
swap("    const [q, pile, opts, correct, explain] = lessons[step];","""    const [q, pile, opts, correct, explain] = lessons[step];
    const meter=E('progress',null,'kjProgress');
    meter.max=lessons.length;meter.value=step+1;
    meter.setAttribute('aria-label','Apmokymas');
    append(meter);""")
swap("        msg(explain);","        msg(explain);")
swap("    append(row);\n  }","    append(row);\n    row.firstElementChild?.focus({preventScroll:true});\n  }")
save(pub/'player.js')
s=(pub/'social.js').read_text()
swap("    dialog.replaceChildren(panel);dialog.scrollTop=0;\n    if(!dialog.open)dialog.showModal();\n  }\n  window.KarmaJourney","""    if(last && document.getElementById('menu')?.classList.contains('on')){
      const start=button(tr('Prieš botą · Nemokamai','Free match vs bot','Бесплатно с ботом'),()=>{
        dialog.close();
        window.TrojkeDemo.closeModal();
        window.TrojkeDemo.newGame({mode:'free',players:2,training:true});
      },'kaBtn primary kjBotStart');
      start.hidden=true;
      cards.addEventListener('click',()=>{if(!next.disabled)start.hidden=false;});
      panel.append(start);
    }
    dialog.replaceChildren(panel);dialog.scrollTop=0;
    if(!dialog.open)dialog.showModal();
  }
  window.KarmaJourney""")
save(pub/'social.js')
s=(pub/'i18n.js').read_text()
swap('  const keys = Object.keys(translations)',"  Object.assign(translations,"+part("labels.json")+");\n  const keys = Object.keys(translations)")
swap("  let pattern = null;\n  try {","  let pattern = null, patternReady=false;\n  function preparePattern(){\n    if(patternReady)return;\n    patternReady=true;\n  try {")
swap('  const dynamicByLanguage = new Map();','  }\n  const dynamicByLanguage = new Map();')
swap("    if (!trim) return original;","""    if (!trim) return original;
    const direct=translations[trim]?.[lang];
    if(direct)return trim===original?direct:original.replace(trim,()=>direct);""")
swap("      if (pattern) val = val.replace","      preparePattern();\n      if (pattern) val = val.replace")
swap("    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);","""    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT,{
      acceptNode(n){
        if(n.nodeType===3)return n.nodeValue.trim()?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_SKIP;
        if(n.matches('script,style,noscript,.karmaDragGhost,.karmaPeekGhost,.motionCard,.karmaOnlineFlight,.karmaDealLayer,.karmaLanguageMenu,.karmaLanguagePicker'))return NodeFilter.FILTER_REJECT;
        if(n.hasAttribute('data-no-i18n')){translateAttrs(n);return NodeFilter.FILTER_REJECT;}
        return NodeFilter.FILTER_ACCEPT;
      }
    });""")
save(pub/'i18n.js')
s=(pub/'experience.js').read_text()
swap("    const now = Date.now(),\n      items = pending;","    warmClips();\n    const now = Date.now(),\n      items = pending;")
swap("  function emit(kind, delay) {","""  // Prepare one buffer at a time after a gesture, outside the game's animation frames.
  const warmQueue=['dealFull2','dealFull3','dealFull4','timeWarning','card','select','pickup','draw'];
  let warming=false;
  function warmClips(){
    if(warming || !warmQueue.length || !window.requestIdleCallback)return;
    warming=true;
    window.requestIdleCallback(deadline=>{
      warming=false;
      if(!prefs.sound || document.hidden || audio?.state!=='running' ||
        !document.getElementById('menu')?.classList.contains('on'))return;
      if(deadline.timeRemaining()>9){
        const kind=warmQueue.shift();
        try{clip(kind,0);}catch{}
      }
      warmClips();
    });
  }
  function emit(kind, delay) {""")
swap("      freeAt = Math.max(freeAt, at + duration(kind) + 0.025);","      if(kind!=='timeWarning')freeAt = Math.max(freeAt, at + duration(kind) + 0.025);")
swap("      i.checked = prefs[k];","""      i.checked = prefs[k];
      if(k==='haptics' && typeof navigator.vibrate!=='function'){
        i.disabled=true;i.checked=false;
        l.classList.add('kjUnavailable');
        l.append(i,document.createTextNode(' '+label(k)+' · '+({en:'Unavailable',ru:'Недоступно',lt:'Nepalaikoma'})[window.KarmaI18n?.language||'lt']));
        root.append(l);
        continue;
      }""")
swap("      if (el) values[k] = el.checked;","      if (el && !el.disabled) values[k] = el.checked;")
save(pub/'experience.js')
s=(pub/'card-experience.js').read_text()
swap("      if(wait<=-flight){","      if(document.hidden || wait<=-flight){")
swap("      if (!active.has(screen)) return;","      if (active.get(screen)?.stop!==stop) return;")
save(pub/'card-experience.js')
s=(pub/'dialog-back.css').read_text()+'\n'+part('finish.css')
save(pub/'dialog-back.css')
print('KARMA 1.70.0 assembled')
s=Path('seasons.py').read_text()
swap("        FROM karma_season_rank WHERE season=?","""        FROM karma_season_rank r
        JOIN karma_users eligible ON r.account='acct:'||eligible.id
        WHERE r.season=?""")
save(Path('seasons.py'))
s=(pub/'social.js').read_text()
swap("  let pendingRead=null, generation=0, lastRead=null;","""  let pendingRead=null, generation=0, lastRead=null;
  const socialId=()=>window.KarmaAccounts?.get?.()?.id||null;
  let previousUid=socialId();
  function resetSocial(){
    if(previousUid!==socialId()){
      previousUid=socialId();
      generation++;state=null;results=[];pendingRead=lastRead=null;
      $('ksSearch').value='';
      $('ksContent').replaceChildren();
      $('ksTabInbox').textContent=tr('Užklausos','Inbox','Входящие');
      const mini=$('friendMenuCount');
      if(mini)mini.textContent='';
      message('');
      if(d.open)d.close();
    }
    syncRoom();
    if(previousUid)refresh();
  }""")
swap("  window.addEventListener('karma-account-ready',syncRoom);","  window.addEventListener('karma-account-ready',resetSocial);")
swap("""    generation++;
    pendingRead=lastRead=null;""","""    const ticket=++generation, uid=socialId();
    pendingRead=lastRead=null;""")
swap("      const r = await api(op, body);","      const r = await api(op, body);\n      if(ticket!==generation || uid!==socialId())return;")
swap("      if (op === 'join_invite') {","      if (op === 'join_invite') {\n        if(!d.open)return;")
swap("    if (busy) return;\n    busy = true;\n    try {\n      results =", "    if (busy) return;\n    const ticket=generation, uid=socialId();\n    busy = true;\n    try {\n      results =")
s=s.replace("results = (await api('search', { q: $('ksSearch').value })).results;","""const query=$('ksSearch').value;
      const found=await api('search',{q:query});
      if(uid!==socialId() || ticket!==generation || query!==$('ksSearch').value || !d.open)return;
      results=found.results;""")
s=s.replace("      message(e.message);\n    } finally {\n      busy = false;","      if(d.open && uid===socialId() && ticket===generation)message(e.message);\n    } finally {\n      busy = false;\n      if(uid!==socialId())refresh();")
swap("  $('ksSearchForm').onsubmit = async (e) => {","""  $('ksSearch').addEventListener('input',()=>{
    if(results.length){results=[];paint();}
    message('');
  });
  $('ksSearchForm').onsubmit = async (e) => {""")
save(pub/'social.js')

const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base='http://127.0.0.1:8782/';
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME});
 const failures=[];
 try{
 for(const [width,height,lang,login] of [[320,568,'en',false],[375,667,'ru',true],[393,852,'lt',true],[1280,800,'en',true],[844,390,'lt',false]]){
  const p=await b.newPage({viewport:{width,height},isMobile:width<1000,hasTouch:width<1000,serviceWorkers:'block',reducedMotion:'reduce'});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(5000);
  await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
  if(login)assert.equal((await p.request.post(base+'api/accounts/register',{headers:{Origin:base.slice(0,-1)},data:{name:'MobileQA',email:'polish'+Date.now()+'@example.invalid',password:require('node:crypto').randomUUID()}})).status(),200);
  await p.goto(base);
  await p.waitForFunction(()=>window.KarmaAccounts?.ready());
  await p.evaluate(l=>KarmaI18n.setLanguage(l),lang);
  const screens=await p.evaluate(async()=>{
    const seen=new Set(),overflow=[],texts=[],tested=[];
    const frame=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
    const $=id=>document.getElementById(id);
    async function check(name){
      await frame();
      const root=document.querySelector('dialog[open]')||document.querySelector('#modal.visible')||document.querySelector('.screen.on');
      if(!root)throw Error(name);
      tested.push(name);
      for(const e of [root,...root.querySelectorAll('button,a,select,input,h1,h2,h3,strong,.kaPanel,.dialog,.featureCopy,.modeChoice,.hand,.onlineScroll,.karmaDialogHeader')]){
        if(!e.getClientRects().length)continue;
        const r=e.getBoundingClientRect();
        if(r.width<2||getComputedStyle(e).visibility==='hidden')continue;
        const delta=e.scrollWidth-e.clientWidth;
        if((delta>4&&!['auto','scroll'].includes(getComputedStyle(e).overflowX))||r.left<-3||r.right>innerWidth+3){
          const tag=name+'/'+(e.id||e.className||e.tagName)+'='+(delta>4?delta:Math.round(r.right-innerWidth));
          if(!overflow.includes(tag))overflow.push(tag);
        }
      }
      const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
      while(w.nextNode()){
        let t=w.currentNode.nodeValue.trim(),e=w.currentNode.parentElement;
        if(!t||!e.getClientRects().length||e.closest('script,style,.playing,.karmaLanguagePicker')||seen.has(t))continue;
        seen.add(t);
        if(/[ąčęėįšųūž]/i.test(t)||/\b(Atgal|Pradėti|Meniu|Kortos|lyg(is|io)|kodas|draugai|Gauti|Reitingas|Tavo|Meti|pasiimk|Klasikinis|taurai|prisijungti|rinktis|Raudona|Pergalės|kortas|Pasirink|savo)\b/i.test(t))texts.push(t.slice(0,100));
      }
    }
    const clean=async()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close();TrojkeDemo.closeModal();await frame()};
    await check('menu');
    for(const id of ['quick','quickEvents','eventDuo','modalBack','eventKnockout']){$(id).click();await check(id)}
    await clean();
    for(const id of ['settings','menuRules','dailyQuests','friendsList','openProfile','karmaShop','kpLaunch','knLaunch','bankPlus','creditsPlus']){
      $(id).click();await check(id);await clean();
    }
    for(const [id,open] of Object.entries({login:()=>KarmaAccounts.open(),tutorial:()=>KarmaPlayer.open('tutorial'),cases:()=>KarmaCases.open(),board:()=>KarmaCompetitive.open(),gifts:()=>KarmaRewards.open(),codes:()=>KarmaPlayer.open('codes'),invite:()=>KarmaPlayer.open('invite'),cup:()=>KarmaCompetitive.cup()})){
       open();await new Promise(r=>setTimeout(r,80));await check(id);await clean();
    }
    TrojkeOnline.openRanked();await new Promise(r=>setTimeout(r,130));await check('ranked');
    TrojkeOnline.leave(true);
    TrojkeOnline.open();await new Promise(r=>setTimeout(r,140));await check('online');
    TrojkeOnline.leave(true);
    if(!KarmaAccounts.active()){
      TrojkeDemo.newGame({mode:'free',variant:'duo',players:4});
      await check('duo');
      const root=$('game'),mo=new MutationObserver(()=>{});
      mo.observe(root,{childList:true,subtree:true,attributes:true,characterData:true});
      const start=performance.now();
      for(let i=0;i<60;i++)TrojkeDemo.render();
      const cost=Math.round((performance.now()-start)*10)/10;
      let changes={};
      for(const r of mo.takeRecords()){
        let key=r.target.id||r.target.className||r.type;changes[key]=(changes[key]||0)+1;
      }
      mo.disconnect();
      return {changes,cost,overflow,texts,tested};
    }
    return {overflow,texts,tested};
  });
  const {tested,overflow,changes,cost,texts}=screens;
  console.log('SWEEP',width,lang,tested.length,JSON.stringify(overflow));
  // The notification badge and avatar pencil intentionally straddle a corner.
  assert.deepEqual(overflow.filter(k=>!/^(menu\/knLaunch|openProfile\/editProfileAvatar)=[1-7]$/.test(k)),[]);
  if(changes)console.log('RENDER60',width,cost,JSON.stringify(changes).slice(0,1200));
  if(lang!=='lt')console.log('LANG',lang,width,JSON.stringify(texts).slice(0,3000));
  console.log('JSErrors',width,errors);
  assert.deepEqual(errors,[]);
  if(changes)assert.equal(Object.values(changes).reduce((a,b)=>a+b,0),0,'unexpected updates on unchanged table');
  try{
    if(width>height && height<600){
      const rotate=p.locator('.karmaRotateNotice');
      await rotate.waitFor({state:'visible'});
      assert.match(await rotate.innerText(),/vertikaliai/);
      await p.setViewportSize({width:height,height:width});
      await rotate.waitFor({state:'hidden'});
      console.log('PASS landscape prompt and return to portrait',width);
    }
    await p.addInitScript(()=>localStorage.removeItem('karma.guest.round.1'));
    await p.reload();
    await p.waitForFunction(()=>window.KarmaAccounts?.ready());
  await p.evaluate(l=>KarmaI18n.setLanguage(l),lang);
  await p.locator('#quick').click();
  assert.equal(await p.locator('#kjPracticeQuick,#kjFastBot,#modalBody [data-kx-open=tutorial]').count(),0);
  await p.evaluate(()=>TrojkeDemo.closeModal());
  await p.locator('#menuRules').click();
  await p.locator('#kjTrain').click();
    for(const i of [1,1,0,2]){
      await p.locator('.kjLesson .kjHand button').nth(i).click();
      if(i!==2)await p.locator('.kjLesson .kaBtn.primary:visible').last().click();
    }
    await p.locator('.kjLesson .kjBotStart').click();
  if(login){
    await p.waitForFunction(()=>window.TrojkeOnline.getRoom()?.phase==='playing');
    assert.deepEqual(await p.evaluate(()=>{const r=TrojkeOnline.getRoom();return [r.players.length,!!r.rules.solo,Number(r.rules.stake||0)]}),[2,true,0]);
  }else{
    await p.waitForFunction(()=>document.querySelector('#game.on'));
    assert.equal(await p.evaluate(()=>TrojkeDemo.getGameConfig().players),2);
  }
  assert.deepEqual(errors,[]);
  console.log('PASS first free match',width,lang);
  }catch(e){
    failures.push(width);
    console.error('First match failed',width,errors,String(e).slice(0,600),await p.evaluate(()=>[document.querySelector('.screen.on')?.id,document.querySelector('dialog[open]')?.id,document.querySelector('dialog[open]')?.innerText.slice(-130)]));
  }
  await p.close();
 }
 assert.deepEqual(failures,[]);
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

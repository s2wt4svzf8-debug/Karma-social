// Run with Playwright against a disposable SQLite server on loopback.
const {chromium}=require('playwright'), assert=require('node:assert/strict');
const base='http://127.0.0.1:8782/';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME || undefined});
 const errors=[];
 try{
 for(const [width,height,lang] of [[390,844,'lt'],[320,568,'ru'],[1366,768,'en'],[360,640,'en']]){
  const p=await browser.newPage({viewport:{width,height},hasTouch:true,isMobile:width<500,serviceWorkers:'block'});
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
  await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
  await p.goto(base);
  await p.evaluate(lang=>{KarmaI18n.setLanguage(lang);document.querySelectorAll('dialog[open]').forEach(n=>n.close())},lang);
  const menus=await p.evaluate(async()=>{
    const result=[];
    for(const id of ['quick','openProfile','karmaShop']){
      const n=document.getElementById(id);
      if(!n)continue;
      n.click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      result.push([id,document.querySelector('dialog[open],#modal.visible')?.id]);
      document.querySelectorAll('dialog[open]').forEach(x=>x.close());TrojkeDemo.closeModal();
    }
    for(const id of ['KarmaCases','KarmaRewards','KarmaNotifications','KarmaCases']){
      window[id].open();
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      const d=document.querySelector('dialog[open]');
      const box=d?.getBoundingClientRect();
      if(!box?.width || box.left < -1 || box.right>innerWidth+1 || box.bottom>innerHeight+1 || box.top< -1)
        throw Error(id+' outside viewport: '+JSON.stringify(box));
      result.push([id,d.id]);d.close();
      await new Promise(r=>requestAnimationFrame(r));
    }
    return result;
  });
  assert(menus.length===7 && menus.every(m=>m[1]));
  await p.reload();
  await p.waitForFunction(()=>window.KarmaI18n?.language===document.documentElement.lang);
  assert.equal(await p.evaluate(()=>KarmaI18n.language),lang);
  await p.evaluate(()=>{window.framesMs=[];let last;requestAnimationFrame(function tick(t){if(last)framesMs.push(t-last);last=t;requestAnimationFrame(tick)});
    TrojkeDemo.newGame({mode:'free',variant:'duo'})});
  await p.waitForFunction(()=>!document.querySelector('#game.karmaDealing') && document.querySelector('#hand .pickable'));
  await p.waitForTimeout(100);
  const metrics=await p.evaluate(async()=>{
    const $=s=>document.querySelector(s),card=$('#hand .pickable'),r=card.getBoundingClientRect();
    const event=(type,y)=>card.dispatchEvent(new PointerEvent(type,{bubbles:true,cancelable:true,isPrimary:true,pointerType:'touch',pointerId:8,button:0,clientX:r.left+r.width/2,clientY:y}));
    const frame=()=>new Promise(r=>requestAnimationFrame(r));
    const top=r.top+r.height/2;
    const rects=['#hand','#play','#pile','#deck'].map(s=>$(s).getBoundingClientRect());
    const inside=rects.every(r=>r.left>=-1 && r.top>=-1 && r.right<=innerWidth+1 && r.bottom<=innerHeight+1);
    const labels=Array.from(document.querySelectorAll('#opponents .oppinfo')).map(n=>n.textContent);
    const deal=framesMs.splice(0).sort((a,b)=>a-b);
    event('pointerdown',top);
    for(let i=1;i<=24;i++){event('pointermove',top-i*6);await frame()}
    const drag=$('.karmaDragGhost');
    if(!drag)throw Error('Drag did not start');
    event('pointerup',top-146);
    const retained=drag.isConnected && drag.getAnimations().length>0;
    await frame();
    const css=drag.getBoundingClientRect();
    const dt=framesMs.splice(0).sort((a,b)=>a-b);
    return {labels,inside,retained,dealP95:deal[Math.floor(deal.length*.95)],dragP95:dt[Math.floor(dt.length*.95)],label:$('#play').textContent,dragWidth:css.width};
  });
  console.log(lang,width,JSON.stringify(menus),metrics);
  if(process.env.SHOTS)await p.screenshot({path:process.env.SHOTS+'/'+width+'.png'});
  await p.waitForTimeout(850);
  assert.equal(await p.locator('.karmaDragGhost,.karmaPeekGhost,.karmaDealLayer,.kAwaitDeal').count(),0);
  if(!process.env.BASELINE){
    assert(metrics.retained);assert(metrics.inside);
    assert(metrics.labels.length===3 && metrics.labels.every(t=>t.includes({lt:'rankoje',ru:'на руках',en:'in hand'}[lang])));
   }
   console.log('Release frames max ms',await p.evaluate(()=>Math.max(...framesMs)));
   await p.emulateMedia({reducedMotion:'reduce'});
   const stable=await p.evaluate(()=>{
     TrojkeDemo.newGame({mode:'free',variant:'duo'});
     return !document.querySelector('.karmaDealLayer,.karmaDragGhost,.kAwaitDeal') && document.querySelectorAll('#hand .playing').length===3;
   });
   assert(stable);
  await p.close();
 }
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

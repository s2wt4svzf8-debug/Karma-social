const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base='http://127.0.0.1:8782/';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME});
 const errors=[];
 async function open(width,signed=false){
  const p=await browser.newPage({viewport:{width,height:width<360?640:844},isMobile:width<500,hasTouch:width<500,serviceWorkers:'block',reducedMotion:'reduce'});
  p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  p.setDefaultTimeout(7500);
  await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
  if(signed){
   const result=await p.request.post(base+'api/accounts/register',{headers:{Origin:base.slice(0,-1)},
     data:{name:'CupQA',email:'cup'+Date.now()+'@example.invalid',password:require('node:crypto').randomUUID()}});
   assert.equal(result.status(),200);
  }
  await p.goto(base);
  await p.waitForFunction(()=>window.KarmaAccounts?.ready());
  return p;
 }
 const events=async p=>{await p.click('#quick');await p.click('#quickEvents')};
 try{
  const p=await open(390);
  await p.click('#settings');
  await p.click('.karmaInformationSettings a[href="/about"]');
  await p.waitForSelector('[data-guide-back]');
  assert.equal(p.context().pages().length,1);
  await p.click('.langlinks a[href="#en"]');
  await p.click('[data-guide-back]');
  await p.waitForSelector('#modal.visible .karmaInformationSettings');
  await p.click('.karmaInformationSettings a[href="/rules"]');
  await p.click('[data-guide-exit]');
  await p.waitForFunction(()=>window.KarmaAccounts?.ready()&&document.querySelector('#menu.on'));
  assert.equal(await p.locator('#modal.visible').count(),0);
  console.log('PASS one tab, Back to settings, X to menu');
  await events(p);
  await p.click('#eventWeekly');await p.waitForSelector('#kcDialog[open] #kcContent button');
  await p.click('#kcDialog .karmaHeaderBack');
  await p.click('#eventKnockout');await p.click('#seriesStart');
  await p.waitForSelector('#game.on[data-mode="knockout"]');
  assert.equal(await p.evaluate(()=>TrojkeDemo.getState().players.length),4);
  await p.close();
  for(const [name,width,count] of [['Express',340,2],['Duo',390,4],['Chaos',1280,2]]){
   const g=await open(width);
   await g.evaluate(()=>{TrojkeDemo.settings.refill=false;TrojkeDemo.settings.allowEqual=false;});
   await events(g);
   await g.click('#event'+name);
   await g.click('#cupBots');
   await g.waitForSelector('#game.on[data-mode="'+name.toLowerCase()+'"]');
   assert.equal(await g.evaluate(()=>TrojkeDemo.getState().players.length),count);
   await g.click('#back');await g.click('#confirmQuit');
   await events(g);await g.click('#event'+name);
   assert.equal(await g.textContent('.eventHero h2'),'0 : 2');
   await g.click('#cupFriends');
   await g.waitForFunction(()=>TrojkeOnline.getRoom()?.phase==='lobby');
   const r=await g.evaluate(()=>TrojkeOnline.getRoom().rules);
   assert.equal(r.event,name.toLowerCase());assert.equal(r.max,count);assert.equal(r.public,false);
   await g.evaluate(()=>TrojkeOnline.leave(true));await g.close();
   console.log('PASS guest buttons, forfeit and private room',name,width);
  }
  const s=await open(390,true);
  await events(s);await s.click('#eventWeekly');
  await s.waitForSelector('.kWeeklyScore');
  await s.click('#kcContent .kjSwitch button:last-child');
  await s.waitForSelector('#kcContent .kjSwitch button:last-child[aria-pressed=true]');
  await s.click('#kcDialog .karmaHeaderBack');
  await s.click('#eventExpress');await s.click('#cupBots');
  await s.waitForFunction(()=>TrojkeOnline.getRoom()?.rules?.event==='express');
  await s.reload();await s.waitForFunction(()=>TrojkeOnline.getRoom()?.rules?.event==='express');
  await s.click('#onlineBack');await s.click('#onlineQuitConfirm');
  await s.waitForFunction(()=>KarmaAccounts.get()?.profile?.cups?.express?.status==='lost');
  console.log('PASS weekly board switch, signed cup resume and forfeit');
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

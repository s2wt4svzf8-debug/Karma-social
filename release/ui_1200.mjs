// Run from the assembled project with linkedom available or pass a local worker module.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
const {parseHTML}=await import(process.argv[2]?pathToFileURL(process.argv[2]):'linkedom');
const read=f=>fs.readFileSync('public/'+f,'utf8');
const {window:w}=parseHTML(read('index.html'));
const document=w.document;
w.HTMLElement.prototype.showModal=function(){this.open=true;};
w.HTMLElement.prototype.close=function(){this.open=false;};
const $=sel=>document.querySelector(sel);
const all=sel=>Array.from(document.querySelectorAll(sel));
const day=new Date().toISOString().slice(0,10);
let account={id:'a',profile:{xp:35},daily:{day,claimed:[],progress:{wins:1}},
  goals:{week:day,weekly:[{id:'wins',target:4,n:4,xp:250}],badges:[{id:'debut',target:1,n:1,xp:50}]}};
const calls=[];
w.KarmaAccounts={active:()=>!!account,get:()=>account,change:async(op,body)=>{
  calls.push([op,body]);return true;
}};
w.KarmaI18n={language:'lt'};
let invited=null;
w.TrojkeOnline={inviteFriend:id=>(invited=id,true)};
const friend={id:'b',name:'Player <b>',avatar:'♠',level:3,online:true,rankPlayed:7,rankWins:3,rp:300,rank:'silver',position:1};
const env=vm.createContext({window:w,document,console,CustomEvent:w.CustomEvent,Event:w.Event,MutationObserver:w.MutationObserver,
  setInterval:()=>0,setTimeout:()=>0,clearTimeout,performance,AbortController,
  fetch:async(url,params)=>{
    const data=JSON.parse(params.body);calls.push(data);
    return {ok:true,json:async()=>data.op==='state'?{friends:[friend],incoming:[],outgoing:[],invites:[]}:
      {items:[friend],me:friend,total:1,season:'2026-12',past:[],current:'2026-12',endAt:'2027-01-01T00:00:00Z'}};
  }});
const tick=()=>new Promise(resolve=>setImmediate(resolve));
for(const file of ['rules.js','social.js','competitive.js','notifications.js'])vm.runInContext(read(file),env,{filename:file});
const journey=w.KarmaJourney;
for(const lang of ['lt','en','ru']){
  w.KarmaI18n.language=lang;
  await journey.open();
  assert.equal(all('.kjGoal').length,4);
  assert.equal($('#kjTitle').textContent,{lt:'Misijos',en:'Missions',ru:'Задания'}[lang]);
  all('.kjTabs button')[1].click();
  assert.equal(all('.kjGoal').length,1);
  $('.kjGoal button').click();
  await tick();
  assert.equal(calls.at(-1)[1].track,'weekly');
  all('.kjTabs button')[2].click();
  $('.kjGoal button').click();
  await tick();
  assert.equal(calls.at(-1)[1].id,'debut');
  $('#kjDialog .kaClose').click();
  w.KarmaSocial.open();
  await tick();
  assert.ok($('.ksProfileLink'));
  assert.equal($('.ksProfileLink').textContent,friend.name);
  assert.equal($('.ksProfileLink b'),null);
  $('.ksRow .primary').click();
  assert.equal(invited,'b');
  w.KarmaCompetitive.friends();
  await tick();
  assert.ok(calls.at(-1).friends);
  assert.ok($('.kjRank').textContent.includes('43%'));
  all('.kjSwitch button')[0].click();
  await tick();
  assert.equal(calls.at(-1).friends,false);
  $('#kcClose').click();
  w.KarmaNotifications.open();
  assert.ok($('#knList').textContent.includes('250 XP'));
  $('#knClose').click();
  journey.practice();
  for(const correct of [1,1,0,2]){
    const next=$('.kjLesson .primary');
    assert.ok(next.disabled);
    all('.kjHand button')[(correct+1)%3].click();
    assert.ok(next.disabled);
    all('.kjHand button')[correct].click();
    assert.ok(!next.disabled);
    next.click();
  }
  assert.ok(!$('#kjDialog').open);
  console.log('PASS',lang,'daily/weekly/achievements, social invite, season toggle, alerts, 4 exercises');
}

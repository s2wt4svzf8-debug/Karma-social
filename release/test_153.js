// Test the shipped reward controller without network requests or real ad impressions.
const vm=require('node:vm'), assert=require('node:assert/strict'), fs=require('node:fs');
async function check(mode){
 let now=0,tick,ui,ops=[],ids={},user={id:'a',wallet:{bank:25000,credits:10}};
 const state={day:new Date().toISOString().slice(0,10),mode:'house',counts:{bank:0,credits:0,double:0},limits:{bank:3,credits:2,double:1},totalLimit:5};
 class Element {
   constructor(){this.classList={contains:()=>true,add(){},remove(){}};this.style={};this.dataset={};this.children=[]}
   append(...a){this.children.push(...a)}
   replaceChildren(...a){this.children=a}
   addEventListener(k,f){this[k]=f}
   setAttribute(){}
   querySelector(){return new Element()}
   scrollIntoView(){}
 }
 const el=k=>ids[k]??=new Element();
 const d=el('karmaRewardsDialog');d.open=true;
 const win={addEventListener(){},dispatchEvent(){},KarmaAccounts:{get:()=>user,active:()=>true,receive:a=>user=a},TrojkeDemo:{getWallet:()=>user.wallet}};
 const c={window:win,document:{getElementById:el,documentElement:{lang:'lt'},createElement:()=>new Element(),addEventListener(){},removeEventListener(){}},
 CustomEvent:class{},queueMicrotask(){},performance:{now:()=>now},setInterval:f=>tick=f,clearInterval(){},AbortController,setTimeout,clearTimeout,
 fetch:async(_,opts)=>{
   const {op}=JSON.parse(opts.body);ops.push(op);
   if(op==='finish'){
     d.cancel({preventDefault(){}});
     await new Promise(resolve=>setImmediate(resolve));
     assert(!ops.includes('cancel'));
     if(mode==='lost'||mode==='offline')throw Error('lost');
     if(mode==='switch')user={id:'b',wallet:{bank:123,credits:0}};
   }
   if(op==='receipt'&&mode==='offline')throw Error('offline');
   return {ok:true,json:async()=>({token:'t',state,...(['finish','receipt'].includes(op)?{account:{id:'a',wallet:{bank:25500,credits:10}},reward:{bank:500,credits:0}}:{})})};
 }};
 vm.runInNewContext(fs.readFileSync('public/rewards.js','utf8').replace('  queueMicrotask(preload);','  window.test=s=>{state=s;tab="ads";return ad("bank")};'),c);
 const pending=win.test(state);
 await new Promise(r=>setImmediate(r));
 assert(tick);
 if(mode!=='early'){
   user.wallet.bank+=2000;
   for(let i=0;i<32;i++){now+=250;await tick()}
   const status=el('krAdPrompt').children[1];
   if(!['switch','offline'].includes(mode))assert.match(status.children[0].textContent,/\+500/);
   else assert.doesNotMatch(status.children[0].textContent,/\+500/);
 }
 d.cancel({preventDefault(){}});
 await pending;
 assert.equal(user.wallet.bank,({early:25000,switch:123,offline:27000})[mode]??25500);
 assert.equal(ops.filter(x=>x==='finish').length,mode==='early'?0:1);
 assert.equal(ops.includes('cancel'),mode==='early');
 console.log('PASS',mode,ops);
}
Promise.all(['slow','early','lost','switch','offline'].map(check)).catch(e=>{console.error(e);process.exitCode=1});

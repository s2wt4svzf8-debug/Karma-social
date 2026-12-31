// Service worker installation and optional art, using the shipped allowlist.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const events={}, core=[], art=[];
let inflight=0,max=0;
const worker={registration:{scope:'https://example.invalid/'},clients:{claim:async()=>{}},
 addEventListener:(type,fn)=>events[type]=fn,skipWaiting:async()=>{}};
const cache={addAll:async requests=>core.push(...requests.map(r=>r.url)),match:async()=>null,
 put:async req=>art.push(req.url)};
async function run(){
 vm.runInNewContext(fs.readFileSync('public/sw.js','utf8'),{self:worker,URL,
  Request:class{constructor(url){this.url=url.href}},
  caches:{open:async()=>cache,keys:async()=>[]},fetch:async r=>{
    max=Math.max(max,++inflight);await new Promise(r=>setImmediate(r));inflight--;
    if(r.url.endsWith('bear.svg'))throw Error('offline');
    return {ok:true,headers:{get:()=>''}};
  }});
 const fire=(type,data)=>new Promise(resolve=>events[type]({data,waitUntil:resolve}));
 await fire('install');
 assert(core.some(url=>url.endsWith('game.js?v=1.30.0')));
 assert(core.every(url=>!url.includes('/assets/')));
 await fire('activate');
 assert.equal(art.length,0);
 await Promise.all([fire('message','warm-art-1300'),fire('message','warm-art-1300')]);
 assert(!art.some(u=>u.endsWith('bear.svg')));assert(max<=4 && art.length>80);
 assert(art.every(url=>url.includes('/assets/')&&!url.endsWith('-motion.webp')));
 assert.equal(new Set(art).size,art.length);
 for(const url of [...art,...core])assert(fs.existsSync('public'+new URL(url).pathname),url);
 let intercepted=false;
 events.fetch({request:{method:'GET',url:'https://example.invalid/api/accounts/me'},respondWith(){intercepted=true}});
 assert(!intercepted);
 console.log('PASS essential cache',core.length,'optional assets',art.length,'peak parallel downloads',max);
}
run().catch(e=>{console.error(e);process.exitCode=1});

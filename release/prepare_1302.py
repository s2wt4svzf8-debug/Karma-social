"""Owner-only diagnostics, mobile polish, consent and partner rewards for 1.30.2."""
from pathlib import Path
from html import escape
import gzip,re
from v1302.extra import GUIDES
pub=Path('public')
src=Path('release/v1302')
def read(name):return (src/name).read_text()
def save(p,s):
    p=Path(p)
    p.write_text(s)
    if p.parent==pub and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))
def edit(p,*pairs):
    s=Path(p).read_text()
    for before,after in pairs:
        assert s.count(before)==1,(p,before[:65],s.count(before))
        s=s.replace(before,after)
    save(p,s)

for p in [Path('app.py'),*(pub/f for f in ('sw.js','index.html','karma-config.js','online.js'))]:
    s=p.read_text()
    assert '1.30.1' in s
    save(p,s.replace('1.30.1','1.30.2').replace('karma-v1301','karma-v1302'))

edit('karma_ops.py',("'strategy','modes','collection-guide')","'strategy','modes','collection-guide','ranked-guide','rewards-guide')"))
edit('app.py',('import karma_ops\ndef karma_display_eligible','import karma_ops\n'+read('endpoints.py')+'\ndef karma_display_eligible'))
edit(pub/'accounts.js',
 ("'collection-guide':'Skrynių gidas'};","'collection-guide':'Skrynių gidas','ranked-guide':'Reitingas','rewards-guide':'Premijos'};"),
 ("length+'/5'","length+'/'+Object.keys(pages).length"),
 ("  async function show(tab,note=''){",read('diagnostics.js')+"\n  async function show(tab,note=''){"),
 ("    if(tab===4)return players(host);","    if(tab===4)return players(host);\n    if(tab===6)return diagnostics(host,n);"),
 ("'Экономика')].map","'Экономика'),'Debug'].map"),
 ("  function balance(){\n    paintAccess();","  function balance(){\n    if($('kaAdminPanel') && !$('kaAdminPanel').hidden && !$('kmAccess')?.hidden)paintAccess();"),
 ("    if(!current||!adminAllowed)mountPrivateActions(null);","    if(!current||!adminAllowed){window.KarmaShop?.stopMonitor?.();mountPrivateActions(null);}"),
 ("window.KarmaShop={enabled,label,buy,balance,panel,invalidate,","window.KarmaShop={enabled,label,buy,balance,panel,invalidate,stopMonitor,"))
save(pub/'accounts.css',(pub/'accounts.css').read_text()+'\n'+read('diagnostics.css'))
edit(pub/'online.js',
 ("    getRoom: () => room,","""    getRoom: () => room,
    getClockMs: () => !room || room.phase!=='playing' || $('onlineClockWrap').hidden ? null :
      Math.min(room.rules.timer*1000,Math.max(0,localEnd-performance.now())),"""),
 ("    if(myTurn())signalPlayable();","    if(room.turnPending && readyTurn!==clockTurn && myTurn())signalPlayable();"),
 ("    if(label.textContent!==String(left))label.textContent=left;","""    const digits=String(left);
    if(label.textContent===digits && status.contains?.('clockDanger')===(left<=3)
       && status.contains?.('clockWarn')===(left>3 && left<=5))return;
    if(label.textContent!==digits)label.textContent=digits;"""))
edit(pub/'index.html',('<p id="rankedQueueStatus"', '''<a class="koGuide" id="kdRankGuide" href="/ranked-guide" target="_blank" rel="noopener">Kaip skaičiuojamas RP? ↗</a><p id="rankedQueueStatus"'''))
edit(pub/'online.js',("    const qStatus = $('rankedQueueStatus');","""    const qStatus = $('rankedQueueStatus');
    const guide=$('kdRankGuide');
    if(guide){
      guide.hidden=!!queued;
      guide.textContent=({en:'How RP works',ru:'Как начисляют RP'})[document.documentElement.lang]||'Kaip skaičiuojamas RP?';
      guide.textContent+=' ↗';
    }"""))
# Local promotions use the existing guest wallet and never transfer into accounts.
rw=pub/'rewards.js'
s=rw.read_text()
edit(rw,
 (s[s.index('  const localAdEnabled'):s.index('  function guestState')],read('guest.js')),
 ("      totalLimit: 5,","      totalLimit: offer?.totalLimit??5, amounts:offer?.amounts, revision:offer?.revision,"),
 ("          ? { bank: 500, credits: 0 }","          ? { bank: s.amounts?.bank??500, credits: 0 }"),
 ("            ? { bank: 0, credits: 1 }","            ? { bank: 0, credits: s.amounts?.credits??1 }"),
 ("      const value=await loadState(false);","""      if(!active() && window.KarmaAccounts?.hosted){
        await guestOffer();
        if(id!==requestId||!d.open)return;
      }
      const value=await loadState(false);"""),
 ("    state=active()&&freshCache()", "    if(!active()){offer=null;offerSeq++;}\n    state=active()&&freshCache()"),
 ("houseAccount?'KARMA · PARTNER'", "(houseAccount||guestHouse())?'KARMA · PARTNER'"),
 ("      } else if (mode === 'demo' && !account) {","""      } else if ((mode === 'demo'||mode==='house') && !account) {
        if(mode==='house' && (await guestOffer())?.revision!==state.revision){
          state=guestState();throw Error(tr('unavailable'));
        }"""),
 ("        completed = await demo(() => {","""        completed = await demo(async () => {
          if(mode==='house' && (await guestOffer())?.revision!==state.revision){
            state=guestState();throw Error(tr('unavailable'));
          }"""),
 ("    if (tab === 'ads' && s.mode!=='premium')", """    const guide=E('a',({lt:'Kaip veikia premijos?',en:'How rewards work',ru:'Как работают награды'})[document.documentElement.lang]+' ↗','koGuide');
    guide.href='/rewards-guide';guide.target='_blank';guide.rel='noopener';
    if(!busy)root.append(guide);
    if (tab === 'ads' && s.mode!=='premium')"""),
 ("Tikros reklamos dar neįjungtos.","Šiuo metu nėra pasiūlymų už peržiūrą."),
 ("Live ads are not enabled yet.","No viewing rewards are available right now."),
 ("Реклама пока не включена.","Сейчас нет наград за просмотр."))
# Preserve the existing single publisher slot and authenticated ad-free variants.
old=Path('release/v1100/consent.js').read_text()
new=read('gate.js')
nav='<a href="/ranked-guide">Reitingas / Ranked</a><a href="/rewards-guide">Premijos / Rewards</a>'
for name in ['rules','about','modes','strategy','collection-guide',*GUIDES]:
    for kind in ('plain','display','preview'):
        def path(key):
            return Path(f'owner-{key}.html') if kind=='preview' else pub/('info-'+key+('-display' if kind=='display' else '')+'.html')
        template=path('strategy' if name in GUIDES else name).read_text()
        if name in GUIDES:
            lt,en,parts=GUIDES[name]
            ad=''
            if kind=='display':ad=re.search('<aside hidden.*?</aside>',template,re.S)[0]
            if kind=='preview':ad=re.search('<div id="preview-slot".*?</div>',template,re.S)[0]
            body=''
            for lang,i in [('lt',0),('en',2)]:
                body+=f'<article id="{lang}" lang="{lang}">'
                for j,part in enumerate(parts):
                    if j==2 and i==0:body+=ad
                    body+='<h2>'+escape(part[i])+'</h2><p>'+escape(part[i+1])+'</p>'
                body+='</article>'
            template=template[:template.index('<article')]+body+template[template.rindex('</article>')+10:]
            template=template.replace('onrender.com/strategy"',f'onrender.com/{name}"')
            template=re.sub('<title>.*?</title>',f'<title>{lt} / {en} · KARMA</title>',template)
            template=re.sub('<h1>.*?</h1>',f'<h1>{lt} / {en}</h1>',template)
            template=re.sub('<meta name="description" content="[^"]*">',f'<meta name="description" content="{escape(parts[0][1][:156])}">',template)
        if 'href="/ranked-guide"' not in template:
            template=template.replace('</nav></main>',nav+'</nav></main>')
        if kind=='display':
            template=template.replace(old,new)
            assert template.count(new)==1 and template.count('data-ad-slot=')==1
        else:assert 'adsbygoogle.js' not in template
        assert 'href="/ranked-guide"' in template,name
        save(path(name),template)
edit(pub/'sitemap.xml',('</urlset>',''.join(f'<url><loc>https://karma-online.onrender.com/{name}</loc></url>' for name in GUIDES)+'</urlset>'))
print('KARMA 1.30.2 diagnostics, guides and partner rewards ready')

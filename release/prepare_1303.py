"""Public guides by default, explicit ad-free layout previews and local status."""
import gzip
import re
from pathlib import Path
from v1100.guides import GUIDES
from v1302.extra import GUIDES as EXTRA

pub=Path('public')
src=Path('release/v1303')

def save(p,s):
    p.write_text(s)
    if p.parent==pub and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))

def once(s,old,new):
    assert s.count(old)==1,(old[:65],s.count(old))
    return s.replace(old,new)

for p in [Path('app.py'),*(pub/f for f in ('sw.js','index.html','karma-config.js','online.js'))]:
    s=p.read_text()
    assert '1.30.2' in s
    save(p,s.replace('1.30.2','1.30.3').replace('karma-v1302','karma-v1303'))

p=pub/'accounts.js'
s=p.read_text()
a=s.index("      const links=el('div',null,'kmPreview');")
b=s.index('\n    }',a)
s=s[:a]+(src/'links.js').read_text().rstrip()+s[b:]
s=once(s,'  function paintAccess(){',"""  function guideLink(path,label,suffix=''){
    const a=el('a',label+' ↗︎');
    a.href='/'+path+suffix;
    a.target='_blank';
    a.rel='noopener';
    return a;
  }
  function paintAccess(){""")
s=once(s,"row.append(el('span',pages[key]),el('b',", """const label=value==='ok'?guideLink(key,pages[key],'#ad-status'):el('span',pages[key]);
        if(value==='ok')label.className='kmStatusLink';
        row.append(label,el('b',""")
s=once(s,'Tikrinami serverio nustatymai ir reklamos kodas. Parodymas priklauso nuo sutikimo, reklamos pasiūlos ir naršyklės.',
       '„Paruošta“ reiškia, kad kodas įjungtas. Paspaudęs pavadinimą matysi reklamos būseną atvertame puslapyje.')
save(p,s)
p=pub/'accounts.css'
save(p,p.read_text()+'\n'+(src/'links.css').read_text())

for name in ['rules','about',*GUIDES,*EXTRA]:
    p=Path(f'owner-{name}.html')
    text,n=re.subn(r'<div id="preview-slot".*?</div>',f'''<div id="preview-slot" class="notice">
<strong>Maketas be reklamų</strong><br>Čia pažymėta reklamos vieta.
<br><a href="/{name}">Atidaryti viešą puslapį ↗</a></div>''',p.read_text(),flags=re.S)
    assert n==1 and '<script' not in text
    save(p,text)
    p=pub/f'info-{name}-display.html'
    s=p.read_text()
    # Do not reserve an empty box while the library is blocked or not ready.
    # Leave all sizing and rendering of the actual unit to AdSense.
    s=once(s,'.karma-promo{min-height:110px;margin:42px auto}', '''
.karma-promo{margin:0 auto}
.karma-promo:has(ins[data-ad-status="filled"]),.karma-promo:has(ins[data-ad-status="unfill-optimized"]){margin:42px auto}
''')
    s=once(s,'  function requestOnce(){',"""  function report(state){
    if(window.location?.hash==='#ad-status' && slot.dataset)slot.dataset.requestState=state;
  }
  report('waiting');
  function requestOnce(){""")
    s=once(s,'    sent=true;',"""    sent=true;
    report('sent');""")
    s=once(s,'catch{slot.hidden=true;}',"catch{slot.hidden=true;report('failed');}")
    s=once(s,'    if(allowed)requestOnce();',"""    if(allowed)requestOnce();
    else if(!sent)report('denied');""")
    start=s.index("<script>\n(function(){\n  if(location.hash!=='#ad-status')return;")
    end=s.index('</script>',start)
    s=s[:start]+'<script>\n'+(src/'status.js').read_text()+s[end:]
    assert s.count('data-ad-slot=')==s.count('adsbygoogle.js')==1
    save(p,s)

for name in ('privacy','privacy-settings'):
    p=pub/f'info-{name}.html'
    s=p.read_text().replace('taktikos, režimų bei skrynių giduose','taktikos, režimų, skrynių, reitingo ir premijų giduose')
    s=s.replace('Strategy, Modes and Cases guides','Strategy, Modes, Cases, Ranked and Rewards guides')
    save(p,s)
print('KARMA 1.30.3 public guide links and separate owner layouts ready')

"""KARMA 1.8.0. One AdSense for Content unit on each of two editorial pages."""
from pathlib import Path
import gzip

public = Path("public")
def save(path, content):
    path.write_text(content)
    if path.suffix in {".js", ".css", ".html"} and path.name != "sw.js":
        path.with_suffix(path.suffix + ".gz").write_bytes(gzip.compress(content.encode(), mtime=0))

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unexpected source for {old[:45]}")
    return text.replace(old, new)

for path in [Path("app.py"), *(public / n for n in ("index.html", "online.js", "karma-config.js", "sw.js"))]:
    text = path.read_text()
    assert "1.7.1" in text
    save(path, text.replace("1.7.1","1.8.0").replace("karma-v171","karma-v180"))

# Inline the official asynchronous loader exactly once per eligible document.
# No ad tag on the gameplay origin's root, wallet, rewards, or legal documents.
head = '''<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4055430116277748"
  crossorigin="anonymous" onerror="document.documentElement.dataset.adLibrary='failed'"></script>
<style>
.karma-promo{display:block;margin:32px auto 36px;text-align:center;min-width:0}
.karma-promo small{display:none;color:#b5c7d1;font:500 11px/1.6 system-ui;letter-spacing:.11em;text-transform:uppercase;margin-bottom:8px}
.karma-promo:has(ins[data-ad-status="filled"]) small,.karma-promo:has(ins[data-ad-status="unfill-optimized"]) small{display:block}
.karma-promo:has(ins[data-ad-status="unfilled"]),html[data-ad-library="failed"] .karma-promo{display:none}
.karma-promo ins[data-ad-status="unfilled"]{display:none!important}
.karma-status{margin:18px 0 0;padding:12px 16px;border:1px solid #526574;border-radius:12px;color:#dfebf0;background:#112a3b;font:500 14px/1.5 system-ui}
.karma-status b{color:#f3d9aa}
</style>'''
unit = '''<aside class="karma-promo" aria-label="Reklama / Advertisement">
<small>Reklama / Advertisement</small>
<ins class="adsbygoogle"
 style="display:block"
 data-ad-client="ca-pub-4055430116277748"
 data-ad-slot="8798953199"
 data-ad-format="auto"
 data-full-width-responsive="true"></ins>
<script>
(adsbygoogle = window.adsbygoogle || []).push({});
</script></aside>'''
# This optional local readout never retries, sends data or alters ad requests.
inspector = '''<script>
(function(){
  if(location.hash!=='#ad-status')return;
  const box=document.createElement('div'), label=document.createElement('b'), status=document.createElement('span');
  box.className='karma-status';
  box.setAttribute('role','status');
  label.textContent='AdSense · ';
  box.append(label,status);
  document.querySelector('.langlinks').after(box);
  const slot=document.querySelector('.karma-promo ins');
  if(!slot){status.textContent='Šiame puslapio variante reklamos išjungtos.';return;}
  let elapsed=false;
  function paint(){
    const state=slot.getAttribute('data-ad-status');
    const messages={
      filled:'„Google“ pateikė reklamą.',
      unfilled:'„Google“ šį kartą reklamos nepateikė.',
      'unfill-optimized':'Reklamos vietą optimizuoja „Google“.'
    };
    status.textContent=messages[state] || (document.documentElement.dataset.adLibrary==='failed'
      ?'Nepavyko įkelti „Google“ reklamos kodo.'
      :elapsed?'Parodymas dar nepatvirtintas. Patikrink sutikimo langą arba reklamos blokavimą.':'Laukiama „Google“ atsakymo…');
  }
  const obs=new MutationObserver(paint);
  obs.observe(slot,{attributes:true,attributeFilter:['data-ad-status']});
  obs.observe(document.documentElement,{attributes:true,attributeFilter:['data-ad-library']});
  paint();
  setTimeout(function(){elapsed=true;paint()},15000);
})();
</script>'''
for name, anchor in (("rules","<h2>3. Specialios kortos</h2>"),("about",'<div class="grid">')):
    path = public / ("info-"+name+".html")
    base = replace(path.read_text(), "</body>", inspector+"</body>")
    save(path, base)
    live = replace(base, "</head>", head+"</head>")
    assert anchor in live and live.index(anchor)<live.index('<article id="en"')
    live = live.replace(anchor,unit+anchor,1)
    save(public/("info-"+name+"-display.html"),live)

p=Path("app.py")
source=replace(p.read_text(),'async def public_information(request):','''def karma_display_eligible(request):
    import json, karma_pass
    if request.host.split(":")[0].lower() != "karma-online.onrender.com":
        return False
    if os.getenv("KARMA_DISABLE_DISPLAY_ADS") == "1":
        return False
    if not request.cookies.get(accounts.COOKIE):
        return True
    # Fail closed for an unresolved session or a temporarily unavailable account.
    try:
        uid = accounts.identity(request)
        if not uid:
            return False
        row = accounts.DB.execute("SELECT profile FROM karma_users WHERE id=?", (uid,)).fetchone()
        return bool(row) and not karma_pass.state(json.loads(row[0]))["premium"]
    except Exception:
        return False

async def public_information(request):''')
source=replace(source,'    return web.FileResponse(PUBLIC / ("info-"+name+".html"))','''    if name in ("about","rules"):
        suffix = "-display" if karma_display_eligible(request) else ""
        return web.FileResponse(PUBLIC / ("info-"+name+suffix+".html"),
            headers={"Cache-Control":"private, no-store","Referrer-Policy":"strict-origin-when-cross-origin"})
    return web.FileResponse(PUBLIC / ("info-"+name+".html"))''')
save(p,source)
compile(source,"app.py","exec")

lt = ('Puslapiuose „Apie KARMA“ ir „Išsamios taisyklės“ gali būti rodoma „Google AdSense“ reklama. '
      '„Google“ ir jos partneriai gali naudoti IP adresą, įrenginio duomenis, slapukus ir kitus identifikatorius '
      'reklamai parinkti, jos veiksmingumui vertinti bei sukčiavimui aptikti. Su tavo sutikimu reklama gali būti suasmeninta. '
      '<a href="https://policies.google.com/technologies/partner-sites?hl=lt">Kaip „Google“ naudoja duomenis</a>. ')
en = ('The About and How to play pages may show Google AdSense ads. Google and its partners may use your IP address, '
      'device data, cookies and other identifiers to deliver and measure ads and detect fraud. With consent, ads may be personalised. '
      '<a href="https://policies.google.com/technologies/partner-sites?hl=en">How Google uses data</a>. ')
path=public/"info-privacy.html"
s=path.read_text().replace("2026-12-14","2026-12-29").replace("14 December 2026","29 December 2026")
def between(s,start,end,body):
    a=s.index(start)
    b=s.index(end,a)
    return s[:a]+body+s[b:]
s=between(s,'Dabartinėje versijoje rodomos','<a href="/privacy-settings">',lt)
s=between(s,'Live Google advertising','<a href="/privacy-settings#en">',en)
save(path,s)
path=public/"info-privacy-settings.html"
s=between(path.read_text(),"Tikros reklamos","</p>",lt)
s=between(s,"Live ads and Google","</p>",en)
s=between(s,"Prieš aktyvuojant mokamas",'<a href="/privacy">','''EEE, JK ir Šveicarijoje pasirinkimus gali keisti arba sutikimą atšaukti per privatumo nuorodą
<a href="/rules">taisyklių</a> arba <a href="/about">žaidimo aprašymo</a> puslapio apačioje, kai pateikiamas „Google“ sutikimo pranešimas. Taip pat žr. ''')
s=between(s,"Before paid ads",'<a href="/privacy#en">','''In the EEA, UK and Switzerland, use the privacy link at the bottom of
<a href="/rules#en">How to play</a> or <a href="/about#en">About</a> to change or withdraw consent where Google messaging is available. See the ''')
save(path,s)
print("KARMA 1.8.0 display pages ready")

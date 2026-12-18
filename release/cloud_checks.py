"""Run the legacy 37 suites on an assembled 1.7.1 cloud build.

Run python release/cloud_checks.py from a disposable checkout after build-cloud.sh.
Keep the 1.1.8 build-time checks intact. Adapt only a temporary copy of their
fixtures, URLs, protocol fields and UI selectors to the deployed version.
"""
import base64
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave


def prepare(root):
    def edit(test, *pairs):
        file = root / ('test_' + test)
        text = file.read_text()
        for before, after in pairs:
            if before not in text:
                raise RuntimeError(f'{file.name}: outdated fixture {before!r}')
            text = text.replace(before, after)
        file.write_text(text)

    edit("accounts.py", ("'op':'peek','kind':'one'", "'op':'peek','requestId':'qa','matchId':room['matchId'],'kind':'one'"))
    edit("karma.py", ("'op':'move','kind':'take'", "'op':'move','kind':'take','matchId':state['matchId'],'expectedMoves':state['moves']"))
    edit("peek_online.py", ("dict(op='peek',", "dict(op='peek',matchId=room['matchId'],requestId=__import__('secrets').token_hex(8),"))
    for name, old, uid in (("admin", "aa['id'].upper()", "aa['id']"), ("pass", "uid", "uid"), ("redeem", "i", "i")):
        edit(name + ".py", ("os.environ['KARMA_ADMIN_IDS']=" + old,
             'ac.DB.execute("INSERT INTO karma_owner VALUES(1,?)",(' + uid + ',));ac.DB.commit()'))
    edit("reconnect.js", ("vm.createContext({Date:", "vm.createContext({window:{dispatchEvent(e){assert.equal(e.type,'karma-reconnect-failed')}},Event,Date:"))
    edit("admin.py", ("len(me['adminItems'])==len(ac.CAT['store'])",
                      "{item['id'] for item in me['adminItems']}==set(ac.CAT['store'])|set(ac.CAT['case_items'])|{item['id'] for item in ac.karma_pass.C['items']}"),
         ("))['admin']", ")).get('admin',False)"),
         ("os.environ.pop('KARMA_ADMIN_IDS');await", "ac.DB.execute('DELETE FROM karma_owner');ac.DB.commit();await"))
    # Compressed variants are negotiated on the same route as the original.
    edit("rc2_integration.py", ("async with sem, c.get(url+'/'+path) as r:", """asset=path.removesuffix('.gz')
                route=asset[5:-5] if asset.startswith('info-') and asset.endswith('.html') else asset
                encoding='gzip' if path.endswith('.gz') else 'identity'
                async with sem, c.get(url+'/'+route,headers={'Accept-Encoding':encoding},auto_decompress=False) as r:"""))
    edit("cache.js",("precache.every(r=>r.cache==='reload')","precache.every(r=>r.cache===(r.url.includes('?v=1.7.1')?'default':'reload'))"),
         ("precache forces fresh fetch","versioned assets reuse HTTP cache and other assets reload"))
    for name in ("cache.js", "stability.py"):
        edit(name, ("1.1.0-rc2", "1.7.1"))
    edit("web_browser.py", ("karma-v110-rc2-", "karma-v171"))

    def ui(test, *pairs):
        edit(test + "_browser.py", *pairs)

    for name in ("pass", "player", "polish", "shop_layout", "skin_preview"):
        ui(name, ("'#karmaShop'", "'[data-destination=shop]'"))
    for name in ("audio", "card_layout", "card_experience", "gameplay_polish", "player"):
        obj = 'page' if name in ('audio','player') else 'p'
        ui(name, (f"{obj}.click('#quick');", f"{obj}.click('#quick');{obj}.click('#quickClassic');"))
    for obj in ("a", "g"):
        ui("live", (f'await {obj}.click("#quick")', f'await {obj}.click("#quick");await {obj}.click("#quickClassic")'))
    for field, value in (("onlineSeats",2),("onlineTimer",30)):
        ui("live", (f'await a.select_option("#{field}", "{value}")', f"""await a.click('[data-field={field}] [data-value="{value}"]')"""))
    ui("notifications", ("page.click('#krClose');page.locator('#modalCloseX').click();","page.click('#krClose');page.wait_for_selector('#modal', state='hidden');"))
    ui("player", ("page.click('#kxClose');page.click('#modalCloseX');","page.click('#kxClose');page.wait_for_selector('#modal', state='hidden');"))
    for obj in ('page','page2'):
        ui("player", (f"{obj}.click('[data-destination=shop]');",f"{obj}.click('[data-destination=shop]');{obj}.click('[data-collection-tab=gifts]');"))
    # A signed-in season fixture must also supply the active account ID.
    ui("season", ("window.KarmaAccounts.active=()=>true;",
                  "window.KarmaAccounts.active=()=>true;window.KarmaAccounts.get=()=>({id:'season-test'});"))
    ui("pass", ("""page.click('[data-destination=shop]');page.locator('[data-collection-tab="owned"]').click()""",
                "page.click('[data-destination=profile]');page.locator('[data-profile-tab=inventory]').click()"))
    ui("polish", ("""page.locator('[data-kr-open="ads"]').click()""","""page.click('[data-collection-tab=gifts]');page.locator('[data-kr-open="ads"]').click()"""),
       ('fixture={"account":','fixture={"privateActions":Path("owner-panel.html").read_text(),"account":'),
       ("window.__fixture.admin=false;","window.__fixture.admin=false;delete window.__fixture.privateActions;"),
       ("document.querySelector('#kaAdmin').hidden","!document.querySelector('#kaAdmin')"))
    ui("shop_layout",(".collectionBanner",".categoryOffers"),("'owned','packs','daily'","'gifts','packs','cases'"),("count()==26","count()==34"))
    ui("skin_preview",("triggers.count()==26","triggers.count()==page.locator('.collectionCard').count()==34"),
       ("all 26 backs","all 34 backs"),("for i in [0,1,25]","for i in [0,1,triggers.count()-1]"),
       ("page.click('#skinPreviewClose')","page.click('#skinPreviewDialog .karmaNativeBack')"),
       ("ok(page.locator('[data-skin-preview]').count()==0,f'{w} table unchanged')",
        "ok(page.locator('[data-skin-preview]').count()==page.locator('.collectionCard').count()>0,f'{w} all tables have previews')"))

    # The WAV fixture is absent from Git. Verify against the hash of the
    # deployed 1.4.1-rc1 audio, then exercise the actual WebAudio renderer.
    wav = root / 'test_reports/metal_alert_reference.wav'
    wav.parent.mkdir(exist_ok=True)
    alert = re.search(r"metalAlertPCM =\s*'([^']+)'", (root/'public/experience.js').read_text())
    with wave.open(str(wav),'wb') as audio:
        audio.setparams((1,2,44100,0,'NONE','NONE'))
        audio.writeframes(base64.b64decode(alert[1]))
    assert hashlib.sha256(wav.read_bytes()).hexdigest() == '661f52e46f6e2a404029f5191779aa873f5218f7f1c642574ab1eea5c60996ad'


if __name__ == '__main__':
    source = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for pattern in ('*.py','test_*.js','*_catalog.json','owner-panel.html','commerce.sql'):
            for path in source.glob(pattern):
                shutil.copyfile(path, root/path.name)
        shutil.copytree(source/'public',root/'public')
        prepare(root)
        subprocess.run([sys.executable,'run_checks.py'],cwd=root,check=True)

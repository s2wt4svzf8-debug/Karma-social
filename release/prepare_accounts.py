from pathlib import Path
import shutil, subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:120],s.count(old));p.write_text(s.replace(old,new,1))
for f in ("app.py","public/index.html","public/online.js","public/karma-config.js","public/sw.js"):
 p=Path(f);p.write_text(p.read_text().replace("1.3.0-rc1","1.3.1-rc1").replace("karma-v130-security-rc1","karma-v131-accounts-rc1"))
p=Path("accounts.py");s=p.read_text()
a=s.index("def owner_setup_available():");b=s.index("\n\nasync def me(",a)
s=s[:a]+'''def owner_setup_available():
    return False

async def owner_setup(request):
    guard(request)
    return fail("Prieiga negalima.",403)

def is_admin(uid):
    return bool(uid and DB is not None and DB.execute(
        "SELECT 1 FROM karma_owner o JOIN karma_users u ON u.id=o.user_id WHERE o.slot=1 AND o.user_id=?", (uid,)
    ).fetchone())
'''+s[b:];p.write_text(s)
edit("accounts.py","SELECT id,email,external_id,profile,bank,credits FROM karma_users WHERE id=?","SELECT id,email,external_id,profile,bank,credits,password FROM karma_users WHERE id=?")
edit("accounts.py",'        method="social" if r[2] else "email",','        method="email" if r[6] else "social",\n        linkedGoogle=bool(r[2]),')
edit("accounts.py",'    verifier = secrets.token_urlsafe(48)','''    linking=request.query.get("link")=="1"
    if linking and (provider!="google" or not identity(request)):
        return fail("Prisijunk prie savo KARMA paskyros.",401)
    verifier = secrets.token_urlsafe(48)''')
edit("accounts.py",'    return r\n\n\nasync def oauth_callback(request):','''    r.set_cookie("karma_link_session", digest(request.cookies.get(COOKIE,"")) if linking else "none",
                 max_age=600,httponly=True,secure=True,samesite="Lax",path="/api/accounts/oauth/callback")
    return r

def link_google_identity(uid,external):
    with DB:
        existing=DB.execute("SELECT id FROM karma_users WHERE external_id=?",(external,)).fetchone()
        if existing and existing[0]!=uid:return False
        row=DB.execute("SELECT external_id,password FROM karma_users WHERE id=?",(uid,)).fetchone()
        if not row or not row[1] or (row[0] and row[0]!=external):return False
        return DB.execute("UPDATE karma_users SET external_id=? WHERE id=? AND (external_id IS NULL OR external_id=?)",(external,uid,external)).rowcount==1

async def oauth_callback(request):''')
edit("accounts.py",'    code = request.query.get("code", "")','''    code = request.query.get("code", "")
    link_session=request.cookies.get("karma_link_session","none")
    linking=link_session!="none"
    link_uid=identity(request) if linking else None''')
edit("accounts.py",'        if not verifier or not code:','''        if linking and (not link_uid or not hmac.compare_digest(link_session,digest(request.cookies.get(COOKIE,"")))):
            raise ValueError()
        if not verifier or not code:''')
edit("accounts.py",'        row = DB.execute("SELECT id FROM karma_users WHERE external_id=?", (external,)).fetchone()','''        if linking:
            if identity(request)!=link_uid:
                raise ValueError()
            if not link_google_identity(link_uid,external):
                result=web.HTTPFound("/?account_link_conflict=1")
            else:
                result=session(request,link_uid,web.HTTPFound("/?account_ok=1"))
            result.del_cookie(FLOW,path="/api/accounts/oauth/callback")
            result.del_cookie("karma_link_session",path="/api/accounts/oauth/callback")
            result.headers["Cache-Control"]="no-store"
            return result
        row = DB.execute("SELECT id FROM karma_users WHERE external_id=?", (external,)).fetchone()''')
edit("accounts.py",'    result.del_cookie(FLOW, path="/api/accounts/oauth/callback")','    result.del_cookie(FLOW, path="/api/accounts/oauth/callback")\n    result.del_cookie("karma_link_session",path="/api/accounts/oauth/callback")')
edit("public/index.html",'<label id="kaReferralLabel" hidden>Pakvietimo kodas (nebūtinas)<input id="kaReferral" maxlength="25" autocomplete="off" placeholder="KARMA kodas"></label>','<details id="kaReferralDetails" hidden><summary>Turi pakvietimo kodą?</summary><label id="kaReferralLabel" hidden>Pakvietimo kodas (nebūtinas)<input id="kaReferral" maxlength="25" autocomplete="off" placeholder="KARMA kodas"></label></details>')
edit("public/index.html",'<section id="kaSecurityPanel"','<button id="kaLinkGoogle" type="button" class="kaBtn" hidden>Susieti Google paskyrą</button><section id="kaSecurityPanel"')
p=Path("public/accounts.js");s=p.read_text()
s=s.replace("    $('kaSignedIn').hidden = !current;","""    $('kaSignedIn').hidden = !current;
    dialog.dataset.authGuest=String(!current);
    $('kaProviderApple').hidden=!providers.includes('apple');
    $('kaProviderGoogle').hidden=!providers.includes('google');
    $('kaLinkGoogle').hidden=!current||current.method!=='email'||current.linkedGoogle||!providers.includes('google');
    $('kaLinkGoogle').textContent=({lt:'Susieti Google paskyrą',en:'Link Google account',ru:'Связать аккаунт Google'})[lang]||'Susieti Google paskyrą';""",1)
s=s.replace("    $('kaProviderNote').hidden = providers.length === 2;","    $('kaProviderNote').hidden = true;")
s=s.replace("    $('kaReferralLabel').hidden = m !== 'register';","    $('kaReferralLabel').hidden = m !== 'register';\n    $('kaReferralDetails').hidden=m!=='register';\n    if(m!=='register')$('kaReferralDetails').open=false;")
s=s.replace("    $('kaOwnerSetup').hidden = !current || !ownerSetup || adminAllowed;","    $('kaOwnerSetup').hidden = true;")
s=s.replace("  $('kaProviderGoogle').addEventListener('click', () => {","  $('kaLinkGoogle').addEventListener('click',()=>{if(current&&!current.linkedGoogle&&providers.includes('google'))location.assign('/api/accounts/oauth/google?link=1');});\n  $('kaProviderGoogle').addEventListener('click', () => {",1)
s=s.replace("      if (params.has('account_error')) {","      if(params.has('account_link_conflict')){open();error='Šis Google prisijungimas jau susietas su kita KARMA paskyra. Abi paskyros išsaugotos.';paint();}\n      else if (params.has('account_error')) {",1)
p.write_text(s)
p=Path("public/accounts.css")
with p.open("a") as f:f.write("""
#karmaAccountDialog[data-auth-guest=true]{overflow:hidden;overscroll-behavior:none;max-height:calc(100dvh - 16px)}
#karmaAccountDialog[data-auth-guest=true]>.kaPanel{padding:14px;gap:7px}
#karmaAccountDialog[data-auth-guest=true] .kaHeader{align-items:center}
#karmaAccountDialog[data-auth-guest=true] .kaHeader h2{font-size:20px;margin:2px 0}
#karmaAccountDialog[data-auth-guest=true] #kaGuestForm>p,#karmaAccountDialog[data-auth-guest=true] .kaGuest{display:none}
#karmaAccountDialog[data-auth-guest=true] .kaTabs{margin:7px 0!important}
#karmaAccountDialog[data-auth-guest=true] .kaForm{gap:6px}
#karmaAccountDialog[data-auth-guest=true] .kaForm label{gap:3px}
#karmaAccountDialog[data-auth-guest=true] .kaForm input{min-height:44px;padding:8px 10px}
#karmaAccountDialog[data-auth-guest=true] .kaDivider{margin:7px 0!important}
#karmaAccountDialog[data-auth-guest=true] #kaMessage:empty,#karmaAccountDialog[data-auth-guest=true] #kaContinue{display:none}
#kaReferralDetails summary{font-size:12px;color:#d9b979;cursor:pointer;padding:4px 0}
#karmaAccountDialog [hidden]{display:none!important}
@media(max-height:570px){#karmaAccountDialog[data-auth-guest=true]{overflow:auto;max-height:calc(100dvh - 16px)}}
""")
if shutil.which("node"):subprocess.run(["node","--check","public/accounts.js"],check=True)
print("KARMA 1.3.1: singleton owner only, authenticated Google linking, compact guest UI",flush=True)

from pathlib import Path
import shutil, subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:120],s.count(old));p.write_text(s.replace(old,new,1))
for f in ("app.py","public/index.html","public/online.js","public/karma-config.js","public/sw.js"):
 p=Path(f);p.write_text(p.read_text().replace("1.2.0-rc1","1.3.0-rc1").replace("karma-v120-cloud-rc1","karma-v130-security-rc1"))
# Avoid unlimited distributed login guesses against a single account.
edit("accounts.py","LIMITS = defaultdict(deque)","LIMITS = defaultdict(deque)\nLOGIN_LIMITS = defaultdict(deque)")
edit("accounts.py","def password_hash(password, salt=None):",'''def account_login_limit(email):
    key=digest(email)
    t=time.monotonic()
    if len(LOGIN_LIMITS)>=4096:
        for k,q in list(LOGIN_LIMITS.items()):
            if not q or t-q[-1]>600:LOGIN_LIMITS.pop(k,None)
        if key not in LOGIN_LIMITS and len(LOGIN_LIMITS)>=4096:return False
    q=LOGIN_LIMITS[key]
    while q and t-q[0]>600:q.popleft()
    if len(q)>=8:return False
    q.append(t)
    return True

def password_hash(password, salt=None):''')
edit("accounts.py",'    else:\n        row = DB.execute("SELECT id,password FROM karma_users WHERE email=?", (email,)).fetchone()','''    else:
        if not account_login_limit(email):
            return fail("Per daug bandymų. Pabandyk vėliau.",429)
        row = DB.execute("SELECT id,password FROM karma_users WHERE email=?", (email,)).fetchone()''')
edit("accounts.py",'        uid = row[0]\n    return session(request, uid, respond({"account": user(uid)}))','''        uid = row[0]
        latest=DB.execute("SELECT password FROM karma_users WHERE id=?",(uid,)).fetchone()
        if not latest or latest[0]!=row[1]:
            return fail("Neteisingi prisijungimo duomenys.",401)
        LOGIN_LIMITS.pop(digest(email),None)
    return session(request, uid, respond({"account": user(uid)}))''')
# Existing account IDs, wallet and profile remain untouched.
edit("accounts.py","async def logout(request):",'''async def password_change(request):
    guard(request)
    uid=identity(request)
    if not uid:return fail("Prisijunk prie paskyros.",401)
    if not limit(request):return fail("Per daug bandymų.",429)
    try:
        body=await request.json()
        old=body.get("current_password","")
        new=body.get("new_password","")
        if not isinstance(old,str) or not isinstance(new,str) or not 10<=len(old)<=128 or not 12<=len(new)<=128 or old==new:
            return fail("Naujas slaptažodis: 12–128 simbolių, kitoks nei dabartinis.")
        row=DB.execute("SELECT password FROM karma_users WHERE id=?",(uid,)).fetchone()
        if not row or not row[0]:return fail("Slaptažodį valdo prisijungimo teikėjas.",400)
        stored=row[0]
        if not account_login_limit("password-change:"+uid):return fail("Per daug bandymų.",429)
        got=await asyncio.to_thread(password_hash,old,stored.split(":")[0])
        if not hmac.compare_digest(stored,got):return fail("Neteisingas dabartinis slaptažodis.",401)
        hashed=await asyncio.to_thread(password_hash,new)
        if identity(request)!=uid:return fail("Prisijunk iš naujo.",401)
        with DB:
            changed=DB.execute("UPDATE karma_users SET password=? WHERE id=? AND password=?",(hashed,uid,stored)).rowcount
            if changed!=1:return fail("Prisijunk iš naujo.",409)
            DB.execute("DELETE FROM karma_sessions WHERE user_id=?",(uid,))
        LOGIN_LIMITS.pop(digest("password-change:"+uid),None)
        return session(request,uid,respond({"ok":True,"account":user(uid)}))
    except (ValueError,TypeError,AttributeError):
        return fail("Neteisingi duomenys.")

async def logout_others(request):
    guard(request)
    uid=identity(request)
    if not uid:return fail("Prisijunk prie paskyros.",401)
    if not limit(request):return fail("Per daug bandymų.",429)
    with DB:
        DB.execute("DELETE FROM karma_sessions WHERE user_id=? AND digest<>?",(uid,digest(request.cookies.get(COOKIE,""))))
    return respond({"ok":True})

async def logout(request):''')
edit("accounts.py",'    app.router.add_post("/api/accounts/logout", logout)','''    app.router.add_post("/api/accounts/logout", logout)
    app.router.add_post("/api/accounts/password-change", password_change)
    app.router.add_post("/api/accounts/logout-others", logout_others)''')
# Verify that a session still belongs to an existing account.
edit("accounts.py",'        "SELECT user_id FROM karma_sessions WHERE digest=? AND expires>?", (digest(token), int(time.time()))','        "SELECT s.user_id FROM karma_sessions s JOIN karma_users u ON u.id=s.user_id WHERE s.digest=? AND s.expires>?", (digest(token), int(time.time()))')
# Account security UI. Password inputs are never saved in browser storage.
edit("public/index.html",'<button id="kaLogout" type="button" class="kaBtn" style="width:100%">Atsijungti</button>','''<section id="kaSecurityPanel" style="margin:12px 0;display:grid;gap:8px" data-no-i18n>
<details id="kaPasswordDetails"><summary class="kaBtn" id="kaSecurityTitle">🔒 Keisti slaptažodį</summary>
<form id="kaSecurityForm" class="kaForm" style="margin-top:8px">
<label><span id="kaCurrentLabel">Dabartinis slaptažodis</span><input id="kaCurrentPassword" type="password" autocomplete="current-password" minlength="10" maxlength="128" required></label>
<label><span id="kaNewLabel">Naujas slaptažodis</span><input id="kaNewPassword" type="password" autocomplete="new-password" minlength="12" maxlength="128" required></label>
<label><span id="kaRepeatLabel">Pakartok naują slaptažodį</span><input id="kaRepeatPassword" type="password" autocomplete="new-password" minlength="12" maxlength="128" required></label>
<button id="kaChangePassword" type="submit" class="kaBtn primary">Išsaugoti</button></form></details>
<button id="kaLogoutOthers" type="button" class="kaBtn">Atsijungti kituose įrenginiuose</button>
<p id="kaSecurityStatus" role="status" aria-live="polite"></p></section>
<button id="kaLogout" type="button" class="kaBtn" style="width:100%">Atsijungti</button>''')
edit("public/accounts.js","    $('kaSignedIn').hidden = !current;",'''    $('kaSignedIn').hidden = !current;
    $('kaPasswordDetails').hidden=current?.method!=='email';
    const secLabels={
      lt:['🔒 Keisti slaptažodį','Dabartinis slaptažodis','Naujas slaptažodis','Pakartok naują slaptažodį','Išsaugoti','Atsijungti kituose įrenginiuose'],
      en:['🔒 Change password','Current password','New password','Repeat new password','Save','Sign out other devices'],
      ru:['🔒 Изменить пароль','Текущий пароль','Новый пароль','Повторите пароль','Сохранить','Выйти на других устройствах']
    }[lang]||[];
    ['kaSecurityTitle','kaCurrentLabel','kaNewLabel','kaRepeatLabel','kaChangePassword','kaLogoutOthers'].forEach((id,i)=>{if(secLabels[i])text(id,secLabels[i]);});''')
edit("public/accounts.js","  $('kaLogout').addEventListener('click', async () => {",'''  const securityMessage=(lt,en,ru)=>({lt,en,ru}[window.KarmaI18n?.language||document.documentElement.lang]||lt);
  $('kaSecurityForm').addEventListener('submit',async e=>{
    e.preventDefault();if(busy||!current)return;
    const old=$('kaCurrentPassword').value,next=$('kaNewPassword').value;
    if(next!==$('kaRepeatPassword').value){text('kaSecurityStatus',securityMessage('Slaptažodžiai nesutampa.','Passwords do not match.','Пароли не совпадают.'));return;}
    busy=true;$('kaChangePassword').disabled=true;
    try{
      const r=await api('password-change',{current_password:old,new_password:next});
      receive(r.account);$('kaSecurityForm').reset();$('kaPasswordDetails').open=false;
      text('kaSecurityStatus',securityMessage('Slaptažodis pakeistas. Kitos sesijos atšauktos.','Password changed. Other sessions revoked.','Пароль изменён. Другие сеансы завершены.'));
    }catch(e){text('kaSecurityStatus',msg(e));}
    finally{busy=false;$('kaChangePassword').disabled=false;paint();}
  });
  $('kaLogoutOthers').addEventListener('click',async()=>{
    if(busy||!current)return;
    busy=true;$('kaLogoutOthers').disabled=true;
    try{await api('logout-others');text('kaSecurityStatus',securityMessage('Kitos sesijos atšauktos.','Other sessions revoked.','Другие сеансы завершены.'));}
    catch(e){text('kaSecurityStatus',msg(e));}
    finally{busy=false;$('kaLogoutOthers').disabled=false;paint();}
  });
  dialog.addEventListener('close',()=>{$('kaSecurityForm').reset();$('kaPasswordDetails').open=false;});
  $('kaLogout').addEventListener('click', async () => {''')
if shutil.which("node"):subprocess.run(["node","--check","public/accounts.js"],check=True)
print("KARMA security RC: password change, session revocation, per-account login rate limit",flush=True)

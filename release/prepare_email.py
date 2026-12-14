from pathlib import Path
import shutil,subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:120],s.count(old));p.write_text(s.replace(old,new,1))
for f in ("app.py","public/index.html","public/online.js","public/karma-config.js","public/sw.js"):
 p=Path(f);p.write_text(p.read_text().replace("1.3.2-rc1","1.3.3-rc1").replace("karma-v132-stability-rc1","karma-v133-email-rc1"))
edit("app.py","accounts.routes(app)","accounts.routes(app)\nimport account_mail\naccount_mail.routes(app)")
edit("accounts.py",'    data={"account":user(uid),"providers":sorted(PROVIDERS)}','''    data={"account":user(uid),"providers":sorted(PROVIDERS)}
    import account_mail
    mail=account_mail.config(uid)
    if mail:data["emailRecovery"]=mail''')
edit("public/index.html",'<div class="kaDivider" style="margin:14px 0">ARBA</div>','<a id="kaForgot" href="/account-recovery#request" hidden style="display:block;text-align:center;color:#e5ca95;font-size:12px;margin:6px 0">Pamiršai slaptažodį?</a><div class="kaDivider" style="margin:14px 0">ARBA</div>')
edit("public/index.html",'<button id="kaLinkGoogle"','<a id="kaVerifyEmail" class="kaBtn" href="/account-recovery#verify-request" hidden>Patvirtinti el. paštą</a><button id="kaLinkGoogle"')
edit("public/accounts.js","  function paint() {","  let mailConfig=null;\n  function paint() {")
edit("public/accounts.js","    $('kaSignedIn').hidden = !current;","""    $('kaSignedIn').hidden = !current;
    $('kaForgot').hidden=!!current||mode!=='login'||!mailConfig?.available;
    $('kaVerifyEmail').hidden=!current||!mailConfig?.canVerify;""")
edit("public/accounts.js","      providers = data.providers || [];","      providers = data.providers || [];\n      mailConfig=data.emailRecovery||null;")
# A future recovery token cannot remain usable after password change.
# Existing tokens are only present when mail schema is deployed; don't touch
# production schema while feature is disabled.
edit("accounts.py",'        LOGIN_LIMITS.pop(digest("password-change:"+uid),None)','''        import account_mail
        if account_mail.enabled():
            with DB:DB.execute("DELETE FROM karma_email_tokens WHERE user_id=? AND purpose='reset'",(uid,))
        LOGIN_LIMITS.pop(digest("password-change:"+uid),None)''')
for f in ("public/accounts.js","account-recovery.js"):
 if shutil.which("node"):subprocess.run(["node","--check",f],check=True)
print("KARMA email recovery candidate, disabled without explicit provider configuration",flush=True)

"""KARMA email verification/recovery; configured only with a real mail sender.
Raw tokens are never persisted or logged. Confirmation requires POST.
"""
import asyncio, os, re, secrets, time
from pathlib import Path
from aiohttp import web, ClientSession, ClientTimeout
import accounts as ac

TOKEN_RE=re.compile(r"[A-Za-z0-9_-]{43}")
EMAIL_RE=re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
TTL={"verify":1800,"reset":900}
COOLDOWN=120
GENERIC={"ok":True}

def enabled():
    return (os.getenv("KARMA_MAIL_ENABLED")=="1"
            and bool(os.getenv("KARMA_RESEND_API_KEY"))
            and bool(os.getenv("KARMA_MAIL_FROM"))
            and ac.PUBLIC_URL.startswith("https://"))

def recipient_allowed(uid,email):
    # The Resend sandbox sender cannot deliver to arbitrary players.
    # Restrict test mode to the existing owner or an explicitly configured test address.
    if "onboarding@resend.dev" not in os.getenv("KARMA_MAIL_FROM","").lower():
        return True
    test_email=os.getenv("KARMA_MAIL_TEST_EMAIL","").strip().lower()
    return bool(ac.is_admin(uid) or (test_email and email and email.lower()==test_email))

def verified(uid,email):
    return bool(uid and email and ac.DB.execute(
        "SELECT 1 FROM karma_email_verified WHERE user_id=? AND email=?",(uid,email)).fetchone())

def config(uid):
    if not enabled():return None
    row=ac.DB.execute("SELECT email,password,external_id FROM karma_users WHERE id=?",(uid,)).fetchone() if uid else None
    return dict(available=True,canVerify=bool(row and row[0] and row[1] and recipient_allowed(uid,row[0]) and not verified(uid,row[0])),
                verified=bool(row and verified(uid,row[0])))

async def send_mail(email,kind,token):
    # No credentials or token URLs in the application log. Disable mail tracking
    # at Resend before production. Fragment keeps token out of HTTP request URLs.
    title="KARMA · "+("Confirm your email" if kind=="verify" else "Reset your password")
    url=ac.PUBLIC_URL+"/account-recovery#"+kind+":"+token
    body=("Confirm your KARMA email address" if kind=="verify" else "Reset your KARMA password")
    content=body+".\n\n"+url+"\n\nThis link expires in "+str(TTL[kind]//60)+" minutes. If you did not request it, ignore this email."
    async with ClientSession(timeout=ClientTimeout(total=10)) as http:
        async with http.post("https://api.resend.com/emails",
            headers={"Authorization":"Bearer "+os.environ["KARMA_RESEND_API_KEY"]},
            json={"from":os.environ["KARMA_MAIL_FROM"],"to":[email],"subject":title,"text":content}) as response:
            if response.status not in (200,201):
                raise RuntimeError("Email delivery unavailable")

def issue(uid,email,kind):
    now=int(time.time())
    token=secrets.token_urlsafe(32)
    digest=ac.digest(token)
    with ac.DB:
        ac.DB.execute("DELETE FROM karma_email_tokens WHERE expires<?",(now,))
        # At most one active link per purpose and account.
        row=ac.DB.execute("SELECT created FROM karma_email_tokens WHERE user_id=? AND purpose=?",(uid,kind)).fetchone()
        if row and row[0]>now-COOLDOWN:return None
        ac.DB.execute("DELETE FROM karma_email_tokens WHERE user_id=? AND purpose=?",(uid,kind))
        ac.DB.execute("INSERT INTO karma_email_tokens VALUES(?,?,?,?,?,?)",(digest,uid,email,kind,now,now+TTL[kind]))
    return token

async def request_link(request):
    ac.guard(request)
    if not enabled():return ac.fail("Email service not configured.",503)
    if not ac.limit(request):return ac.fail("Too many requests.",429)
    try:
        b=await request.json()
        kind=b.get("purpose")
        if kind not in TTL:return ac.fail("Invalid request.")
        uid=None
        if kind=="verify":
            uid=ac.identity(request)
            if not uid:return ac.fail("Sign in first.",401)
            row=ac.DB.execute("SELECT id,email,password,external_id FROM karma_users WHERE id=?",(uid,)).fetchone()
        else:
            email=b.get("email","")
            if not isinstance(email,str) or len(email)>254 or not EMAIL_RE.fullmatch(email.strip()):
                return ac.fail("Invalid email.")
            row=ac.DB.execute("SELECT id,email,password,external_id FROM karma_users WHERE email=?",(email.strip().lower(),)).fetchone()
        # Generic response prevents direct account enumeration; minimum response
        # delay also limits obvious timing differences (network timing can vary).
        start=time.monotonic()
        if row and row[1] and row[2]:
            uid,email,_,external=row
            allowed=(kind=="verify" and not verified(uid,email)) or (
                kind=="reset" and verified(uid,email) and not external)
            if allowed and recipient_allowed(uid,email):
                token=issue(uid,email,kind)
                if token:
                    try:
                        await send_mail(email,kind,token)
                    except Exception:
                        # Keep cooldown on failed delivery to prevent repeated provider calls.
                        # Never print the API response or address.
                        print("KARMA mail provider unavailable",flush=True)
                        if kind=="verify":return ac.fail("Email delivery unavailable. Try again later.",503)
        await asyncio.sleep(max(0,1.0-(time.monotonic()-start)))
        return ac.respond(GENERIC)
    except (ValueError,TypeError,AttributeError):return ac.fail("Invalid request.")

async def confirm(request):
    ac.guard(request)
    if not enabled():return ac.fail("Email service not configured.",503)
    if not ac.limit(request):return ac.fail("Too many requests.",429)
    try:
        b=await request.json()
        kind,token=b.get("purpose"),b.get("token")
        if kind not in TTL or not isinstance(token,str) or not TOKEN_RE.fullmatch(token):return ac.fail("Invalid or expired link.")
        key=ac.digest(token)
        def lookup():
            return ac.DB.execute("SELECT t.user_id,t.email,u.password,u.external_id FROM karma_email_tokens t JOIN karma_users u ON u.id=t.user_id AND u.email=t.email WHERE t.digest=? AND t.purpose=? AND t.expires>?",(key,kind,int(time.time()))).fetchone()
        row=lookup()
        if not row:return ac.fail("Invalid or expired link.")
        uid,email,stored,external=row
        if not recipient_allowed(uid,email):return ac.fail("Invalid or expired link.")
        if kind=="verify":
            if ac.identity(request)!=uid:return ac.fail("Sign in to the correct KARMA account first.",401)
            with ac.DB:
                if ac.DB.execute("DELETE FROM karma_email_tokens WHERE digest=?",(key,)).rowcount!=1:return ac.fail("Invalid or expired link.")
                ac.DB.execute("INSERT INTO karma_email_verified VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET email=excluded.email,verified_at=excluded.verified_at",(uid,email,int(time.time())))
            return ac.respond({"ok":True})
        # Linked identities are intentionally excluded: a password reset must not
        # leave an unverified third-party credential attached to the recovered account.
        pw=b.get("password","")
        if not stored or external or not verified(uid,email):return ac.fail("Invalid or expired link.")
        if not isinstance(pw,str) or not 12<=len(pw)<=128:return ac.fail("Password must contain 12–128 characters.")
        hashed=await asyncio.to_thread(ac.password_hash,pw)
        with ac.DB:
            if lookup()!=row or ac.DB.execute("DELETE FROM karma_email_tokens WHERE digest=?",(key,)).rowcount!=1:return ac.fail("Invalid or expired link.")
            if ac.DB.execute("UPDATE karma_users SET password=? WHERE id=? AND password=? AND external_id IS NULL",(hashed,uid,stored)).rowcount!=1:
                raise ValueError("Account changed")
            ac.DB.execute("DELETE FROM karma_sessions WHERE user_id=?",(uid,))
            ac.DB.execute("DELETE FROM karma_email_tokens WHERE user_id=?",(uid,))
        return ac.respond({"ok":True})
    except (ValueError,TypeError,AttributeError):return ac.fail("Invalid or expired link.")

async def page(request):
    if not enabled():raise web.HTTPNotFound()
    return web.Response(text=Path(__file__).with_name("account-recovery.html").read_text(),
        content_type="text/html",headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
        "Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"})

async def page_js(request):
    if not enabled():raise web.HTTPNotFound()
    return web.Response(text=Path(__file__).with_name("account-recovery.js").read_text(),
        content_type="application/javascript",headers={"Cache-Control":"no-store"})

def routes(app):
    app.router.add_post("/api/accounts/email/request",request_link)
    app.router.add_post("/api/accounts/email/confirm",confirm)
    app.router.add_get("/account-recovery",page)
    app.router.add_get("/account-recovery.js",page_js)

# Read-only diagnostic data. Never include player, card or session details.
def inspect_slots():
    result={}
    for name in karma_ops.PAGES:
        path=PUBLIC/("info-"+name+"-display.html")
        data=path.read_text() if path.is_file() else ""
        result[name]=(data.count('data-ad-slot="8798953199"')==1 and
                      data.count('adsbygoogle.js')==1 and 'CONSENT_API_READY' in data)
    return result

slot_markup=inspect_slots()

async def owner_diagnostics(request):
    accounts.guard(request)
    uid=accounts.identity(request)
    if not uid or not accounts.is_admin(uid):
        raise web.HTTPForbidden()
    state=rewards.state(uid)
    import karma_pass
    premium=karma_pass.state(accounts.user(uid)["profile"])["premium"]
    matches=[r for r in ROOMS.values() if r['phase']=='playing']
    production=request.host.split(':')[0].lower()=='karma-online.onrender.com'
    slots={name:('missing' if not present else 'off' if not karma_ops.display(name)
                 else 'premium' if premium else 'ok' if production else 'host')
           for name,present in slot_markup.items()}
    return accounts.respond(dict(version=VERSION,playing=len(matches),
        solo=sum(bool(r['rules'].get('solo')) for r in matches),queue=len(RANK_QUEUE),
        quality=dict(_quality_counts) if _quality_minute==int(time.monotonic()//60) else {},
        rewards=state['mode'],slots=slots))

async def guest_offer(request):
    accounts.guard(request)
    cfg=commerce.settings
    if request.cookies.get(accounts.COOKIE) or rewards.MODE!='house' or not cfg['enabled']:
        return accounts.respond(dict(mode='off'))
    return accounts.respond(dict(mode='house',amounts=dict(bank=cfg['bank'],credits=cfg['credits']),
        totalLimit=cfg['limit'],revision=cfg['revision']))

app.router.add_get('/api/owner-diagnostics',owner_diagnostics)
app.router.add_get('/api/guest-offer',guest_offer)

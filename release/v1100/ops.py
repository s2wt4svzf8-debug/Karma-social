"""Private account actions on the game's single database writer."""
import json, time, os, re
import accounts as ac
import karma_pass as kp

PAGES = ('rules','about','strategy','modes','collection-guide')
DURATIONS = {0, 86400, 604800, -1}

def blocked(profile):
    until = profile.get('blockedUntil', 0)
    return until == -1 or until > time.time()

def display(name):
    if name not in PAGES or os.getenv('KARMA_DISABLE_DISPLAY_ADS') == '1' or ac.DB is None:
        return False
    row=ac.DB.execute('SELECT skin FROM karma_admin_audit WHERE skin IN (?,?) ORDER BY id DESC LIMIT 1',
                      ('display:'+name+':0','display:'+name+':1')).fetchone()
    return not row or row[0].endswith(':1')

def metrics():
    import rewards
    db=ac.DB
    users,bank,credits=db.execute('SELECT COUNT(*),SUM(bank),SUM(credits) FROM karma_users').fetchone()
    rooms=[r for r in rewards.ROOMS.values() if r['phase'] in ('playing','lobby')]
    online=sum(1 for r in rooms for p in r['players'] if p.get('ws') is not None and not p['ws'].closed)
    review=db.execute("SELECT COUNT(*) FROM karma_orders WHERE state IN ('review','refund_review')").fetchone()[0]
    state={name:os.getenv('KARMA_DISABLE_DISPLAY_ADS')!='1' for name in PAGES}
    switches=db.execute("SELECT skin,MAX(id) FROM karma_admin_audit WHERE skin LIKE 'display:%' GROUP BY skin ORDER BY MAX(id)").fetchall()
    if os.getenv('KARMA_DISABLE_DISPLAY_ADS')!='1':
        for key,_ in switches:
            parts=key.split(':')
            if len(parts)==3 and parts[1] in PAGES:
                state[parts[1]]=parts[2]=='1'
    return dict(users=users,bank=bank or 0,credits=credits or 0,rooms=len(rooms),players=online,
                queue=len(rewards.QUEUE),review=review,disabled=os.getenv('KARMA_DISABLE_DISPLAY_ADS')=='1',
                placements=state)

def describe(row,owner):
    uid,raw,bank,credits=row
    p=json.loads(raw)
    return dict(id=uid,name=p.get('name',''),bank=bank,credits=credits,xp=p.get('xp',0),
                premium=kp.state(p)['premium'],until=p.get('blockedUntil',0) if blocked(p) else 0,
                revision=p.get('opsRevision',0),owner=uid==owner)

def manage(uid,b):
    from commerce import audit
    import rewards
    if not ac.is_admin(uid):
        return ac.fail('Prieiga negalima.',403)
    db=ac.DB
    op=b['op']
    if op=='display':
        name=b.get('page')
        if name not in PAGES or type(b.get('enabled')) is not bool or os.getenv('KARMA_DISABLE_DISPLAY_ADS')=='1':
            return ac.fail('Ši vieta nepasiekiama.')
        with db:
            if display(name)!=b['enabled']:
                audit(uid,'display:'+name+':'+str(int(b['enabled'])))
        return ac.respond(dict(enabled=display(name)))
    if op=='players':
        q=b.get('q','')
        if not isinstance(q,str) or len(q)>32:
            return ac.fail('Netinkama paieška.')
        q=q.strip()
        key="(profile::jsonb->>'name')" if getattr(db,'backend',None)=='postgresql' else "json_extract(profile,'$.name')"
        sql="SELECT id,profile,bank,credits FROM karma_users WHERE id=? OR lower("+key+") LIKE lower(?) ESCAPE '!' ORDER BY id LIMIT 21"
        rows=db.execute(sql,(q,'%'+q.replace('!','!!').replace('%','!%').replace('_','!_')+'%')).fetchall()
        return ac.respond(dict(players=[describe(r,uid) for r in rows[:20]],more=len(rows)>20))
    target=b.get('target')
    if not isinstance(target,str) or not re.fullmatch('[a-f0-9]{24}',target) or target==uid or ac.is_admin(target):
        return ac.fail('Šios paskyros keisti negalima.',403)
    reason=b.get('reason')
    if not isinstance(reason,str) or not 3<=len(reason.strip())<=80 or any(c in reason for c in '|\n\r'):
        return ac.fail('Nurodyk priežastį (3–80 simbolių).')
    with db:
        row=db.execute('SELECT id,profile,bank,credits FROM karma_users WHERE id=?',(target,)).fetchone()
        if not row:
            return ac.fail('Paskyra nerasta.',404)
        profile=json.loads(row[1])
        rev=profile.get('opsRevision',0)
        if type(b.get('revision')) is not int or b['revision']!=rev:
            return ac.fail('Duomenys pasikeitė. Atnaujink sąrašą.',409)
        bank=credits=0
        if op=='restrict':
            seconds=b.get('seconds')
            if type(seconds) is not int or seconds not in DURATIONS:
                return ac.fail('Netinkama trukmė.')
            profile['blockedUntil']=int(time.time())+seconds if seconds>0 else seconds
            if seconds:
                db.execute('DELETE FROM karma_sessions WHERE user_id=?',(target,))
            action='access:'+str(seconds)
        elif op=='grant':
            bank,credits=b.get('bank'),b.get('credits')
            if (type(bank) is not int or type(credits) is not int or not 0<=bank<=100000 or
                not 0<=credits<=100 or not(bank or credits) or row[2]+bank>10**9 or row[3]+credits>10**6):
                return ac.fail('Patikrink sumą.')
            if blocked(profile) or rewards.in_match(target):
                return ac.fail('Paskyra užblokuota arba žaidžia.',409)
            db.execute('UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?',(bank,credits,target))
            action='grant'
        else:
            return ac.fail('Nežinomas veiksmas.')
        profile['opsRevision']=rev+1
        ac.write_profile(target,profile)
        db.execute('INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,?,?,?)',
                   (uid,int(time.time()),bank,credits,action+':'+target+' · '+reason.strip()))
    return ac.respond(dict(player=describe((target,json.dumps(profile),row[2]+bank,row[3]+credits),uid)))

def validate_result(room):
    players=room['players']
    ids=[p['uid'] for p in players if p.get('uid')]
    order=room['order']
    if (not room.get('matchId') or len(ids)!=len(set(ids)) or
        any(type(i) is not int for i in order) or sorted(order)!=list(range(len(players)))):
        raise ValueError('Nesutampa partijos dalyviai ir rezultatai.')
    if room['rules'].get('ranked'):
        accounts=[p['account'] for p in players if p.get('account')]
        if len(set(accounts))!=len(accounts) or room['rules'].get('stake'):
            raise ValueError('Netinkama reitingo partija.')

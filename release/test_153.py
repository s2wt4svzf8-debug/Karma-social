"""Transactional receipt checks with an isolated wallet."""
import sqlite3,time
import rewards as rw
db=sqlite3.connect(':memory:')
rw.ac.DB=db
db.execute('CREATE TABLE karma_users(id TEXT PRIMARY KEY,bank INTEGER,credits INTEGER)')
db.execute("INSERT INTO karma_users VALUES('a',100,0)")
db.commit()
rw.ac.user=lambda uid:dict(id=uid,wallet=db.execute('SELECT bank,credits FROM karma_users WHERE id=?',(uid,)).fetchone())
rw.init(db,{}, {})
rw.MODE='house'
def call(op,**kw):return rw.action('a',op,kw)
def reject(op,uid='a',**kw):
    try:rw.action(uid,op,kw)
    except ValueError:return
    raise AssertionError(op)
reject('daily',accountId='b')
call('daily')
t=call('start',kind='credits')['token']
reject('finish',token=t)
call('cancel',token=t)
reject('receipt',token=t)
for kind,amount in [('credits',(0,1)),('bank',(500,0)),('double',(500,0))]:
    t=call('start',kind=kind)['token']
    with db:db.execute('UPDATE karma_ad_attempts SET created=? WHERE token=?',(time.time()-9,t))
    r=call('finish',token=t)
    assert r['reward']==dict(bank=amount[0],credits=amount[1])
    reject('receipt','b',token=t)
    reject('finish',token=t)
    for i in range(3):assert call('receipt',token=t)==r
assert rw.ac.user('a')['wallet']==(1600,1)
print('PASS house receipts, account binding, cancellation, timing and replay')

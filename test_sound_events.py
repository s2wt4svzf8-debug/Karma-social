import app as a

def card(r,s='♠'):return {'id':r+s,'r':r,'s':s}
def fixture(hands,pile,deck=None):
    return dict(code='TEST',phase='playing',rules=dict(max=3,timer=10,refill=True,equal=True,ranked=False),deck=deck or [],pile=pile,burned=[],players=[dict(name=f'P{i}',hand=h,up=[card('A','♥'),None,None],down=[None,None,None],out=False,host=False,ws=None) for i,h in enumerate(hands)],order=[],forfeits=[],turn=0,moves=0,lastCards=[],last='',endAt=0)
def play(r):
    t=fixture([[card(r)],[card('7')],[card('5')]],[card('9')] if r!='K' else [],[card('8','♦')]);a.take_turn(t,0,dict(kind='play',zone='hand',ids=[r+'♠']));return t
count=0
def ok(cond,label):
    global count
    assert cond,label;count+=1;print('PASS',label)
for r,expected in [('K',['card','draw']),('2',['two','draw']),('3',['three','pickup','draw']),('10',['ten','burn','draw'])]:ok(play(r)['soundEvents']==expected,r+' event sequence')
t=fixture([[card('K'),card('K','♥'),card('K','♦')],[card('7')],[card('5')]],[card('K','♣')]);a.take_turn(t,0,dict(kind='play',zone='hand',ids=['K♠','K♥','K♦']));ok(t['soundEvents']==['group','burn'],'Multi-card and four-card burn')
t=fixture([[card('K')],[card('7')],[card('5')]],[card('9')]);a.take_turn(t,0,dict(kind='take'));ok(t['soundEvents']==['pickup'],'Voluntary pickup')
t=fixture([[card('K')],[card('7')],[card('5')]],[],[card('8')]);a.timer_expire(t);ok(t['soundEvents']==['draw'],'Timeout draw')
t=fixture([[card('K')],[card('7')],[card('5')]],[]);t['soundEvents']=['card'];a.timer_expire(t);ok(t['soundEvents']==[],'Empty timeout silent')
t=fixture([[],[card('7')],[card('5')]],[]);a.take_turn(t,0,dict(kind='play',zone='up',index=0));ok(t['soundEvents']==['flip','card'],'Visible table card flip and play')
t=fixture([[],[card('7')],[card('5')]],[card('K')]);t['players'][0]['up']=[None]*3;t['players'][0]['down']=[card('4'),None,None];result=a.take_turn(t,0,dict(kind='play',zone='down',index=0));ok(result['private']['r']=='4' and t['soundEvents']==['pickup'] and t['lastCards']==[],'Hidden failure leaks no card through sound events')
t=fixture([[card('K')],[card('7')],[card('5')]],[]);t['soundEvents']=['draw'];a.forfeit_player(t,0);ok(t['soundEvents']==[],'Forfeit clears stale sound')
print('ALL PASSED',count)

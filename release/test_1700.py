"""Check ranking consistency and the post-deal decision clock in a throwaway DB."""
from test_160 import a, ac, account, asyncio, web
import seasons

async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        # A retained result without a corresponding profile must not occupy a place.
        players=[account()[0] for _ in range(101)]
        with ac.DB:
            for uid in players[:-1]:
                seasons.record_cup(ac.DB,seasons.cup_week(),ac.rank_id(uid),4,2,False)
            seasons.record_cup(ac.DB,seasons.cup_week(),ac.rank_id(players[-1]),4,3,False)
            seasons.record_cup(ac.DB,seasons.cup_week(),'acct:retired-test-profile',4,1,False)
        board=seasons.cup_board(players[-1])
        actual=(board['total'],len(board['items']),board['items'][0]['position'],board['me']['position'])
        assert actual==(101,100,1,101),actual
        print('PASS weekly board counts only current profiles, 100 tied leaders, personal rank 101')
        now=a.now
        try:
            a.now=lambda:101.0
            r=dict(phase='playing',turn=0,players=[{},{}],rules=dict(timer=10),moves=3,matchId='turn',
                   introUntil=101.2)
            a.clock(r)
            msg=dict(matchId='turn',expectedMoves=3)
            assert a.start_decision(r,0,msg) is None
            a.now=lambda:101.25
            assert a.start_decision(r,1,msg) is None
            assert a.start_decision(r,0,dict(msg,expectedMoves=2)) is None
            ack=a.start_decision(r,0,msg)
            assert ack['deadline']-ack['now']==10000
            assert a.start_decision(r,0,msg) is None and r['endAt']==111.25
            print('PASS deal lock, current player, 10 seconds, no duplicate extension')
        finally:a.now=now
    finally:await runner.cleanup()

asyncio.run(run())

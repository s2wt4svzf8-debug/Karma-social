
# Separate period namespace, same transactional result ledger as monthly ranked play.
def cup_week(previous=False):
    today=dt.datetime.now(dt.timezone.utc).date()
    return today-dt.timedelta(days=today.weekday()+(7 if previous else 0))


def record_cup(db, week, account, n, place, forfeited):
    if not account.startswith('acct:') or n not in (2,3,4) or not 1<=place<=n:
        return
    points=0 if forfeited else 6*(n-place)//(n-1)
    db.execute("""INSERT INTO karma_season_rank VALUES(?,?,?,?,?)
      ON CONFLICT(season,account) DO UPDATE SET
      points=karma_season_rank.points+excluded.points,
      played=karma_season_rank.played+1,wins=karma_season_rank.wins+excluded.wins
      WHERE karma_season_rank.played<10""",
      ('W:'+week.isoformat(),account,points,1,int(place==1 and not forfeited)))


def cup_board(uid,previous=False):
    week=cup_week(previous)
    key='W:'+week.isoformat()
    query="""WITH standings AS (
        SELECT account,points,wins,played,
          RANK() OVER (ORDER BY points DESC,wins DESC) AS position,
          ROW_NUMBER() OVER (ORDER BY points DESC,wins DESC,account) AS rownum,
          COUNT(*) OVER () AS total
        FROM karma_season_rank WHERE season=?
    ) SELECT u.id,u.profile,s.points,s.wins,s.played,s.position,s.rownum,s.total
      FROM standings s JOIN karma_users u ON s.account='acct:'||u.id
      WHERE s.rownum<=100 OR s.account=? ORDER BY s.rownum"""
    import json
    items=[]
    me=dict(points=0,played=0,wins=0,position=None)
    total=0
    for player,raw,points,wins,played,position,rownum,total in ac.DB.execute(query,(key,ac.rank_id(uid))):
        profile=json.loads(raw)
        row=dict(id=player,name=profile['name'],avatar=profile['avatar'],
                 frame=profile.get('cosmetics',{}).get('frame','classic'),
                 played=played,wins=wins,points=points,position=position)
        if player==uid:me=row
        if rownum<=100:items.append(row)
    return dict(week=week.isoformat(),ends=(week+dt.timedelta(days=7)).isoformat()+'T00:00:00Z',
                previous=previous,items=items,me=me,total=total)


def open_prizes(uid):
    return [s for s, in ac.DB.execute("""SELECT r.season FROM karma_season_rank r
      LEFT JOIN karma_season_claim c ON r.account=c.account AND r.season=c.season
      WHERE r.account=? AND r.season<? AND LENGTH(r.season)=7 AND r.played>=5
      AND r.points>=400 AND c.account IS NULL ORDER BY r.season DESC LIMIT 24""",
      (ac.rank_id(uid),current()))]

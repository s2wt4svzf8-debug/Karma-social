import unittest
from karma_db import translate, TABLES
class DialectTests(unittest.TestCase):
    def test_insert_ignore(self):
        self.assertEqual(translate("INSERT OR IGNORE INTO karma_ref_matches VALUES(?,?)",(1,2)), "INSERT INTO karma_ref_matches VALUES(%s,%s) ON CONFLICT DO NOTHING")
    def test_season(self):
        q=translate("INSERT INTO karma_season_rank VALUES(?,?,?,?,?) ON CONFLICT(season,account) DO UPDATE SET points=MAX(0,points+?),played=played+1,wins=wins+excluded.wins", tuple(range(6)))
        self.assertIn("GREATEST(0,karma_season_rank.points+%s)",q)
        self.assertIn("played=karma_season_rank.played+1",q)
    def test_head(self):
        self.assertIn("ahead=karma_head.ahead+excluded.ahead",translate("INSERT INTO karma_head VALUES(?,?,?,?,?) ON CONFLICT(a,b,mode) DO UPDATE SET ahead=ahead+excluded.ahead,behind=behind+excluded.behind",(1,2,3,4,5)))
    def test_reward(self):
        self.assertIn("count=karma_ad_claims.count+1",translate("INSERT INTO karma_ad_claims VALUES(?,?,?,1) ON CONFLICT(user_id,day,kind) DO UPDATE SET count=count+1",(1,2,3)))
    def test_percent(self):
        self.assertEqual(translate("SELECT 1 WHERE ? LIKE 'a%'",("abc",)),"SELECT 1 WHERE %s LIKE 'a%%'")
    def test_tables(self):
        self.assertEqual(len(TABLES),23)
if __name__=="__main__":unittest.main()

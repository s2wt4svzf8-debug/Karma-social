CREATE TABLE IF NOT EXISTS karma.karma_orders(
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL CHECK(cents>0),
 season INTEGER NOT NULL, channel TEXT NOT NULL CHECK(channel IN ('simulation','test','live')),
 provider_id TEXT UNIQUE, state TEXT NOT NULL CHECK(state IN ('pending','paid','canceled','failed','review','refund_review')),
 created BIGINT NOT NULL, settled BIGINT, delivered INTEGER NOT NULL DEFAULT 0 CHECK(delivered IN (0,1))
);
CREATE INDEX IF NOT EXISTS karma_orders_player ON karma.karma_orders(user_id,created);
CREATE INDEX IF NOT EXISTS karma_orders_created ON karma.karma_orders(created);
CREATE INDEX IF NOT EXISTS karma_orders_paid ON karma.karma_orders(settled);
CREATE TABLE IF NOT EXISTS karma.karma_reward_settings(
 slot INTEGER PRIMARY KEY CHECK(slot=1), revision INTEGER NOT NULL,
 enabled INTEGER NOT NULL CHECK(enabled IN (0,1)), bank INTEGER NOT NULL CHECK(bank BETWEEN 1 AND 10000),
 credits INTEGER NOT NULL CHECK(credits BETWEEN 1 AND 10), daily_limit INTEGER NOT NULL CHECK(daily_limit BETWEEN 1 AND 5)
);
ALTER TABLE karma.karma_orders ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON karma.karma_orders FROM PUBLIC,anon,authenticated;
GRANT SELECT,INSERT,UPDATE ON karma.karma_orders TO karma_runtime;
CREATE POLICY runtime_access ON karma.karma_orders FOR ALL TO karma_runtime USING (true) WITH CHECK (true);
ALTER TABLE karma.karma_reward_settings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON karma.karma_reward_settings FROM PUBLIC,anon,authenticated;
GRANT SELECT,INSERT,UPDATE ON karma.karma_reward_settings TO karma_runtime;
CREATE POLICY runtime_access ON karma.karma_reward_settings FOR ALL TO karma_runtime USING (true) WITH CHECK (true);

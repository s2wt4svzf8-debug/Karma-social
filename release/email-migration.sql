CREATE TABLE IF NOT EXISTS karma.karma_email_verified(user_id TEXT PRIMARY KEY,email TEXT NOT NULL,verified_at BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS karma.karma_email_tokens(digest TEXT PRIMARY KEY,user_id TEXT NOT NULL,email TEXT NOT NULL,purpose TEXT NOT NULL CHECK(purpose IN ('verify','reset')),created BIGINT NOT NULL,expires BIGINT NOT NULL,UNIQUE(user_id,purpose));
ALTER TABLE karma.karma_email_verified ENABLE ROW LEVEL SECURITY;
ALTER TABLE karma.karma_email_tokens ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON karma.karma_email_verified,karma.karma_email_tokens FROM public,anon,authenticated;
GRANT SELECT,INSERT,UPDATE,DELETE ON karma.karma_email_verified,karma.karma_email_tokens TO karma_runtime;
CREATE POLICY runtime_access ON karma.karma_email_verified FOR ALL TO karma_runtime USING (true) WITH CHECK (true);
CREATE POLICY runtime_access ON karma.karma_email_tokens FOR ALL TO karma_runtime USING (true) WITH CHECK (true);

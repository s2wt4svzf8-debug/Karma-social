-- Run only AFTER the project administrator has created the dedicated LOGIN role karma_runtime.
-- This does not create a password, grant project-admin privileges, or expose the schema to players.
BEGIN;
GRANT USAGE ON SCHEMA karma TO karma_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA karma TO karma_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA karma TO karma_runtime;
DO $$
DECLARE t record;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname='karma' LOOP
    EXECUTE format('ALTER TABLE karma.%I ENABLE ROW LEVEL SECURITY', t.tablename);
    EXECUTE format('DROP POLICY IF EXISTS karma_runtime_access ON karma.%I', t.tablename);
    EXECUTE format('CREATE POLICY karma_runtime_access ON karma.%I FOR ALL TO karma_runtime USING (true) WITH CHECK (true)',t.tablename);
  END LOOP;
END $$;
COMMIT;

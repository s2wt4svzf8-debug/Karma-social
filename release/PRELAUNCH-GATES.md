# KARMA pre-launch release gates — 1.3.2

Production remains on the verified 1.3.2 stability release. This branch is an operations candidate, not deployed.

## Verified
- Google login and persistent accounts, one persistent owner, owner-only UI and server checks.
- Password change and other-session revocation.
- Server authoritative card ownership, turn/match IDs and hidden hands, virtual wallet and reward checks; duplicate daily and replayed ad token rejected in CI.
- House advertisements remain demo/house rewards, not verified paid ad inventory.
- Rewards compact state prefetch and mobile link-button sizing require real-phone UX confirmation.

## Release blockers
1. Email verification and recovery: choose a transactional mail service and verified sender. Build a single-use hashed random token with expiration, per-email and per-IP throttling, generic reset responses, POST confirmation and atomic password update + session revocation. Never accept email address alone as proof. Existing users should not lose progress. Current custom email/password auth is not Supabase Auth email/password; configuring Supabase alone does not reset KARMA passwords.
2. Deletion: explicitly confirm the account, reauthenticate the current identity (password or fresh Google OAuth); protect the owner and refuse deletion during active matches. Revoke sessions and remove personal data and applicable relationship rows, ranking entries, referral links and ad data transactionally. For linked Google identity, coordinate Supabase Auth deletion through a restricted server-side mechanism; never expose privileged keys. Confirm accounting/retention rules before paid transactions.
3. Backup/restore: project is Free, automatic daily Supabase backups not guaranteed. The included backup script is an untested candidate for encrypted offsite application-schema snapshots. Run from a trusted machine with age and PostgreSQL client tools, a verified TLS DSN and a public encryption recipient; keep private key separately. Never put backup or secrets in Git. It does NOT include Supabase Auth identities, roles, secrets, or OAuth settings; for complete disaster recovery also arrange a full database/Auth backup. Restore only into an isolated disposable environment first and verify users, owner, wallets, purchased cosmetics, sessions and rankings. Do not restore into production as a test.
4. Database role password previously exposed: coordinate rotation with Render environment and validate TLS/database startup, do not disable old production connection until the cutover plan is ready.
5. Google audience/public readiness, provider secret rotation, full browser and two-device match tests. Apple login deferred by owner to mobile app.
6. Monetization: no real payments/rewarded-ad payouts until server-side receipt or signed callback verification, idempotency, and user/account purchase integrity have been tested.

## Release policy
Do not enable paid features on a partial test result. Never auto-merge two existing accounts; prove ownership of both and preserve or explicitly resolve balances, inventory and ranked progress. Document residual limitations (collusion/bots and full security audit). Do not claim production backups, recovery, or deletion until actually configured and tested.

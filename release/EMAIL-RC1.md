# Email recovery candidate
Production is unchanged until sender and DB migration are verified.
Configure Resend API sending key directly in Render, KARMA_MAIL_FROM with verified sender, and KARMA_MAIL_ENABLED=1 only after migration and delivery test.
Disable open/click tracking on sender domain. Use actual domain for public email. Test with account owner's address only if using onboarding@resend.dev.
Email verification requires the same logged-in account. Reset requires previously verified email and an unlinked password account. Google-only and linked accounts continue to use Google; do not silently merge or unlink. Tokens are hashed, expire, single-use, delivered via URL fragment. Current localized recovery page is Lithuanian; email is English; broader localization remains.
Migration: review release/email-migration.sql, apply via Supabase privileged migration after backup and before enabling. CI uses disposable PostgreSQL and mocked mail provider; real mail delivery requires provider.

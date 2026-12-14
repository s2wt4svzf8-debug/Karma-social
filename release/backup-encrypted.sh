#!/usr/bin/env bash
# Run only from a trusted backup machine, NOT Render ephemeral disk.
set -euo pipefail
umask 077
if [[ -z "$KARMA_BACKUP_DSN" || -z "$KARMA_BACKUP_RECIPIENT" || -z "$KARMA_BACKUP_DIR" ]]; then
    echo "Missing secure backup configuration" >&2
    exit 1
fi
command -v pg_dump >/dev/null
command -v pg_restore >/dev/null
command -v age >/dev/null
mkdir -p "$KARMA_BACKUP_DIR"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export PGDATABASE="$KARMA_BACKUP_DSN"
export PGSSLMODE=verify-full
python3 - <<'PY'
import os
from urllib.parse import urlsplit, parse_qs
s=urlsplit(os.environ["KARMA_BACKUP_DSN"])
if s.scheme not in ("postgresql","postgres") or not s.hostname:
    raise SystemExit("Require PostgreSQL URI")
q=parse_qs(s.query)
if q.get("sslmode")!=["verify-full"] or not q.get("sslrootcert"):
    raise SystemExit("Require explicit sslmode=verify-full and sslrootcert")
PY
pg_dump --format=custom --schema=karma --no-owner --no-acl --file="$tmp/karma.dump"
pg_restore --list "$tmp/karma.dump" >/dev/null
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
out="$KARMA_BACKUP_DIR/karma-$stamp.dump.age"
age -r "$KARMA_BACKUP_RECIPIENT" -o "$tmp/karma.dump.age" "$tmp/karma.dump"
cp "$tmp/karma.dump.age" "$out.tmp"
mv "$out.tmp" "$out"
printf 'Encrypted application-schema backup created: %s\n' "$stamp"

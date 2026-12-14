#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Build and test the original release in SQLite, independent of production secrets.
unset KARMA_DATABASE_URL KARMA_STORAGE KARMA_REQUIRE_CLOUD
sh release/build-v118.sh
python -m pip install 'psycopg[binary]==3.3.9'
python release/prepare_cloud.py
PYTHONPATH=. python release/test_cloud_dialect.py
python -m compileall -q app.py karma_db.py accounts.py

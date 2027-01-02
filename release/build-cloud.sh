#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Build and test the original release in SQLite, independent of production secrets.
unset KARMA_DATABASE_URL KARMA_STORAGE KARMA_REQUIRE_CLOUD KARMA_REQUIRE_RANKED_ACCOUNT KARMA_ALLOWED_ORIGINS KARMA_PUBLIC_URL KARMA_ADMIN_IDS KARMA_OWNER_SETUP_SHA256 KARMA_SUPABASE_URL KARMA_SUPABASE_ANON_KEY KARMA_OAUTH_PROVIDERS
sh release/build-v118.sh
python -m pip install 'psycopg[binary]==3.3.9'
python release/fetch_supabase_ca.py
python release/prepare_cloud.py
python release/prepare_security.py
python release/prepare_accounts.py
python release/private_owner.py
python release/prepare_stability.py
python release/prepare_email.py
python release/prepare_adsense_verification.py
python release/prepare_readiness.py
python release/prepare_142.py
PYTHONPATH=. python release/test_142.py
python release/prepare_143.py
python release/prepare_144.py
python release/prepare_146.py
PYTHONPATH=. python release/test_146.py
python release/prepare_150.py
python release/prepare_151.py
python release/prepare_152.py
python release/prepare_153.py
python release/prepare_154.py
PYTHONPATH=. python release/test_154.py
if command -v node >/dev/null; then node release/test_154.js; fi
PYTHONPATH=. python release/test_153.py
if command -v node >/dev/null; then node release/test_153.js; fi
PYTHONPATH=. python release/test_152.py
PYTHONPATH=. python release/test_150.py
PYTHONPATH=. python release/test_cloud_dialect.py
python -m compileall -q app.py karma_db.py accounts.py
python release/prepare_155.py
PYTHONPATH=. python release/test_155.py
if command -v node >/dev/null; then node release/test_155.js; fi
python release/prepare_156.py
if command -v node >/dev/null; then
  node release/test_155.js
  node release/test_156.js
fi
python release/prepare_157.py
if command -v node >/dev/null; then
  node release/test_155.js
  node release/test_156.js
  node release/test_157.js
fi
python release/prepare_160.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_154.py
if command -v node >/dev/null; then
  node release/test_154.js
  node release/test_155.js
  node release/test_156.js
  node release/test_157.js
  node release/test_160.js
fi

python release/prepare_170.py
PYTHONPATH=. python release/test_170.py
PYTHONPATH=. python release/test_153.py
if command -v node >/dev/null; then node release/test_153.js; fi
python release/prepare_171.py
PYTHONPATH=. python release/test_171.py
PYTHONPATH=. python release/test_170.py
if command -v node >/dev/null; then
  for v in 153 154 155 156 157 160 171; do node release/test_$v.js; done
fi

python release/prepare_180.py
PYTHONPATH=. python release/test_180.py

python release/prepare_190.py
PYTHONPATH=. python release/test_190.py
if command -v node >/dev/null; then
  for v in 153 154 155 156 157 160 171; do node release/test_$v.js; done
fi

python release/prepare_191.py
if command -v node >/dev/null; then
  for v in 155 156 171 191; do node release/test_$v.js; done
fi

python release/prepare_192.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_190.py
if command -v node >/dev/null; then
  node --check public/online.js
  for v in 153 154 155 156 157 160 171 191 192; do node release/test_$v.js; done
fi

python release/prepare_193.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_190.py
if command -v node >/dev/null; then
  node --check public/game.js
  node --check public/online.js
  for v in 153 154 155 156 157 160 171 191 192 193; do node release/test_$v.js; done
fi

python release/prepare_194.py
PYTHONPATH=. python release/test_194.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_190.py
if command -v node >/dev/null; then
  for asset in online card-experience player workshop social rewards; do node --check public/$asset.js; done
  for v in 153 154 155 156 157 160 171 191 192 193 194; do node release/test_$v.js; done
fi

python release/prepare_195.py
PYTHONPATH=. python release/test_194.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_190.py
if command -v node >/dev/null; then
  for asset in game online gesture card-experience; do node --check public/$asset.js; done
  for v in 153 154 155 156 157 160 171 191 192 193 194 195; do node release/test_$v.js; done
fi

python release/prepare_1951.py
PYTHONPATH=. python release/test_194.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_190.py
if command -v node >/dev/null; then
  for asset in game online gesture card-experience; do node --check public/$asset.js; done
  for v in 153 154 155 156 157 160 171 191 192 193 194 195 1951; do node release/test_$v.js; done
fi

python release/prepare_1100.py
PYTHONPATH=. python release/test_1100.py
PYTHONPATH=. python release/test_190.py
PYTHONPATH=. python release/test_194.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
if command -v node >/dev/null; then
  for asset in accounts cases game pass rewards; do node --check public/$asset.js; done
  node release/test_1100.js
fi

python release/prepare_1200.py
PYTHONPATH=. python release/test_1200.py
PYTHONPATH=. python release/test_1100.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
if command -v node >/dev/null; then
  for asset in social notifications game online competitive; do node --check public/$asset.js; done
  for v in 154 160 194 1951 1100; do node release/test_$v.js; done
fi

python release/prepare_1300.py
PYTHONPATH=. python release/test_1300.py
PYTHONPATH=. python release/test_1200.py 1.30.0
PYTHONPATH=. python release/test_1100.py
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_190.py
PYTHONPATH=. python release/test_194.py
if command -v node >/dev/null; then
  for asset in public/*.js; do node --check "$asset"; done
  for v in 153 154 155 156 157 160 171 191 192 193 194 195 1951 1100 1300; do node release/test_$v.js; done
fi

python release/prepare_1301.py
PYTHONPATH=. python release/test_1301.py
PYTHONPATH=. python release/test_1200.py 1.30.1
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
if command -v node >/dev/null; then
  for asset in game online sw karma-config; do node --check public/$asset.js; done
  for v in 160 171 192 193 194 195 1951; do node release/test_$v.js; done
fi

python release/prepare_1302.py
PYTHONPATH=. python release/test_1302.py
PYTHONPATH=. python release/test_1100.py
PYTHONPATH=. python release/test_1200.py 1.30.2
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
if command -v node >/dev/null; then
  for asset in accounts game rewards online sw karma-config; do node --check public/$asset.js; done
  node release/test_1302.js
  for v in 160 171 192 193 194 195 1951; do node release/test_$v.js; done
fi

python release/prepare_1303.py
PYTHONPATH=. python release/test_1302.py
PYTHONPATH=. python release/test_1100.py
PYTHONPATH=. python release/test_1200.py 1.30.3
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
if command -v node >/dev/null; then
  for asset in accounts game rewards online sw karma-config; do node --check public/$asset.js; done
  node release/test_1302.js
  node release/test_1303.js
  for v in 160 171 192 193 194 195 1951; do node release/test_$v.js; done
fi

python release/prepare_1400.py
PYTHONPATH=. python release/test_1400.py
PYTHONPATH=. python release/test_1302.py
PYTHONPATH=. python release/test_1100.py
PYTHONPATH=. python release/test_1200.py 1.40.0
PYTHONPATH=. python release/test_160.py
PYTHONPATH=. python release/test_192.py
PYTHONPATH=. python release/test_152.py
if command -v node >/dev/null; then
  for asset in accounts game online sw karma-config; do node --check public/$asset.js; done
  for v in 160 171 192 193 194 195 1951 1302 1303; do node release/test_$v.js; done
fi
python release/prepare_1600.py
PYTHONPATH=. python release/test_1600.py
PYTHONPATH=. python release/test_1400.py
PYTHONPATH=. python release/test_1200.py 1.60.0
for v in 1302 1100 160 192 152; do PYTHONPATH=. python release/test_$v.py; done
if command -v node >/dev/null; then
  for asset in accounts game online sw karma-config dialog-back cases rewards competitive social; do node --check public/$asset.js; done
  for v in 160 171 192 193 194 195 1951 1302; do node release/test_$v.js; done
  node release/test_1303.js --in-app
  node release/test_1600.js
fi
python release/prepare_1700.py
PYTHONPATH=. python release/test_1700.py
PYTHONPATH=. python release/test_1600.py 1.70.0
PYTHONPATH=. python release/test_1400.py
PYTHONPATH=. python release/test_1200.py 1.70.0
for v in 1302 1100 160 192 152; do PYTHONPATH=. python release/test_$v.py; done
if command -v node >/dev/null; then
  for asset in player experience i18n card-experience accounts game online sw karma-config dialog-back cases rewards competitive social; do node --check public/$asset.js; done
  for v in 160 171 192 193 194 195 1951 1302; do node release/test_$v.js; done
  node release/test_1303.js --in-app
  node release/test_1600.js karma-v1700
fi
# Browser checks run only in GitHub CI, with a disposable DB and the runner's installed browser.
if [ "${GITHUB_ACTIONS:-}" = true ]; then
  sh release/check_browser_1400.sh
fi

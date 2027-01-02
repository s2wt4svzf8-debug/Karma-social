#!/bin/sh
set -eu
tmp=$(mktemp -d)
export CHROME="$(command -v google-chrome)"
export NODE_PATH="$tmp/node_modules"
npm install --prefix "$tmp" --no-audit --no-fund --ignore-scripts playwright@1.58.2
KARMA_STORAGE=sqlite KARMA_RANK_DB="$tmp/test.db" KARMA_REQUIRE_CLOUD="" KARMA_PUBLIC_URL="" KARMA_ALLOWED_ORIGINS="" \
python -c "import app;app.web.run_app(app.app,host='127.0.0.1',port=8782)" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
curl -fsS --retry 8 --retry-connrefused --retry-delay 1 http://127.0.0.1:8782/health
node release/resume_1400.cjs
node release/online_1300.cjs
node release/events_1600.cjs
node release/v1700/sweep.cjs
# Test only the disposable local build. Never generate ad impressions from a CI runner.
npm install --prefix "$tmp" --no-audit --no-fund --ignore-scripts lighthouse@12.8.2
export CHROME_PATH="$CHROME"
for page in / /rules; do
  "$tmp/node_modules/.bin/lighthouse" "http://127.0.0.1:8782$page" --chrome-flags="--headless --disable-dev-shm-usage" --quiet --output=json --output-path="$tmp/result.json" --blocked-url-patterns="https://*" --only-categories=performance,accessibility,best-practices,seo
  node release/v1800/audit.cjs "$tmp/result.json"
done

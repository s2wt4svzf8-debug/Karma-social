# KARMA 1.30.0

This release builds on 1.20.0. Apply the existing cloud build to a clean checkout. The assembler edits generated files and regenerates their precompressed copies. No database migration or live payment configuration is needed.

## Changes

- Guest hand throws keep the dragged surface until landing. Cancellation, restart and screen changes remove stale previews. The hand still follows the game engine's legal moves.
- Online play checks the socket when a page wakes up and starts recovery on network loss. It never submits a second move or paid peek to recover. A state refresh checks session expiry and credits in one query when the account snapshot is current.
- Fully connected active tables wait for a deadline before scheduling room work. Disconnects, pending settlements and lobby expiry still use the existing lifecycle.
- The owner panel reuses a grant ID for an unchanged retry while the page remains open. The single database writer checks the audit receipt before granting chips, credits or XP. The same ID with different parameters is rejected. Legacy unnumbered grants remain compatible. Reloading the page starts a new operation.
- Service worker installation caches the essential shell first. Optional art warms at most four requests at a time. Case animation sheets are released on close. Deal buffers are shared by seat count.
- Refill sound uses the remaining card flight time. English and Russian player counts, Duo roles and return-to-room labels are updated.

## Repeatable checks

The last section of release/build-cloud.sh executes isolated database, WebSocket, cache, game, input, reward and admin tests. To repeat the load run on the assembled tree, run the following command.

```sh
PYTHONPATH=. python release/test_192.py --stress
```

For browser checks install Playwright and its Chromium build in a test environment, or set CHROME to the local Chromium executable. From the assembled project, run this script in Bash.

```bash
set -eu
tmp=$(mktemp -d)
KARMA_STORAGE=sqlite KARMA_RANK_DB="$tmp/test.db" KARMA_REQUIRE_CLOUD="" KARMA_PUBLIC_URL="" KARMA_ALLOWED_ORIGINS="" \
python -c "import app; app.web.run_app(app.app,host='127.0.0.1',port=8782)" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
node release/online_1300.cjs
node release/ui_1300.cjs
```

The two contexts exercise a private match with a network interruption. The viewport checks use synthetic touch samples and record requestAnimationFrame intervals. Timing depends on the host. A browser viewport cannot establish physical iOS or Android frame rates.

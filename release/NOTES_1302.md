# KARMA 1.30.2

Includes the turn clock fix from 1.30.1. Run the existing cloud build on a clean checkout. No new environment variables, migrations, production credentials or billing changes are required.

* Open the signed-in owner panel and select Debug. The monitor is off by default. Enabling it measures browser frame callbacks, long frames, local errors and server HTTP response time. Drag the readout to reposition it. Close it with × to stop sampling and clear its in-memory history. Measurements pause when hidden. The owner endpoint checks the session and role on each request. It returns counts, version and configuration only.
* The ad status describes configured content slots, not impressions. The owner preview uses no advertising scripts. The new Ranked and reward guides use the same per-page switches, consent gate and Premium exclusion as the five earlier guides. The game board remains free of display units. H5 remains test-only.
* The optional partner promotion for guests follows the house campaign setting. Guest progress stays in the local browser. Signed-in grants still use the server receipt. No ad-network click grants rewards.
* For browser timings follow the 1.30.1 instructions with EXPECT_VERSION=1.30.2. Use a disposable loopback SQLite server. The build tests cover seven placements, diagnostics access control, consent timing and guest campaign settings.

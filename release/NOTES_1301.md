# KARMA 1.30.1

The human turn clock starts when the board is playable. A card throw and refill previously used about 0.6 seconds of the next player's decision time. This affected both signed-in bot tables and multiplayer games.

The server gives each new human turn a bounded window for animation and network delivery. Only the current seat can confirm readiness, once for its current match and move. Confirmation can only shorten the provisional deadline. A missing confirmation, old client or sleeping device uses the original cap of 1.1 seconds for a transfer or 0.4 seconds otherwise, on top of existing mandatory holds. Very long pauses or connections slower than this allowance can still reduce visible time. Bot thinking time is unchanged. The local guest clock rechecks early timer callbacks against its monotonic deadline.

Run the existing cloud build on a clean checkout. It applies the new assembler after the 1.30.0 checks. The build tests cover session and seat ownership, timer bounds, stale messages, game modes and cached resources. There are no migrations or new configuration values.

To repeat browser timing, follow the disposable loopback setup in release/NOTES_1300.md and run the following commands while that server is running. Use an empty, temporary SQLite database. The test only contacts loopback and creates a local test account.

```sh
node release/clock_1301.cjs
REDUCED=1 node release/clock_1301.cjs
```

The test measures time from enabled controls to the first visible move change, including the return trip and rendering. Values on a loaded device may exceed the server's timer. Run the existing online_1300.cjs and ui_1300.cjs checks for reconnection, viewport geometry and drag behavior. A viewport test does not measure physical device FPS.

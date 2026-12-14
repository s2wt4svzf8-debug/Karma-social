# KARMA release baseline

This branch records the exact successful Render v1.1.8 build recipe and existing tests. The original source archive and root sources are retained. Run `sh release/build-v118.sh` from a clean checkout. Build fetches the v1.1.2 Vercel frontend; freezing those inputs and migrating persistence are separate tasks. Do not commit credentials or runtime databases. Existing deployment remains unchanged.

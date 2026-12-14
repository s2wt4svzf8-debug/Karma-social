# KARMA v1.1.8 reproducible baseline

Run `sh release/build-v118.sh` from a clean checkout. The original source archive, root source files and six frozen Vercel frontend inputs are included. No live Vercel fetch is necessary. Python dependencies are installed and regression tests run during the build. Do not commit credentials or runtime databases. Existing deployment is unchanged.

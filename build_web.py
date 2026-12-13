"""Reproduce the guest WEB archive from the same frontend as the server."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent


def build(target):
    public = ROOT / "public"
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=9) as output:
        for path in sorted(public.rglob("*")):
            if not path.is_file():
                continue
            name = path.relative_to(public).as_posix()
            if any(s.startswith(".") for s in path.relative_to(public).parts) or path.suffix not in {
                ".html",
                ".css",
                ".js",
                ".svg",
                ".png",
                ".webp",
                ".jpg",
                ".jpeg",
                ".webmanifest",
                ".json",
            }:
                continue
            if name == "karma-config.js":
                output.writestr(name, path.read_text().replace("window.KARMA_SERVER_URL=location.origin;", 'window.KARMA_SERVER_URL="https://karma-social.onrender.com";').replace("window.KARMA_ACCOUNTS_HOSTED=true;", "window.KARMA_ACCOUNTS_HOSTED=false;").replace("window.KARMA_LOCAL_PREVIEW=false;", "window.KARMA_LOCAL_PREVIEW=true;"))
            else:
                output.write(path, name)


if __name__ == "__main__":
    import sys

    build(sys.argv[1] if len(sys.argv) > 1 else "KARMA_v1.1.0_RC2_WEB.zip")

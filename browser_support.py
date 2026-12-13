"""Use an explicit test browser, installed Chromium, or Playwright's own browser."""

import os
import shutil


def chromium_path():
    return os.environ.get("KARMA_CHROMIUM") or shutil.which("chromium") or None

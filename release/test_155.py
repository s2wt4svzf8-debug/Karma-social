"""Check exact deadline scheduling independently of the host's clock."""
import os
import tempfile
from math import isclose

with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(KARMA_STORAGE="sqlite", KARMA_RANK_DB=tmp+"/qa.db", KARMA_REQUIRE_CLOUD="",
                      KARMA_ALLOWED_ORIGINS="", KARMA_PUBLIC_URL="")
    import app
    assert app.VERSION == "1.5.5"
    assert {"slow_reply","slow_frame"} <= app._quality_allowed
    assert "move_processing" not in app._quality_allowed
    def playing(t):
        return dict(phase="playing", endAt=t)
    assert isclose(app.tick_delay([],10), 0.3)
    assert isclose(app.tick_delay([playing(0),dict(phase="lobby",endAt=9)],10), 0.3)
    assert isclose(app.tick_delay([playing(12), playing(10.08)],10), 0.08)
    assert isclose(app.tick_delay([playing(9)],10), 0.01)
    def drift(delay):
        now=0
        while now <= delay:
            now += app.tick_delay([playing(delay)], now)
        return now-delay
    worst=max(drift(ms/1000) for ms in range(900,1200))
    assert worst<.01001
    print("PASS 300 synthetic timer phases, maximum scheduling overshoot %.1f ms" % (1000*worst))

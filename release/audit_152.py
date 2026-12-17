"""Run from an assembled checkout with PYTHONPATH=. No cloud connection or writes."""
from release.test_142 import match, a as app


def run():
    modes = [
        ("classic", "classic", 2, 1),
        ("classic", "classic", 3, 1),
        ("classic", "classic", 4, 1),
        ("duo", "duo", 4, 1),
        ("express", "express", 4, 1),
        ("chaos", "chaos", 2, 1),
        ("chaos", "chaos", 4, 1),
        ("showdown", "classic", 2, 1),
        ("knockout", "classic", 4, 1),
        *(("adventure", layout, n, difficulty) for n, layout, difficulty in app.ADVENTURE)
    ]
    completed=0
    for index,(variant,layout,n,difficulty) in enumerate(modes):
        longest = 0
        for trial in range(1000//len(modes)+int(index < 1000%len(modes))):
            r = match(variant, layout, n, difficulty)
            r["rules"].update(equal=bool(trial%2), refill=layout!="express" and bool((trial//2)%2))
            app.deal(r)
            while True:
                cards = r["deck"] + r["pile"] + r["burned"] + [
                    c for p in r["players"] for group in ("hand", "up", "down") for c in p[group] if c
                ]
                assert len(cards) == 52 == len({c["id"] for c in cards})
                if r["phase"] == "finished":
                    break
                assert r["moves"] < 5000 and not r["players"][r["turn"]]["out"], (variant, layout, n, trial)
                app.bot_turn(r)
            assert sorted(r["order"]) == list(range(n))
            completed+=1
            longest = max(longest, r["moves"])
        print("PASS", variant, layout, n, difficulty, "games", trial+1, "longest", longest, flush=True)
    assert completed==1000
    print("Complete matches:", completed)


if __name__ == "__main__":
    run()

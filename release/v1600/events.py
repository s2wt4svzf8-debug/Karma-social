# The event and the layout must agree. Neither score nor roster comes from the client.
def event_rules(body,variant,uid,solo,stake):
    if (variant not in ("duo","chaos","express") or body.get("event")!=variant
            or stake or body.get("public") or body.get("stake")):
        raise ValueError("Netinkamas turnyras arba įnašas.")
    score=[0,0]
    if solo:
        prior=accounts.user(uid)["profile"].get("cups",{}).get(variant,{})
        if prior.get("status")=="active":
            score=list(prior["score"])
    mode=dict(variant=variant,layout=variant,event=variant,cupScore=score)
    if variant=="chaos":mode["chaos"]=["switch","shuffle","reverse","freeze"]
    return (4 if variant=="duo" else 2),mode


def score_event(room):
    rules=room["rules"]
    if not rules.get("event") or room.get("cupCounted")==room["matchId"]:return
    karma_ops.validate_result(room)
    side=room["teamWinner"] if is_duo(room) else room["order"][0]
    if side not in (0,1):raise ValueError("Neteisingas rezultatas.")
    score=list(rules["cupScore"])
    score[side]=2 if room.get("forfeits") else score[side]+1
    rules["cupScore"]=score
    room["cupCounted"]=room["matchId"]

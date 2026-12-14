from pathlib import Path
import os
# Runs only after the clean v1.1.8 regression build.
for name in ("app.py","public/index.html","public/online.js","public/karma-config.js","public/sw.js"):
    p=Path(name)
    p.write_text(p.read_text().replace("1.1.8","1.2.0-rc1").replace("karma-v118-release","karma-v120-cloud-rc1"))
p=Path("app.py");s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError("Cloud patch anchor mismatch: "+old[:100])
    s=s.replace(old,new,1)
replace("    global RANK_DB\n    try:", """    global RANK_DB
    if os.getenv("KARMA_STORAGE","sqlite") == "postgresql":
        from karma_db import connect_cloud
        RANK_DB = connect_cloud()
        print("KARMA cloud storage connected",flush=True)
        return
    if os.getenv("KARMA_REQUIRE_CLOUD") == "1":
        raise RuntimeError("Cloud storage is required")
    try:""")
replace('async def health(request):\n    return web.json_response(','''async def health(request):
    db_ready=RANK_DB is not None and (not hasattr(RANK_DB,"healthy") or RANK_DB.healthy())
    return web.json_response(''')
replace('            "ok": True,\n            "rooms": len(ROOMS),','''            "ok": db_ready,
            "storage": getattr(RANK_DB,"backend","sqlite" if RANK_DB else "unavailable"),
            "rooms": len(ROOMS),''')
replace('            "queued": len(RANK_QUEUE),\n        }\n    )','            "queued": len(RANK_QUEUE),\n        }, status=200 if db_ready else 503\n    )')
p.write_text(s)
print("Cloud adapter installed; no production database accessed during build",flush=True)

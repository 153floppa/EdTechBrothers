"""Collect only passive ZAP metadata from the ephemeral local CI proxy."""
import json
import os
import time
from urllib.parse import urlsplit

import httpx

target = "http://127.0.0.1:8000"


def read(path, **params):
    response = httpx.get("http://127.0.0.1:8090/JSON/" + path + "/", params=params,
                         headers={"X-ZAP-API-Key": os.environ["ZAP_KEY"]}, trust_env=False)
    response.raise_for_status()
    return response.json()


for _ in range(60):
    time.sleep(2)
    if int(read("pscan/view/recordsToScan")["recordsToScan"]) == 0:
        break
else:
    raise SystemExit("Passive queue timeout")
urls = read("core/view/urls", baseurl=target)["urls"]
paths = sorted({urlsplit(url).path for url in urls if url.startswith(target + "/")})
if not {"/health", "/auth/login", "/lessons", "/auth/logout"} <= set(paths):
    raise SystemExit("Missing proxy coverage")
alerts = read("alert/view/alerts", baseurl=target)["alerts"]
print(json.dumps({
    "version": read("core/view/version")["version"], "paths": paths,
    "alerts": [{**{k: a.get(k) for k in ("pluginId", "name", "risk", "confidence", "method")},
                "path": urlsplit(a["url"]).path} for a in alerts],
}, indent=2))

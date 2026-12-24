#!/usr/bin/env python3
"""Refresh client-config.json from NewPipeExtractor's published client constants.

Data only. This reads the public Java source of NewPipeExtractor and pulls out the constants that
describe YouTube's clients - a name, an id, a version, a device model - and writes them into the
schema this project's app already reads. No NewPipeExtractor code is copied: nothing here is
imported, compiled or translated, and the file it writes is a list of strings.

If the source cannot be read, or it no longer carries at least two clients, nothing is written: a
guess in this file would move every phone onto a route nobody tested.
"""
import json
import os
import re
import sys
import urllib.request

REPO = "TeamNewPipe/NewPipeExtractor"
BRANCH = "dev"
DIR = "extractor/src/main/java/org/schabi/newpipe/extractor/services/youtube"
OUT = "client-config.json"
CONST = re.compile(
    r'static\s+final\s+String\s+([A-Z0-9_]+?)_(CLIENT_VERSION|CLIENT_ID|CLIENT_NAME|'
    r'USER_AGENT_VERSION|DEVICE_MODEL)\s*=\s*"([^"]*)"'
)


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": "alhawy-config-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
    return body.decode("utf-8", "replace") if raw else json.loads(body)


def main():
    try:
        listing = get(f"https://api.github.com/repos/{REPO}/contents/{DIR}?ref={BRANCH}")
    except Exception as exc:  # noqa: BLE001
        print(f"source listing failed: {exc}")
        return 0
    found = {}
    for item in listing:
        if not item["name"].endswith(".java"):
            continue
        try:
            text = get(item["download_url"], raw=True)
        except Exception as exc:  # noqa: BLE001
            print(f"skip {item['name']}: {exc}")
            continue
        for prefix, field, value in CONST.findall(text):
            found.setdefault(prefix, {})[field] = value

    clients = []
    for prefix, fields in sorted(found.items()):
        name = fields.get("CLIENT_NAME")
        version = fields.get("CLIENT_VERSION")
        # A client needs a name and a version to be asked with. Anything less is not written.
        if not name or not version:
            continue
        one = {"name": name, "version": version}
        if fields.get("CLIENT_ID"):
            one["clientId"] = fields["CLIENT_ID"]
        clients.append(one)
    if len(clients) < 2:
        print(f"only {len(clients)} usable clients found; nothing written")
        return 0

    current = {}
    if os.path.exists(OUT):
        try:
            current = json.load(open(OUT, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            current = {}
    # Clients the source does not describe keep what they had: the file never loses a route.
    by_name = {c.get("name"): c for c in current.get("clients", []) if c.get("name")}
    for one in clients:
        old = by_name.get(one["name"], {})
        merged = dict(old)
        merged.update(one)
        by_name[one["name"]] = merged
    # The routes the app compiles in. The file may reorder them and add others, but it must never be
    # the reason one of them is missing: on 24 Dec the file named two routes, the app asked exactly
    # those two, and the iOS client - the one that answers a sampled refusal - was never asked at
    # all. A floor here means the file can only ever widen what the app asks.
    FLOOR = [
        {"name": "VISIONOS", "version": "1.04", "clientId": "101"},
        {"name": "IOS", "version": "20.10.4"},
        {"name": "ANDROID_VR", "version": "1.60.19"},
    ]
    for one in FLOOR:
        if one["name"] not in by_name:
            by_name[one["name"]] = dict(one)
            print(f"floor: added {one['name']}")

    merged_clients = list(by_name.values())

    out = dict(current)
    out["clients"] = merged_clients
    out.setdefault("min_app_code", 0)
    out["generated_by"] = "tools/refresh_client_config.py from NewPipeExtractor constants (data only)"
    text = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == text:
        print("no change")
        return 0
    open(OUT, "w", encoding="utf-8").write(text)
    print(f"wrote {len(merged_clients)} clients")
    return 0


if __name__ == "__main__":
    sys.exit(main())

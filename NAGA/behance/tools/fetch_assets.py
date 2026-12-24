"""Download the Poly Haven models (CC0) that the Behance scenes use as props.

    python -I fetch_assets.py <target folder>

Each model goes to <target>/<id>/<id>_<res>.blend with its pictures in <target>/<id>/textures/.
Poly Haven asks API clients for a User-Agent of their own; the one below carries no personal data.
"""
import json
import os
import sys
import urllib.request

UA = {"User-Agent": "blender-asset-fetch/1.0"}
ASSETS = {            # id: texture resolution
    "rock_07": "4k",
    "rock_09": "4k",
    "moon_rock_02": "4k",
    "shrub_04": "2k",
    "shrub_03": "2k",
    "fern_02": "2k",
    "nettle_plant": "2k",
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def main(target):
    for aid, res in ASSETS.items():
        info = json.loads(get("https://api.polyhaven.com/files/" + aid).decode("utf-8"))
        entry = info["blend"][res]["blend"]
        folder = os.path.join(target, aid)
        jobs = [(os.path.join(folder, "%s_%s.blend" % (aid, res)), entry["url"], entry["size"])]
        for rel, inc in entry.get("include", {}).items():
            jobs.append((os.path.join(folder, *rel.split("/")), inc["url"], inc["size"]))
        for path, url, size in jobs:
            if os.path.exists(path) and os.path.getsize(path) == size:
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            data = get(url)
            if len(data) != size:
                raise SystemExit("size mismatch for %s: %d != %d" % (url, len(data), size))
            with open(path, "wb") as f:
                f.write(data)
            print("ok %-60s %6.1f MB" % (os.path.relpath(path, target), size / 1e6))
    print("done")


if __name__ == "__main__":
    main(sys.argv[1])

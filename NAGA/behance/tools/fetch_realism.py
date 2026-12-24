"""Download the CC0 pictures that the realistic materials and the scanned floor use.

    python -I fetch_realism.py <assets folder>

    <assets>/textures/<id>/      Poly Haven surface scans (colour, roughness, normal, height)
    <assets>/hdri/               Poly Haven studio environment, for the reflections in the metal
    <assets>/imperfections/<id>/ ambientCG roughness maps: smudges, fine scratches, dust

Both libraries publish under CC0.  The User-Agent carries no personal data.
"""
import io
import json
import os
import sys
import urllib.request
import zipfile

UA = {"User-Agent": "blender-asset-fetch/1.0"}
PH_TEXTURES = {       # id: (resolution, {map: format})
    "moon_flat_macro_01": ("4k", {"Diffuse": "jpg", "Rough": "jpg", "nor_gl": "jpg", "Displacement": "exr"}),
    "moon_dusted_01": ("4k", {"Diffuse": "jpg", "Rough": "jpg", "nor_gl": "jpg", "Displacement": "exr"}),
}
PH_HDRIS = {"brown_photostudio_02": "2k"}
ACG = {               # id: download attribute
    "SurfaceImperfections014": "2K-JPG",
    "SurfaceImperfections020": "2K-JPG",
    "Scratches001": "2K-JPG",
    "Scratches004": "2K-JPG",
    "Fingerprints003": "2K-JPG",
}
PICTURES = (".jpg", ".jpeg", ".png", ".exr", ".tif", ".tiff")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        return r.read()


def save(path, url, size=None):
    if os.path.exists(path) and (size is None or os.path.getsize(path) == size):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    if size is not None and len(data) != size:
        raise SystemExit("size mismatch for %s: %d != %d" % (url, len(data), size))
    with open(path, "wb") as f:
        f.write(data)
    print("ok %-70s %6.1f MB" % (path[-70:], len(data) / 1e6))


def main(target):
    for aid, (res, maps) in PH_TEXTURES.items():
        info = json.loads(get("https://api.polyhaven.com/files/" + aid).decode("utf-8"))
        for name, fmt in maps.items():
            e = info[name][res][fmt]
            save(os.path.join(target, "textures", aid, "%s_%s_%s.%s" % (aid, name, res, fmt)), e["url"], e["size"])
    for aid, res in PH_HDRIS.items():
        info = json.loads(get("https://api.polyhaven.com/files/" + aid).decode("utf-8"))
        e = info["hdri"][res]["hdr"]
        save(os.path.join(target, "hdri", "%s_%s.hdr" % (aid, res)), e["url"], e["size"])
    for aid, attr in ACG.items():
        folder = os.path.join(target, "imperfections", aid)
        if os.path.isdir(folder) and os.listdir(folder):
            continue
        info = json.loads(get("https://ambientcg.com/api/v2/full_json?id=%s&include=downloadData" % aid).decode("utf-8"))
        files = info["foundAssets"][0]["downloadFolders"]["default"]["downloadFiletypeCategories"]["zip"]["downloads"]
        link = next(f for f in files if f["attribute"] == attr)
        data = get(link.get("downloadLink") or link["fullDownloadPath"])
        os.makedirs(folder, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for m in z.infolist():                    # pictures only, flat, by base name
                base = os.path.basename(m.filename)
                if m.is_dir() or not base.lower().endswith(PICTURES):
                    continue
                with open(os.path.join(folder, base), "wb") as f:
                    f.write(z.read(m))
                print("ok %-70s %6.1f MB" % (os.path.join("imperfections", aid, base), m.file_size / 1e6))
    print("done")


if __name__ == "__main__":
    main(sys.argv[1])

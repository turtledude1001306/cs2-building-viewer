#!/usr/bin/env python3
"""Add CS2 asset zips to the "CS2 building viewer" artifact (https://claude.ai/artifact/4nFQmzYZdrFVadAULR5qnr).

    python3 add_building.py --set "Set 2 canal mills" --manifest models.json --out pub  a.zip b.zip ...

1. Get the artifact's CURRENT models.json first (read_file). If it has none yet, omit the file.
2. Run this. It writes pub/models/<asset>.json and pub/models.json (old entries kept).
3. publish_files to the existing artifact (slug + base_version, default patch mode): as "models.json" and as
   "models/<asset>.json". Do not replace index.html. On a version conflict, re-read models.json and rerun.
   Publish in batches under 60 MiB.
"""
import argparse, base64, gzip, io, json, os, re, zipfile
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("zips", nargs="+"); ap.add_argument("--set", required=True)
ap.add_argument("--manifest", default="models.json"); ap.add_argument("--out", default="pub"); a = ap.parse_args()
found = {}
def read(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for p in z.namelist():
            f = p.split("/")[-1]
            if f.lower().endswith(".zip"): read(z.read(p)); continue
            m = re.match(r"(.+?)(?:_LOD[12])?(?:_Win|_Gls)?\.fbx$", f) or re.match(r"(.+?)(?:_LOD2)?_(?:BaseColor|Normal)\.png$", f)
            if m: found.setdefault(m[1], {})[f] = z.read(p)
for p in a.zips: read(open(p, "rb").read())
man = json.load(open(a.manifest)) if os.path.exists(a.manifest) else {}
os.makedirs(a.out + "/models", exist_ok=True)
for name, files in found.items():
    if name + ".fbx" not in files: continue
    pack = {}
    for f, d in files.items():
        if f.endswith(".png"):
            b = io.BytesIO(); Image.open(io.BytesIO(d)).convert("RGB").save(b, "JPEG", quality=88); d = b.getvalue()
        else: d = gzip.compress(d)
        pack[f] = base64.b64encode(d).decode()
    path = f"{a.out}/models/{name}.json"; json.dump(pack, open(path, "w"))
    man[name] = {"set": a.set, "v": man.get(name, {}).get("v", 0) + 1}
    print(path, round(os.path.getsize(path) / 1e6, 2), "MB")
json.dump(man, open(a.out + "/models.json", "w"), indent=1, sort_keys=True)

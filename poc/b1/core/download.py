#!/usr/bin/env python3
"""Download versioned official release asset and require GitHub release digest."""
import gzip,hashlib,json,os,pathlib,re,shutil,sys,urllib.request
VERSION="v1.19.35"
base="https://api.github.com/repos/MetaCubeX/mihomo/releases/tags/"+VERSION
def read(url,metadata=False):
    headers={"User-Agent":"UProxy-B1-validation"}
    if metadata:
        headers["Accept"]="application/vnd.github+json"
        token=os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"]="Bearer "+token
    # No credentials sent to binary CDN / release asset redirect.
    return urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=60)
with read(base,metadata=True) as response: release=json.load(response)
assert release["tag_name"]==VERSION and not release["draft"] and not release["prerelease"]
assets={a["name"]:a for a in release["assets"]}
# Prefer baseline x86-64 target; allow only exact filenames from this version.
for name in (f"mihomo-linux-amd64-v1-{VERSION}.gz",f"mihomo-linux-amd64-compatible-{VERSION}.gz",f"mihomo-linux-amd64-{VERSION}.gz"):
    if name in assets: break
else: raise RuntimeError("No suitable official linux amd64 asset")
asset=assets[name]
digest=asset.get("digest","")
assert re.fullmatch(r"sha256:[0-9a-f]{64}",digest),"Official asset digest unavailable"
url=asset["browser_download_url"]
assert url=="https://github.com/MetaCubeX/mihomo/releases/download/"+VERSION+"/"+name
out=pathlib.Path(sys.argv[1]); gz=out.with_suffix(".gz")
with read(url) as response, gz.open("wb") as f: shutil.copyfileobj(response,f)
with gz.open("rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
assert digest=="sha256:"+actual,"Digest mismatch"
with gzip.open(gz,"rb") as f,out.open("wb") as g: shutil.copyfileobj(f,g)
out.chmod(0o700); gz.unlink()
print(json.dumps({"release":VERSION,"asset":name,"sha256":actual,"asset_id":asset["id"]}))

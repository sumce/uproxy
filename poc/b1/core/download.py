#!/usr/bin/env python3
"""Download an official immutable versioned asset; pin digest observed in CI run #2."""
import gzip,hashlib,pathlib,shutil,sys,urllib.request
VERSION="v1.19.35"
ASSET="mihomo-linux-amd64-v1-v1.19.35.gz"
# GitHub official release API, authenticated CI run 49984696888, asset id 869492416.
SHA256="9380a643f794c115f4ac25ee6a78267e88992290222dea2b3e3523ae5e622ccb"
url="https://github.com/MetaCubeX/mihomo/releases/download/"+VERSION+"/"+ASSET
out=pathlib.Path(sys.argv[1]); gz=out.with_suffix(".gz")
with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"UProxy-B1-validation"}),timeout=60) as response,gz.open("wb") as file:
    shutil.copyfileobj(response,file)
with gz.open("rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
if actual!=SHA256: raise RuntimeError("Official pinned asset digest mismatch")
with gzip.open(gz,"rb") as f,out.open("wb") as g: shutil.copyfileobj(f,g)
out.chmod(0o700); gz.unlink()
print("Verified official asset:",ASSET,SHA256)

#!/bin/bash
set -euo pipefail
release="$1"
case "$release" in
  25.12.6) gcc=14.3.0; hash=1864152619092e781fa36a401960c8e9ae42d6a364c44ee5f0b197ca5f3c0fcc; suffix=apk ;;
  24.10.8) gcc=13.3.0; hash=ac4a0405d2eea821b06f93c14ba13ffa90ad0457648903df7dde02570027ab21; suffix=ipk ;;
  *) echo 'Unsupported PoC version'; exit 2 ;;
esac
file="openwrt-sdk-${release}-x86-64_gcc-${gcc}_musl.Linux-x86_64.tar.zst"
url="https://downloads.openwrt.org/releases/${release}/targets/x86/64/${file}"
root="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
curl -fL --retry 2 --max-time 240 "$url" -o "$work/$file"
echo "$hash  $work/$file" | sha256sum -c -
mkdir "$work/sdk"
tar --zstd -xf "$work/$file" --strip-components=1 -C "$work/sdk"
cd "$work/sdk"
mkdir -p package/uproxy-b1-probe
cp "$root/Makefile" package/uproxy-b1-probe/Makefile
printf 'CONFIG_PACKAGE_uproxy-b1-probe=m\n' > .config
make defconfig
make -j2 package/uproxy-b1-probe/compile V=s
artifact="$(find bin -type f -name "uproxy-b1-probe*.$suffix" | head -n1)"
test -n "$artifact" -a -s "$artifact"
printf 'PASS: %s %s %s\n' "$release" "$suffix" "$artifact"
sha256sum "$artifact"

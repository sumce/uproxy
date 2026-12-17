#!/bin/bash
set -euo pipefail
release="$1"
work="$(realpath "$2")"
root="$(cd "$(dirname "$0")" && pwd)"
case "$release" in
  25.12.6) hash=f8538784d0288b4133a99ac2a68443e4922ffde6343e80df56a5882364b9d499 ;;
  24.10.8) hash=23872c64fdb66d0765e0d17f71453a66e7a91e9ecb10606d5f738e6d166e14ae ;;
  *) exit 2 ;;
esac
mkdir -p "$work/lab"
image="openwrt-${release}-x86-64-generic-ext4-combined.img.gz"
curl -fL --retry 2 --max-time 180 "https://downloads.openwrt.org/releases/${release}/targets/x86/64/$image" -o "$work/$image"
echo "$hash  $work/$image" | sha256sum -c -
# Official combined images can carry metadata after the gzip stream.
# SHA256 checked above; permit only gzip's exact trailing-data warning, never CRC/truncation errors.
gzip_rc=0
LC_ALL=C gzip -dc "$work/$image" > "$work/root.img" 2>"$work/gzip.log" || gzip_rc=$?
if [[ "$gzip_rc" != 0 ]]; then
  cat "$work/gzip.log"
  [[ "$gzip_rc" == 2 ]] && grep -qxF "gzip: $work/$image: decompression OK, trailing garbage ignored" "$work/gzip.log"
  [[ "$(grep -cve '^$' "$work/gzip.log")" == 1 ]]
fi
test -s "$work/root.img"
rm "$work/$image"
# Lab disk carries local marker packages, Go smoke, and pinned independently downloaded core.
printf 'uproxy-b1-%s\n' "$release" > "$work/lab/UPROXY_DISPOSABLE_QEMU"
cp "$root/guest.sh" "$work/lab/guest.sh"
chmod 755 "$work/lab/guest.sh"
bash "$root/../sdk-probe.sh" "$release" "$work/lab"
(
  cd "$root/../../go-smoke"
  CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o "$work/lab/go-smoke" .
  CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go test -c -o "$work/lab/go-tests" .
)
python3 "$root/../../core/download.py" "$work/lab/mihomo"
chmod 755 "$work/lab/mihomo" "$work/lab/go-smoke" "$work/lab/go-tests"
# Distinct read-only ext4 data disk, no guest WAN and no host privileges.
truncate -s 160M "$work/lab.img"
mkfs.ext4 -F -q -d "$work/lab" "$work/lab.img"

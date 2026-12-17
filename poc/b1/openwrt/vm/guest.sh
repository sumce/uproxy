#!/bin/sh
# Run ONLY inside disposable official OpenWrt QEMU images booted with isolated NICs.
# Refuse normal machines by requiring VM-specific disk marker + explicit launch argument.
set -eu
[ "${1:-}" = "disposable-qemu-b1" ] || { echo "Refusing non-lab execution"; exit 2; }
case "${2:-}" in 25.12.6|24.10.8) release="$2";; *) exit 2;; esac
phase="${3:-}"
lab=/mnt/uproxy-b1-lab
[ -f "$lab/UPROXY_DISPOSABLE_QEMU" ] && [ "$(cat "$lab/UPROXY_DISPOSABLE_QEMU")" = "uproxy-b1-$release" ] || exit 2
. /etc/openwrt_release
[ "$DISTRIB_RELEASE" = "$release" ] || { echo "Wrong firmware: $DISTRIB_RELEASE"; exit 2; }
[ -f /sys/class/dmi/id/product_name ] && grep -Eq 'QEMU|Standard PC' /sys/class/dmi/id/product_name || { echo "No QEMU DMI marker"; exit 2; }
state=/root/uproxy-b1-lab-state
marker=/usr/share/uproxy-b1-probe/marker.txt
echo "Firmware=$DISTRIB_RELEASE arch=$DISTRIB_ARCH kernel=$(uname -r) phase=$phase"
install_marker() {
  if [ "$release" = 25.12.6 ]; then
    # Local SDK-generated, non-release probe package; bypass signature only in this VM fixture.
    apk add --allow-untrusted --no-network "$lab/marker-v$1.apk"
  else
    opkg install "$lab/marker-v$1.ipk"
  fi
}
check_marker() {
  test "$(cat "$marker")" = "UProxy B1 package-format marker only v0.0.$1"
  echo "PASS marker version 0.0.$1"
}
remove_marker() {
  if [ "$release" = 25.12.6 ]; then apk del --no-network uproxy-b1-probe
  else opkg remove uproxy-b1-probe
  fi
}
absent_table() {
  if nft list table inet "$1" >/dev/null 2>&1; then echo "FAIL unexpected table $1"; exit 1; fi
}
network_test() {
  command -v nft
  command -v fw4
  # Console login can arrive before netifd/firewall initialization.
  # Do not race stock boot or manually manufacture a passing framework state.
  for i in $(seq 1 45); do if nft list table inet fw4 >/dev/null 2>&1; then break; fi; sleep 1; done
  nft list table inet fw4 >/dev/null
  # Only manage our two clearly named tables.
  fw4 reload
  nft list table inet fw4 >/dev/null
  absent_table uproxy_b1_lab
  absent_table uproxy_b1_other
  absent_table uproxy_b1_partial
  nft add table inet uproxy_b1_other
  # The second command is intentionally invalid. Atomic netlink batch must roll back the first.
  if printf '%s\n' 'add table inet uproxy_b1_partial' 'add rule inet uproxy_b1_partial missing_chain counter' | nft -f -; then
    echo 'FAIL: malformed batch unexpectedly succeeded'; exit 1
  fi
  absent_table uproxy_b1_partial
  echo "PASS nft failed transaction left no partial table"
  cat >/tmp/uproxy-b1-rules.nft <<'RULES'
add table inet uproxy_b1_lab
add chain inet uproxy_b1_lab output { type filter hook output priority 50; policy accept; }
add rule inet uproxy_b1_lab output ip daddr 127.0.0.1 icmp type echo-request counter
add rule inet uproxy_b1_lab output ip6 daddr ::1 icmpv6 type echo-request counter
RULES
  nft -c -f /tmp/uproxy-b1-rules.nft
  nft -f /tmp/uproxy-b1-rules.nft
  ping -c 1 -W 2 127.0.0.1
  ping6 -c 1 -W 2 ::1 || ping -6 -c 1 -W 2 ::1
  rules="$(nft list table inet uproxy_b1_lab)"
  printf '%s\n' "$rules"
  printf '%s\n' "$rules" | grep -E 'ip daddr 127\.0\.0\.1 .*counter packets [1-9][0-9]*'
  printf '%s\n' "$rules" | grep -E 'ip6 daddr ::1 .*counter packets [1-9][0-9]*'
  echo "PASS IPv4 and IPv6 loopback packet counters"
  fw4 reload
  nft list table inet fw4 >/dev/null
  nft list table inet uproxy_b1_lab >/dev/null
  nft list table inet uproxy_b1_other >/dev/null
  echo "PASS owned and unrelated test tables survived fw4 reload"
  nft delete table inet uproxy_b1_lab
  absent_table uproxy_b1_lab
  nft list table inet uproxy_b1_other >/dev/null
  nft list table inet fw4 >/dev/null
  echo "PASS removing owned table preserved foreign and stock firewall tables"
  nft delete table inet uproxy_b1_other
  rm -f /tmp/uproxy-b1-rules.nft
}
core_test() {
  "$lab/mihomo" -v
  mkdir -p /tmp/uproxy-b1-core
  chmod 700 /tmp/uproxy-b1-core
  token="$(head -c 24 /dev/urandom | hexdump -v -e '1/1 "%02x"')"
  # Reject-only fixture, no external connectivity or proxy changes.
  cat >/tmp/uproxy-b1-core/config.yaml <<CONFIG
mixed-port: 18999
allow-lan: false
bind-address: 127.0.0.1
mode: rule
log-level: warning
external-controller: 127.0.0.1:19091
secret: "$token"
rules:
  - MATCH,REJECT
CONFIG
  chmod 600 /tmp/uproxy-b1-core/config.yaml
  "$lab/mihomo" -t -d /tmp/uproxy-b1-core -f /tmp/uproxy-b1-core/config.yaml
  "$lab/mihomo" -d /tmp/uproxy-b1-core -f /tmp/uproxy-b1-core/config.yaml >/tmp/uproxy-b1-core/log 2>&1 &
  core_pid=$!
  trap 'kill "$core_pid" 2>/dev/null || true; rm -rf /tmp/uproxy-b1-core' EXIT
  ready=
  for i in $(seq 1 25); do
    if wget -qO /tmp/uproxy-b1-core/version --header="Authorization: Bearer $token" http://127.0.0.1:19091/version && grep -q '1.19.35' /tmp/uproxy-b1-core/version; then ready=1; break; fi
    sleep 1
  done
  test "$ready" = 1
  cat /tmp/uproxy-b1-core/version
  echo
  grep -E '^(VmRSS|VmHWM|Threads):' "/proc/$core_pid/status"
  echo 'PASS Mihomo preflight and actual authenticated controller version inside OpenWrt'
  kill "$core_pid"
  wait "$core_pid" || true
  rm -rf /tmp/uproxy-b1-core
  trap - EXIT
}
case "$phase" in
  first)
    [ ! -e "$marker" ]
    install_marker 1; check_marker 1
    mkdir -p "$state"
    chmod 700 "$state"
    printf 'persistent-user-data\n' > "$state/user-data"
    install_marker 2; check_marker 2
    test "$(cat "$state/user-data")" = persistent-user-data
    echo 'PASS package upgrade preserved independent user state'
    network_test
    TMPDIR="$state" "$lab/go-smoke"
    TMPDIR="$state" "$lab/go-tests" -test.v -test.run='TestAtomicReplacement'
    echo 'PASS Go smoke and process-crash fixture on virtual ext4 root filesystem'
    core_test
    grep -E '^(MemTotal|MemAvailable):' /proc/meminfo
    df -k /
    sync
    echo 'PASS first boot'
    ;;
  second)
    check_marker 2
    test "$(cat "$state/user-data")" = persistent-user-data
    echo 'PASS upgraded package and user state survived guest reboot'
    absent_table uproxy_b1_lab
    for i in $(seq 1 20); do if nft list table inet fw4 >/dev/null 2>&1; then break; fi; sleep 1; done
    nft list table inet fw4 >/dev/null
    remove_marker
    [ ! -e "$marker" ]
    test "$(cat "$state/user-data")" = persistent-user-data
    echo 'PASS uninstall removed package files and retained user data'
    sync
    ;;
  *) exit 2 ;;
esac

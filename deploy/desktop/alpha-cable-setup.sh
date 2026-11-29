#!/usr/bin/env bash
# Runs locally on Alpha; leaves Wi-Fi, Docker and applications unchanged.
set -euo pipefail
[[ $EUID == 0 && $(hostname) == alpha ]] || { echo 'Run with sudo on Alpha.'; exit 1; }
[[ $(cat /sys/class/net/eno1/address) == b4:b6:86:91:e4:38 ]] || { echo 'Wrong wired adapter.'; exit 1; }
name=ascend-desktop-cable
mapfile -t ids < <(nmcli -t -f UUID,NAME con show | awk -F: '$2=="ascend-desktop-cable" {print $1}')
(( ${#ids[@]} <= 1 )) || { echo 'Duplicate cable profiles: stop for review.'; exit 1; }
if (( ${#ids[@]} == 0 )); then
    nmcli con add type ethernet ifname eno1 con-name "$name" 802-3-ethernet.mac-address B4:B6:86:91:E4:38 ipv4.method manual ipv4.addresses 192.168.137.2/30 ipv4.gateway 192.168.137.1 ipv4.dns '1.1.1.1 9.9.9.9' ipv4.route-metric 20 ipv6.method disabled connection.autoconnect yes
else
    id=${ids[0]}
    [[ $(nmcli -g connection.interface-name con show uuid "$id") == eno1 ]] || { echo 'Existing profile uses a different interface.'; exit 1; }
    [[ $(nmcli --escape no -g 802-3-ethernet.mac-address con show uuid "$id" | tr '[:upper:]' '[:lower:]') == b4:b6:86:91:e4:38 ]] || { echo 'Existing profile MAC differs.'; exit 1; }
    nmcli con mod uuid "$id" ipv4.method manual ipv4.addresses 192.168.137.2/30 ipv4.gateway 192.168.137.1 ipv4.dns '1.1.1.1 9.9.9.9' ipv4.route-metric 20 ipv6.method disabled connection.autoconnect yes
fi
nmcli con mod "$name" ipv4.routes '1.1.1.1/32 192.168.137.1,9.9.9.9/32 192.168.137.1'
# This host did not publish the profile's DNS to resolved. Keep the workaround
# scoped to this one physical connection, without restarting global DNS/networking.
hook=/etc/NetworkManager/dispatcher.d/70-ascend-cable-dns
draft=$(mktemp)
trap 'rm -f "$draft"' EXIT
cat >"$draft" <<'HOOK'
#!/bin/sh
set -eu
[ "$1" = eno1 ] && [ "$2" = up ] && [ "${CONNECTION_ID:-}" = ascend-desktop-cable ] || exit 0
[ "$(cat /sys/class/net/eno1/address)" = b4:b6:86:91:e4:38 ] || exit 1
resolvectl dns eno1 1.1.1.1 9.9.9.9
resolvectl domain eno1 '~.'
resolvectl default-route eno1 yes
HOOK
if [[ -e $hook ]] && ! cmp -s "$draft" "$hook"; then
    echo 'A different DNS hook already exists; stop for review.'; exit 1
fi
install -o root -g root -m 700 "$draft" "$hook"
nmcli con up "$name"
CONNECTION_ID="$name" "$hook" eno1 up
ip -br addr show eno1
ip -4 route get 1.1.1.1
https=0; dns=0
curl --noproxy '*' -4 --interface eno1 --connect-timeout 8 --max-time 20 -fsS https://example.com/ -o /dev/null || https=$?
timeout 15 resolvectl --cache=no --interface=eno1 query example.com >/dev/null || dns=$?
printf '{"configured":true,"wired_https_exit":%d,"wired_dns_exit":%d}\n' "$https" "$dns" |
    curl --noproxy '*' -4 --interface eno1 -fsS --max-time 8 -X POST --data-binary @- http://192.168.137.1:8787/result || true
printf '\nCable configured. HTTPS test=%d, DNS test=%d (0 means passed).\n' "$https" "$dns"

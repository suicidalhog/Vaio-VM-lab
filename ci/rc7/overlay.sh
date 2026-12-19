#!/usr/bin/env bash
set -euo pipefail
# Run in the build tree, never against the host.
root=upstream/root
kit="$root/opt/vaio-gaming-kit"
pin=$(cat ci/rc7/payload.sha256)
[[ $pin =~ ^[a-f0-9]{64}$ ]]
echo "$pin  $kit/PAYLOAD.sha256" | sha256sum -c -
(cd "$kit" && sha256sum -c PAYLOAD.sha256)
test "$(wc -l < "$kit/PAYLOAD.sha256")" -eq 44
install -Dm644 ci/rc7/payload.sha256 "$root/usr/share/vaio-rc7/payload.sha256"
cp "$kit/PAYLOAD.sha256" evidence/
# This service is DMI gated and runs only in a dedicated Live VM.
qa="$root/usr/local/libexec/vaio-live-qa"
grep -Fxq 'echo VAIO_LIVE_TESTS_PASSED' "$qa"
sed -i '/^echo VAIO_LIVE_TESTS_PASSED$/d' "$qa"
cat >> "$qa" <<'LIVE'
[[ "$(findmnt -n -o FSTYPE /)" == overlay ]]
rpm -q konsole authselect dnf5 firewalld
[[ $(getenforce) == Enforcing ]]
echo "$(cat /usr/share/vaio-rc7/payload.sha256)  PAYLOAD.sha256" | sha256sum -c -
runuser -u vaioqa -- python3 -B -c 'import maintenance as m; from pathlib import Path; assert m.payload(Path("/opt/vaio-gaming-kit"))'
runuser -u vaioqa -- python3 -B maintenance.py backup
runuser -u vaioqa -- python3 -B maintenance.py list | grep -F 'íntegro'
echo VAIO_RC7_MAINTENANCE_OK
echo VAIO_LIVE_TESTS_PASSED
LIVE
bash -n "$qa"

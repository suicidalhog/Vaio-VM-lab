#!/usr/bin/bash
# ONLY the ephemeral Fedora container launched by rc7-transaction.yml.
set -euo pipefail
[[ -f /.dockerenv && $EUID == 0 && $PWD == /tmp && -d /evidence ]]
[[ $(cat /run/vaio-rc7-test) == isolated-dnf && ! -e /dev/vda && ! -e /dev/sda ]]
export LC_ALL=C
source /etc/os-release
[[ $ID == fedora && $VERSION_ID == 45 ]]
dnf5 --version
options=('--setopt=*.pkg_gpgcheck=1' '--setopt=*.skip_if_unavailable=0' '--setopt=localpkg_gpgcheck=1')
dnf5 --repo=fedora "${options[@]}" -y install kernel-core mesa-vulkan-drivers python3 rpm-build
# Refuse a locally built unsigned, data-only package with no scripts.
mkdir /tmp/rpms
cat >/tmp/probe.spec <<'SPEC'
Name: vaio-unsigned-fixture
Version: 1
Release: 1
Summary: Non-executable signature rejection test
License: MIT
BuildArch: noarch
%description
A disposable DNF5 test package
%install
mkdir -p %{buildroot}/usr/share/vaio-test
echo fixture >%{buildroot}/usr/share/vaio-test/demo.txt
%files
/usr/share/vaio-test/demo.txt
SPEC
rpmbuild -bb --define '_rpmdir /tmp/rpms' /tmp/probe.spec
if dnf5 --disablerepo='*' "${options[@]}" -y install /tmp/rpms/noarch/*.rpm > /tmp/reject.log 2>&1; then
  echo "Unexpected acceptance of an unsigned RPM"; exit 1
fi
cat /tmp/reject.log
grep -Ei 'not signed|unsigned package|signature verification failed|signature check failed|does not have a signature' /tmp/reject.log
if rpm -q vaio-unsigned-fixture; then exit 1; fi
echo 'unsigned RPM rejected' > /evidence/signatures.txt
inventory() {
  rpm -q --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core mesa-vulkan-drivers | sort -V
}
inventory | tee /evidence/before.txt
mapfile -t previous < <(rpm -q kernel-core)
# Exercise the actual check function. Mirrors may return 0 or 100.
python3 -c 'import sys;sys.path.insert(0,"/src/ci/rc7");import maintenance as m; m.check_updates()'
# Update the isolated container only. No user HOME or host /boot is mounted.
dnf5 --repo=fedora --repo=updates --refresh "${options[@]}" -y upgrade
inventory | tee /evidence/after.txt
dnf5 check
for old in "${previous[@]}"; do rpm -q "$old"; done
mapfile -t current < <(rpm -q kernel-core)
if (( ${#current[@]} < 2 )); then
  echo 'No distinct updated kernel installed; retention not proven'; exit 1
fi
printf '%s\n' 'New kernel installed. Prior kernel retained. No boot attempted.' | tee /evidence/result.txt

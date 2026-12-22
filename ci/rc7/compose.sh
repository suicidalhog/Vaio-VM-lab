#!/usr/bin/env bash
set -euo pipefail
[[ -f /.dockerenv && -d /work/evidence ]]
cd /work
dnf -y install kiwi kiwi-systemdeps-iso-media python3-lxml git unzip xorriso isomd5sum 2>&1 | tee evidence/build-deps.log
cat /etc/os-release > evidence/build-os.txt
kiwi-ng --version > evidence/kiwi-version.txt
git clone --depth 1 --branch f45 https://forge.fedoraproject.org/releng/kiwi-descriptions.git upstream 2>&1 | tee evidence/upstream-fetch.log
git -C upstream fetch --depth 1 origin daf359394913068f4fc18a8b7aafc404caeb8257
git -C upstream checkout --detach daf359394913068f4fc18a8b7aafc404caeb8257
git -C upstream rev-parse HEAD > evidence/upstream-commit.txt
unzip -q VAIO_VM_Lab_RC2.zip
kit=/work/VAIO-VM-Lab/VAIO-Fedora-Gaming-Kit-v6-RC2
(cd "$kit" && sha256sum -c SHA256SUMS && bash self-test.sh) 2>&1 | tee evidence/kit-tests.log
python3 ci/rc7/prepare.py "$kit" 2>&1 | tee evidence/rc7-patch.log
(cd "$kit" && bash self-test.sh) 2>&1 | tee evidence/rc7-tests.log
python3 prepare-kiwi.py upstream "$kit" 2>&1 | tee evidence/overlay.log
bash ci/rc7/overlay.sh
# Suppress xtrace just for the measured secure EFI value.
sed -i '/printf .VAIO_SECUREBOOT_VALUE=/i\            set +x' upstream/root/usr/local/libexec/vaio-live-qa
sed -i '/od -An -tu1 -j4 -N1/a\            set -x' upstream/root/usr/local/libexec/vaio-live-qa
bash -n upstream/root/usr/local/libexec/vaio-live-qa
(cd "$kit" && python3 /work/ci/test-resource-lab.py) 2>&1 | tee evidence/resource-tests.log
(cd "$kit" && python3 /work/ci/test-gaming-readiness.py) 2>&1 | tee evidence/readiness-tests.log
cp upstream/Fedora.kiwi evidence/custom.kiwi
kiwi-ng --profile KDE-Desktop-Live --kiwi-file Fedora.kiwi --type iso --debug --logfile /work/evidence/kiwi.log system build --description /work/upstream --target-dir /work/result 2>&1 | tee evidence/compose.log
mapfile -d "" images < <(find /work/result -maxdepth 2 -type f -name "*.iso" -print0)
test "${#images[@]}" = 1
iso="${images[0]}"
xorriso -indev "$iso" -report_el_torito plain 2>&1 | tee evidence/el-torito.txt
grep -Eiq "UEFI|EFI" evidence/el-torito.txt
checkisomd5 --verbose "$iso" > evidence/embedded-checksum.txt 2>&1
mv "$iso" /work/VAIO-Fedora45-KDE-RC7.iso
cd /work
sha256sum VAIO-Fedora45-KDE-RC7.iso | tee evidence/ISO.sha256

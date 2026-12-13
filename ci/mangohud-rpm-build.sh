#!/usr/bin/env bash
# Build a local Fedora RPM backport. Only in a disposable Fedora container.
set -euo pipefail
[[ -f /.dockerenv && $EUID == 0 ]] || { echo "Container required"; exit 2; }
mkdir -p /evidence /packages /tmp/srpm
trap 'rc=$?; echo "RPM build exit=$rc at line $LINENO"; chmod -R a+rX /evidence /packages || true; exit "$rc"' EXIT
set -x
dnf -y install rpm-build rpmdevtools dnf5-plugins fedora-gpg-keys python3 patch gcc-c++ libstdc++-static 2>&1 | tee /evidence/deps.log
dnf download --source --destdir /tmp/srpm 'mangohud-0.8.3~rc1-4.fc45' 2>&1 | tee /evidence/download.log
find /tmp/srpm -maxdepth 2 -ls | tee /evidence/download-files.txt
mapfile -t sources < <(find /tmp/srpm -maxdepth 2 -type f -name '*.src.rpm')
[[ ${#sources[@]} == 1 ]]
srpm=${sources[0]}
rpm -qp --qf '%{NAME} %{VERSION} %{RELEASE}\n' "$srpm" | tee /evidence/source-nevra.txt
[[ $(cat /evidence/source-nevra.txt) == 'mangohud 0.8.3~rc1 4.fc45' ]]
rpm -ql fedora-gpg-keys | grep -E "fedora-45" | tee /evidence/key-inventory.txt
key=/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-45-primary
if [[ ! -f "$key" ]]; then key=/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-45-x86_64; fi
test -f "$key"
rpmkeys --import "$key"
rpmkeys --checksig --verbose "$srpm" 2>&1 | tee /evidence/source-signature.txt
grep -Ei 'signature.*: OK' /evidence/source-signature.txt
sha256sum "$srpm" | tee /evidence/original-source.sha256
dnf -y builddep "$srpm" 2>&1 | tee /evidence/builddeps.log
useradd -m -s /bin/bash builder
runuser -u builder -- rpmdev-setuptree
runuser -u builder -- rpm -i "$srpm"
spec=/home/builder/rpmbuild/SPECS/mangohud.spec
test -f "$spec"
cp "$spec" /evidence/original.spec
# Exact upstream hunk from 9400280, not a change to assertion settings.
cat > /home/builder/rpmbuild/SOURCES/vaio-imgui-fix.patch <<'PATCH'
--- a/src/overlay.cpp
+++ b/src/overlay.cpp
@@ -603,9 +603,9 @@ static void render_benchmark(swapchain_stats& data, const struct overlay_params&
    ImGui::PushStyleColor(ImGuiCol_FrameBg, ImVec4(0.0, 0.0, 0.0, alpha / params.background_alpha));
    ImGui::Dummy(ImVec2(0.0f, 8.0f));
    if (params.enabled[OVERLAY_PARAM_ENABLED_histogram])
-      ImGui::PlotHistogram("", benchmark.fps_data.data(), benchmark.fps_data.size(), 0, "", 0.0f, max + 10, ImVec2(ImGui::GetContentRegionAvail().x, 50));
+      ImGui::PlotHistogram("##plot_histogram", benchmark.fps_data.data(), benchmark.fps_data.size(), 0, "", 0.0f, max + 10, ImVec2(ImGui::GetContentRegionAvail().x, 50));
    else
-      ImGui::PlotLines("", benchmark.fps_data.data(), benchmark.fps_data.size(), 0, "", 0.0f, max + 10, ImVec2(ImGui::GetContentRegionAvail().x, 50));
+      ImGui::PlotLines("##plot_lines", benchmark.fps_data.data(), benchmark.fps_data.size(), 0, "", 0.0f, max + 10, ImVec2(ImGui::GetContentRegionAvail().x, 50));
    ImGui::PopStyleColor(2);
    ImGui::End();
 }
PATCH
python3 - "$spec" <<'PY'
import pathlib,re,sys
p=pathlib.Path(sys.argv[1]);s=p.read_text()
assert not re.search(r"(?m)^Source9999:",s)
s,n=re.subn(r"(?m)^Release:\s*[^\n]+$", "Release: 4.vaio1%{?dist}",s)
assert n==1
pos=re.search(r"(?m)^%description(?:\s|$)",s);assert pos
s=s[:pos.start()]+"Source9999: vaio-imgui-fix.patch\n\n"+s[pos.start():]
start=re.search(r"(?m)^%prep\s*$",s);assert start
end=re.search(r"(?m)^%(?:generate_buildrequires|build|install|check|files|changelog)(?:\s|$)",s[start.end():]);assert end
idx=start.end()+end.start()
s=s[:idx]+"patch --batch --forward --fuzz=0 -p1 < %{SOURCE9999}\n\n"+s[idx:]
p.write_text(s)
PY
cp "$spec" /evidence/modified.spec
cp /home/builder/rpmbuild/SOURCES/vaio-imgui-fix.patch /evidence/
chown -R builder:builder /home/builder/rpmbuild
runuser -u builder -- rpmbuild -ba --define "_smp_build_ncpus 4" "$spec" 2>&1 | tee /evidence/rpmbuild.log
# Preserve source + exact binary; no publication if runtime QA fails.
find /home/builder/rpmbuild/RPMS -type f -name 'mangohud-0.8.3~rc1-4.vaio1.fc45.x86_64.rpm' -exec cp {} /packages/ \;
find /home/builder/rpmbuild/SRPMS -type f -name 'mangohud-0.8.3~rc1-4.vaio1.fc45.src.rpm' -exec cp {} /packages/ \;
test -f '/packages/mangohud-0.8.3~rc1-4.vaio1.fc45.x86_64.rpm'
test -f '/packages/mangohud-0.8.3~rc1-4.vaio1.fc45.src.rpm'
(cd /packages && sha256sum *.rpm > SHA256SUMS)
rpm -qp --qf '%{NAME} %{VERSION} %{RELEASE} %{ARCH}\n' /packages/*.rpm | tee /evidence/rpm-nevra.txt

#!/usr/bin/env bash
# Real MangoHud capture on software Vulkan. Never interpret these data as VAIO FPS.
set -euo pipefail
out=/evidence
# Preserve diagnostics even when a child aborts; runner must read all evidence.
trap 'rc=$?; for f in "$out"/baseline-render.log "$out"/render.log; do if [[ -f "$f" ]]; then echo "=== $f ==="; tail -n 100 "$f"; fi; done; chmod -R a+rX "$out" || true; exit "$rc"' EXIT
ulimit -c 0
mkdir -p "$out"/capture/synthetic/baseline/vkcube
dnf -y install util-linux python3 unzip vulkan-tools mesa-vulkan-drivers mangohud xorg-x11-server-Xvfb xorg-x11-xauth dbus-daemon 2>&1 | tee "$out/packages.log"
dnf repoquery --available mangohud 2>&1 | tee "$out/mangohud-available.txt" || echo "Optional package inventory unavailable"
rpm -q mangohud | tee "$out/mangohud-distro-version.txt"
# Source test only in an isolated disposable container, not the user's OS.
dnf -y install git gcc gcc-c++ libstdc++-devel libstdc++-static meson ninja-build pkgconf-pkg-config gperf glslang vulkan-loader-devel vulkan-headers libglvnd-devel mesa-libgbm-devel libdrm-devel libcap-devel systemd-devel yaml-cpp-devel libX11-devel libXrandr-devel libXext-devel dbus-devel wayland-devel libxkbcommon-devel python3-mako libxkbcommon-x11-devel 2>&1 | tee "$out/build-deps.log"
revision=9400280e0daa000def18931c3fce80511d53b1c0
git clone --no-checkout https://github.com/flightlessmango/MangoHud.git /tmp/mangohud-source
git -C /tmp/mangohud-source checkout --detach "$revision"
git -C /tmp/mangohud-source submodule update --init --recursive
git -C /tmp/mangohud-source rev-parse HEAD | tee "$out/source-revision.txt"
test "$(cat "$out/source-revision.txt")" = "$revision"
git -C /tmp/mangohud-source submodule status --recursive > "$out/submodules.txt"
# Keep assertions enabled: the test must not hide the original defect.
grep -nE 'Plot(Histogram|Lines)\("##plot_' /tmp/mangohud-source/src/overlay.cpp | tee "$out/fix-evidence.txt"
test "$(wc -l < "$out/fix-evidence.txt")" -ge 2
meson setup /tmp/mangohud-source/build /tmp/mangohud-source --prefix=/usr/local -Dwith_xnvctrl=disabled -Dwith_nvml=disabled -Dmangoplot=disabled -Db_ndebug=false 2>&1 | tee "$out/meson.log"
g++ -print-file-name=libstdc++.so | tee "$out/cxx-library.txt"
test -f "$(g++ -print-file-name=libstdc++.so)"
g++ -print-file-name=libstdc++.a | tee "$out/cxx-static-library.txt"
test -f "$(g++ -print-file-name=libstdc++.a)"
ninja -C /tmp/mangohud-source/build -j 4 2>&1 | tee "$out/build.log"
# Remove the distribution RPM only in this disposable container to avoid duplicate Vulkan layers.
rpm -e mangohud
meson install -C /tmp/mangohud-source/build 2>&1 | tee "$out/install.log"
test -x /usr/local/bin/mangohud
find /usr/local -iname '*mangohud*' > "$out/source-installed-files.txt"
ldconfig
echo 'ca8b7924fbd8129a3661373bf304968acb4f798936be961e7a1d20fa6cbfdbd0  /src/VAIO_VM_Lab_RC2.zip' | sha256sum -c -
unzip -q /src/VAIO_VM_Lab_RC2.zip -d /tmp/kit
kit=/tmp/kit/VAIO-VM-Lab/VAIO-Fedora-Gaming-Kit-v6-RC2
(cd "$kit" && sha256sum -c SHA256SUMS) | tee "$out/kit-checksum.txt"
icd=$(find /usr/share/vulkan/icd.d -maxdepth 1 -name 'lvp_icd*.json' -print -quit)
test -n "$icd"
useradd -m -s /bin/bash vaioqa
mkdir -m 700 /tmp/vaio-runtime
chown -R vaioqa:vaioqa /tmp/vaio-runtime "$out/capture"
cat > /tmp/vaio-runtime/MangoHud.conf <<'CONF'
fps
frametime
frame_timing
cpu_stats
ram
autostart_log=1
log_duration=6
log_interval=100
permit_upload=0
output_folder=/evidence/capture/synthetic/baseline/vkcube
CONF
# Test with HUD visible, reproducing the original failed condition.
chown vaioqa:vaioqa /tmp/vaio-runtime/MangoHud.conf
chmod 600 /tmp/vaio-runtime/MangoHud.conf
cp /tmp/vaio-runtime/MangoHud.conf "$out/capture-config.txt"
# Capture the actual device used, not just the presence of an ICD file.
runuser -u vaioqa -- env XDG_RUNTIME_DIR=/tmp/vaio-runtime VK_DRIVER_FILES="$icd" vulkaninfo --summary > "$out/vulkan.txt" 2>&1
grep -qi llvmpipe "$out/vulkan.txt"
# Test the same unprivileged rendering path without MangoHud first.
base_rc=0
runuser -u vaioqa -- env XDG_RUNTIME_DIR=/tmp/vaio-runtime VK_DRIVER_FILES="$icd" xvfb-run -a -s '-screen 0 1280x720x24' timeout 30s vkcube --c 240 > "$out/baseline-render.log" 2>&1 || base_rc=$?
printf 'baseline_render_exit=%s\n' "$base_rc" | tee "$out/baseline-status.txt"
[[ "$base_rc" == 0 ]] || exit 1
rc=0
runuser -u vaioqa -- env XDG_RUNTIME_DIR=/tmp/vaio-runtime VK_DRIVER_FILES="$icd" MANGOHUD_CONFIGFILE=/tmp/vaio-runtime/MangoHud.conf MANGOHUD=1 xvfb-run -a -s '-screen 0 1280x720x24' timeout -k 3s 22s /usr/local/bin/mangohud vkcube > "$out/render.log" 2>&1 || rc=$?
printf 'render_exit=%s\n' "$rc" | tee "$out/render-status.txt"
# vkcube is intentionally bounded after the six-second recording.
python3 "$kit/analyze.py" "$out/capture" | tee "$out/analysis.txt"
python3 - "$out" "$rc" <<'PY'
import csv,json,math,pathlib,sys
root=pathlib.Path(sys.argv[1])
files=list((root/"capture").rglob("*.csv"))
rows=list(csv.DictReader((root/"capture/comparison.csv").open()))
valid=[r for r in rows if int(r["samples"])>=10 and float(r["mean_reported_fps"])>0 and float(r["p99_ms"])>0]
exitcode=int(sys.argv[2])
summary=list((root/"capture").rglob("*_summary.csv"))
result={"render_exit":exitcode,"summary_files":len(summary),"environment":"llvmpipe CPU renderer / Xvfb / container", "not_physical_vaio":True,"csv_files_excluding_summary":len([p for p in files if p.name!="comparison.csv" and not p.name.endswith("_summary.csv")]),"parsed_logs":len(rows),"valid_logs":len(valid),"parser_passed":bool(valid),"passed":bool(valid) and bool(summary) and exitcode in (0,124)}
(root/"result.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
if not result["passed"]: raise SystemExit("Capture, summary or runtime failed; see separate parser_passed field")
PY

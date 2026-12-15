#!/usr/bin/env bash
# Disposable Fedora only: validate actual RC6 launcher + qualified RPM.
set -euo pipefail
[[ -f /.dockerenv && $EUID == 0 ]]
out=/evidence
mkdir -p "$out"
trap 'rc=$?; chmod -R a+rX "$out" || true; exit "$rc"' EXIT
ulimit -c 0
dnf -y install util-linux python3 unzip vulkan-tools mesa-vulkan-drivers xorg-x11-server-Xvfb xorg-x11-xauth xdotool /usr/bin/xwininfo openbox dbus-daemon 2>&1 | tee "$out/deps.log"
(cd /pkg && sha256sum -c SHA256SUMS)
echo '00f1297fbdf25a6570f321e6dee5ce67121a599a8cc056f172527dcf2527e5a6  /pkg/mangohud-0.8.3~rc1-4.vaio1.fc45.x86_64.rpm' | sha256sum -c -
dnf -y install '/pkg/mangohud-0.8.3~rc1-4.vaio1.fc45.x86_64.rpm' 2>&1 | tee "$out/install.log"
rpm -q mangohud | tee "$out/rpm.txt"
echo 'ca8b7924fbd8129a3661373bf304968acb4f798936be961e7a1d20fa6cbfdbd0  /src/VAIO_VM_Lab_RC2.zip' | sha256sum -c -
unzip -q /src/VAIO_VM_Lab_RC2.zip -d /tmp/kit
kit=/tmp/kit/VAIO-VM-Lab/VAIO-Fedora-Gaming-Kit-v6-RC2
(cd "$kit" && sha256sum -c SHA256SUMS)
python3 /src/ci/prepare-rc6.py "$kit" /src/ci /src/docs
useradd -m -s /bin/bash vaioqa
cp -a "$kit" /home/vaioqa/kit
mkdir -m 700 /home/vaioqa/runtime
chown -R vaioqa:vaioqa /home/vaioqa
icd=$(find /usr/share/vulkan/icd.d -maxdepth 1 -name 'lvp_icd*.json' -print -quit)
test -n "$icd"
runuser -u vaioqa -- env XDG_RUNTIME_DIR=/home/vaioqa/runtime VK_DRIVER_FILES="$icd" vulkaninfo --summary > "$out/vulkan.txt" 2>&1
grep -qi llvmpipe "$out/vulkan.txt"
runuser -u vaioqa -- bash /home/vaioqa/kit/hud-qualify.sh | tee "$out/guard.txt"
# An actual no-HUD launch through the unchanged RC6 wrapper.
runuser -u vaioqa -- env XDG_RUNTIME_DIR=/home/vaioqa/runtime VK_DRIVER_FILES="$icd" xvfb-run -a timeout 30s bash /home/vaioqa/kit/launch.sh poe2 baseline vkcube --c 240 > "$out/baseline.log" 2>&1
cat > /home/vaioqa/capture.sh <<'SH'
#!/usr/bin/env bash
set -euo pipefail
cd "$HOME/kit"
export VAIO_ENABLE_MANGOHUD=1 VAIO_SCENE=synthetic-vkcube
openbox >/tmp/vaio-openbox.log 2>&1 &
sleep 2
xwininfo -root -tree
bash launch.sh poe2 baseline vkcube &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
window=
for i in $(seq 1 20); do
  window=$(xwininfo -root -tree | awk '/"Vkcube X11"/ {print $1; exit}')
  [[ -n "$window" ]] && break
  kill -0 "$pid"
  sleep 1
done
xwininfo -root -tree
if [[ -z "$window" ]]; then echo "Renderer window not found"; exit 1; fi
xwininfo -id "$window"
xdotool getwindowname "$window"
xdotool windowactivate --sync "$window"
xdotool windowfocus --sync "$window"
xdotool keydown Shift_L keydown F2
sleep 1.2
xdotool keyup F2 keyup Shift_L
# Leave the configured 120-second recording to stop automatically.
# Do not toggle a second time: key repeat could start a new capture.
sleep 126
kill -0 "$pid"
find "$HOME/kit/logs" -name "*.csv" -ls
xdotool key Escape
for i in $(seq 1 10); do
  kill -0 "$pid" 2>/dev/null || break
  sleep 1
done
if kill -0 "$pid" 2>/dev/null; then
  echo "Renderer did not exit normally after Escape"
  exit 1
fi
wait "$pid"
trap - EXIT
SH
chown vaioqa:vaioqa /home/vaioqa/capture.sh
rc=0
runuser -u vaioqa -- env XDG_RUNTIME_DIR=/home/vaioqa/runtime VK_DRIVER_FILES="$icd" xvfb-run -a -s '-screen 0 1280x720x24' timeout -k 5s 185s bash /home/vaioqa/capture.sh > "$out/capture.log" 2>&1 || rc=$?
cp -a /home/vaioqa/kit/logs "$out/logs"
python3 "$kit/analyze.py" "$out/logs" | tee "$out/analysis.txt"
python3 - "$out" "$rc" <<'PY'
import csv,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);rc=int(sys.argv[2])
sessions=[p for p in (root/"logs").rglob("session.txt")]
hud=[p.parent for p in sessions if "hud_enabled=1" in p.read_text().splitlines()]
nohud=[p.parent for p in sessions if "hud_enabled=0" in p.read_text().splitlines()]
def clean(d):
    p=d/"exit-code.txt"
    return p.is_file() and p.read_text().strip()=="0"
summaries=[p for d in hud for p in d.glob("*_summary.csv")]
rows=list(csv.DictReader((root/"logs/comparison.csv").open()))
valid=[r for r in rows if int(r["samples"])>=10 and float(r["mean_reported_fps"])>0]
full=[r for r in valid if 115<=float(r["duration_s_from_elapsed_ns"])<=125 and pathlib.Path(root/"logs"/r["file"]).with_name(pathlib.Path(r["file"]).stem+"_summary.csv").is_file()]
result={"environment":"llvmpipe / Xvfb","physical_benchmark":False,"target_duration_s":120,"full_duration_logs":len(full),"durations_s":[float(r["duration_s_from_elapsed_ns"]) for r in valid],"capture_exit":rc,"baseline_ok":any(map(clean,nohud)),"hud_normal_exit":any(map(clean,hud)),"summary_count":len(summaries),"parsed_logs":len(valid)}
result["passed"]=rc==0 and result["baseline_ok"] and result["hud_normal_exit"] and bool(summaries) and bool(full)
(root/"result.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
sys.exit(0 if result["passed"] else 1)
PY

#!/usr/bin/env python3
"""Post-install graphical session qualification on an isolated disposable overlay.
This is an autologin fixture, NOT validation of the unmodified OOBE account wizard
or password authentication. No changes to source disk or distributed ISO.
"""
import json,os,pathlib,secrets,shutil,subprocess,tempfile,time,importlib.util
P=pathlib.Path
spec=importlib.util.spec_from_file_location("probe",P(__file__).with_name("qemu-probe.py"))
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
USER_SCRIPT=r'''#!/usr/bin/bash
set -euo pipefail
[[ $(id -un) == vaioqa && $EUID != 0 ]]
[[ $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(findmnt -n -o FSTYPE /) != overlay && $(findmnt -n -o FSTYPE /) != squashfs ]]
[[ $XDG_SESSION_TYPE == wayland && $XDG_CURRENT_DESKTOP == *KDE* ]]
for i in $(seq 1 60); do
  if pgrep -u "$UID" -x plasmashell >/dev/null && pgrep -u "$UID" -x kwin_wayland >/dev/null; then break; fi
  sleep 2
done
pgrep -u "$UID" -x plasmashell >/dev/null
pgrep -u "$UID" -x kwin_wayland >/dev/null
session=$(loginctl show-user "$UID" -p Display --value)
[[ -n "$session" ]]
[[ $(loginctl show-session "$session" -p Type --value) == wayland ]]
[[ $(loginctl show-session "$session" -p Active --value) == yes ]]
mkdir -p "$HOME/vaioqa-evidence"
counter="$HOME/vaioqa-evidence/boot-count"
n=0
if [[ -f "$counter" ]]; then read -r n < "$counter"; fi
[[ $n == 0 || $n == 1 ]]
n=$((n+1))
{
  echo "=== installed root, real logged-in Plasma Wayland session ==="
  grep -E '^VERSION_ID="?45"?$' /etc/os-release
  test -d /sys/firmware/efi
  systemctl is-active display-manager.service
  (cd /opt/vaio-gaming-kit && sha256sum -c PAYLOAD.sha256)
  bash /opt/vaio-gaming-kit/setup.sh --profiles-only
  timeout 90 "$HOME/.local/bin/vaio-control-center" --smoke-test
  python3 /opt/vaio-gaming-kit/gaming-readiness.py --mode local --output "$HOME/vaioqa-evidence/local-$n.json" >/dev/null
  python3 /opt/vaio-gaming-kit/gaming-readiness.py --mode cloud --output "$HOME/vaioqa-evidence/cloud-$n.json" >/dev/null
  echo VAIO_QA_SESSION_PASS
} > "$HOME/vaioqa-evidence/session-$n.log" 2>&1
grep -F 'GUI smoke OK: 10 abas' "$HOME/vaioqa-evidence/session-$n.log"
printf '%s\n' "$n" > "$counter"
printf '%s\n' "$n" > "$XDG_RUNTIME_DIR/vaioqa-session-done"
'''
OBSERVER=r'''#!/usr/bin/bash
set -euo pipefail
exec >/dev/ttyS0 2>&1
[[ $EUID == 0 && $(cat /sys/class/dmi/id/product_name) == VAIO-INSTALL-CI ]]
[[ $(systemd-detect-virt) == kvm || $(systemd-detect-virt) == qemu ]]
[[ $(findmnt -n -o FSTYPE /) != overlay && $(findmnt -n -o FSTYPE /) != squashfs ]]
echo VAIO_QA_OBSERVER_STARTED
getenforce
systemctl is-active display-manager.service || true
uid=$(id -u vaioqa)
[[ $uid -ge 1000 ]]
for i in $(seq 1 150); do
  p=/run/user/$uid/vaioqa-session-done
  if [[ -f "$p" && ! -L "$p" && $(stat -c %u "$p") == "$uid" ]]; then
    read -r n < "$p"
    [[ $n == 1 || $n == 2 ]]
    session=$(loginctl show-user "$uid" -p Display --value)
    [[ $(loginctl show-session "$session" -p Type --value) == wayland ]]
    [[ $(loginctl show-session "$session" -p Active --value) == yes ]]
    pgrep -u "$uid" -x plasmashell >/dev/null
    grep -Fx VAIO_QA_SESSION_PASS "/home/vaioqa/vaioqa-evidence/session-$n.log"
    echo "VAIO_QA_GRAPHICAL_SESSION=$n"
    sleep 12
    sync
    echo "VAIO_QA_SESSION_POWEROFF=$n"
    systemctl --no-block poweroff
    exit 0
  fi
  sleep 2
done
echo VAIO_QA_GRAPHICAL_SESSION_TIMEOUT
loginctl list-sessions --no-legend || true
systemctl status display-manager.service --no-pager -n 15 || true
journalctl -b -u plasmalogin.service --no-pager -n 40 || true
exit 1
'''
UNIT="""[Unit]
Description=Disposable VAIO installed session observer
After=display-manager.service
ConditionVirtualization=yes
[Service]
Type=oneshot
ExecStart=/usr/local/libexec/vaioqa-observer.sh
TimeoutStartSec=360
[Install]
WantedBy=graphical.target
"""
DESKTOP="""[Desktop Entry]
Type=Application
Name=VAIO CI session probe
Exec=/usr/local/libexec/vaioqa-user.sh
Terminal=false
OnlyShowIn=KDE;
"""
def run(disk,vars_file,bootcmd,evidence):
    disk=P(disk).resolve(strict=True);vars_file=P(vars_file).resolve(strict=True)
    assert disk.name=="target.qcow2" and disk.parent.name.startswith("vaio-install-ci-")
    assert not any("media=cdrom" in a or ".iso" in a.lower() or "-netdev"==a for a in bootcmd)
    assert [bootcmd[i+1] for i,a in enumerate(bootcmd) if a=="-nic"]==["none"]
    out=P(evidence)/"session-fixture";out.mkdir()
    with tempfile.TemporaryDirectory(prefix="vaio-fixture-",dir=disk.parent) as tmp:
        t=P(tmp);clone=t/"fixture.qcow2";nvram=t/"vars.fd";qpath=t/"qmp.sock"
        # Independent overlay; original disk remains untouched during both fixture boots.
        subprocess.run(["qemu-img","create","-f","qcow2","-F","qcow2","-b",str(disk),str(clone)],check=True)
        shutil.copyfile(vars_file,nvram)
        for name,data in (("user.sh",USER_SCRIPT),("observer.sh",OBSERVER),("observer.service",UNIT),("probe.desktop",DESKTOP)):
            (t/name).write_text(data)
        pw=t/"password";pw.write_text(secrets.token_urlsafe(32));pw.chmod(0o600)
        # Only the temporary overlay receives an ordinary account and autologin.
        # Use the existing Plasma Login Manager, never disable security in the ISO.
        config=r"""set -eu; test -f /usr/share/wayland-sessions/plasma.desktop; test -f /usr/lib/systemd/system/plasmalogin.service; ! id vaioqa 2>/dev/null; useradd -m -s /bin/bash vaioqa; mkdir -p /home/vaioqa/.config/autostart /usr/local/libexec /etc/plasmalogin.conf.d; touch /etc/plasma-setup-done; printf '[Autologin]\nUser=vaioqa\nSession=plasma.desktop\nRelogin=false\n' > /etc/plasmalogin.conf.d/99-vaioqa.conf; """
        args=["virt-customize","-a",str(clone),"--no-network","--run-command",config,
            "--password","vaioqa:file:"+str(pw),
            "--upload",str(t/"user.sh")+":/usr/local/libexec/vaioqa-user.sh",
            "--upload",str(t/"observer.sh")+":/usr/local/libexec/vaioqa-observer.sh",
            "--upload",str(t/"observer.service")+":/etc/systemd/system/vaioqa-observer.service",
            "--upload",str(t/"probe.desktop")+":/home/vaioqa/.config/autostart/vaioqa-probe.desktop",
            "--run-command","set -eu; chmod 0755 /usr/local/libexec/vaioqa-user.sh /usr/local/libexec/vaioqa-observer.sh; chown -R vaioqa:vaioqa /home/vaioqa/.config; systemctl enable vaioqa-observer.service"]
        try:
            with (out/"customize.log").open("w") as log:subprocess.run(args,check=True,timeout=480,stdout=log,stderr=subprocess.STDOUT)
        finally:pw.unlink(missing_ok=True)
        base=[]
        for a in bootcmd:
            # virt-customize may schedule SELinux relabel and a reboot. Permit
            # internal reboots within bounded timeout, require actual poweroff marker.
            if a=="-no-reboot":continue
            if a.startswith("unix:") and "qmp.sock" in a:a="unix:"+str(qpath)+",server=on,wait=off"
            a=a.replace(str(disk),str(clone)).replace(str(vars_file),str(nvram))
            base.append(a)
        verdict=[]
        for n in (1,2):
            serial=out/f"boot-{n}.serial.txt";qpath.unlink(missing_ok=True)
            cmd=["file:"+str(serial) if a.startswith("file:") and a.endswith("installed-serial.txt") else a for a in base]
            with (out/f"boot-{n}.qemu.log").open("wb") as log:
                p=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
                captured=False;deadline=time.monotonic()+720;last_screen=0
                try:
                    while p.poll() is None and time.monotonic()<deadline:
                        s=serial.read_text(errors="replace") if serial.exists() else ""
                        if not captured and f"VAIO_QA_GRAPHICAL_SESSION={n}" in s and qpath.exists():
                            probe.qmp(qpath,[("screendump",{"filename":str(out/f"desktop-{n}.ppm")})]);captured=True
                        if not captured and time.monotonic()-last_screen>=20 and qpath.exists():
                            try:probe.qmp(qpath,[("screendump",{"filename":str(out/f"boot-{n}-progress.ppm")})])
                            except (OSError,RuntimeError,ValueError):pass
                            last_screen=time.monotonic()
                        time.sleep(1)
                    lines=serial.read_text(errors="replace").replace("\r","").splitlines() if serial.exists() else []
                    ok=p.poll()==0 and captured and all(x in lines for x in (f"VAIO_QA_GRAPHICAL_SESSION={n}",f"VAIO_QA_SESSION_POWEROFF={n}"))
                    verdict.append({"boot":n,"real_plasma_wayland_session":ok,"clean_exit":p.poll()==0,"screen_captured":captured})
                    if not ok:break
                finally:
                    if p.poll() is None:
                        p.terminate()
                        try:p.wait(10)
                        except subprocess.TimeoutExpired:p.kill();p.wait()
        # Export only bounded test artifacts, never shadow, home or image.
        for n in range(1,len(verdict)+1):
            for file in (f"session-{n}.log",f"local-{n}.json",f"cloud-{n}.json"):
                with (out/file).open("w") as log:
                    subprocess.run(["virt-cat","-a",str(clone),"/home/vaioqa/vaioqa-evidence/"+file],stdout=log,stderr=subprocess.DEVNULL,timeout=180,check=False)
        result={"fixture_only":True,"autologin":True,"plasma_setup_done_seeded":True,"normal_password_login_verified":False,"oobe_user_creation_verified":False,"boots":verdict,"passed":len(verdict)==2 and all(v["real_plasma_wayland_session"] for v in verdict)}
        (out/"result.json").write_text(json.dumps(result,indent=2))
        return result["passed"]

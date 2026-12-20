"""A single interactive sign-in for each boot of a private QEMU clone.
No remote access. No credentials, guest filesystem or raw logs in artifacts.
"""
import importlib.util
import greeter
import image_recovery
import json
import os
import pathlib
import re
import secrets
import shutil
import string
import subprocess
import tempfile
import time

P = pathlib.Path
HERE = P(__file__).resolve().parent


def load(filename):
    spec = importlib.util.spec_from_file_location("lab", HERE.parent / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


runner = load("installer-rc6-session-roundtrip.py")
session = load("installed-session-fixture.py")


def clone_command(original, disk, nvram, work):
    if (not disk.is_file() or disk.name != "target.qcow2" or disk.is_symlink()
            or not disk.parent.name.startswith("vaio-install-ci-")
            or nvram != disk.with_name("vars.fd") or not nvram.is_file()
            or nvram.is_symlink() or work.parent != disk.parent):
        raise ValueError("Fresh lab disk and private EFI variables required")
    # Rebuild a fixed command rather than accepting host-provided device options.
    if original[-6:] != ["-nic", "none", "-device", "qemu-xhci", "-device", "usb-tablet"]:
        raise ValueError("Unexpected networking or devices")
    accel = "kvm" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "tcg"
    return ["qemu-system-x86_64", "-machine", "q35,accel="+accel, "-cpu", "host" if accel == "kvm" else "max",
            "-m", "6144", "-smp", "4", "-vga", "virtio", "-display", "none",
            "-nic", "none", "-monitor", "none", "-serial", "file:"+str(work/"guest.txt"),
            "-qmp", "unix:"+str(work/"qmp.sock")+",server=on,wait=off",
            "-smbios", "type=1,manufacturer=VAIO-CI,product=VAIO-INSTALL-CI",
            "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
            "-drive", "if=pflash,format=raw,file="+str(work/"vars.fd"),
            "-drive", "file="+str(work/"qa.qcow2")+",format=qcow2,if=virtio", "-boot", "c"]


def scripts_for_revision(revision):
    if revision not in ("RC6", "RC7"):
        raise ValueError("Unrecognized candidate revision")
    user_script = session.USER_SCRIPT
    observer = (HERE/"observer.sh").read_text()
    if revision == "RC7":
        pin = (HERE/"payload.sha256").read_text().strip()
        if not re.fullmatch(r"[0-9a-f]{64}", pin):
            raise ValueError("Invalid RC7 payload digest")
        old = "7689c93a08a0fd9d788fab247aac9bc17e5504d4c7982a54e55963e64d980455"
        if (observer.count(old) != 1 or user_script.count("GUI smoke OK: 10 abas") != 1
                or user_script.count("  echo VAIO_QA_SESSION_PASS") != 1):
            raise ValueError("Stale qualification anchors")
        observer = observer.replace(old, pin)
        user_script = user_script.replace("GUI smoke OK: 10 abas", "GUI smoke OK: 11 abas")
        user_script = user_script.replace("  echo VAIO_QA_SESSION_PASS", """  python3 -B /opt/vaio-gaming-kit/maintenance.py backup
  python3 -B /opt/vaio-gaming-kit/maintenance.py list | grep -F 'íntegro'
  echo VAIO_QA_SESSION_PASS""")
    return user_script, observer


def provision(work, disk, nvram, password, revision):
    image = work/"qa.qcow2"
    cmd = ["qemu-img", "create", "-f", "qcow2", "-F", "qcow2", "-b", str(disk), str(image)]
    subprocess.run(cmd, check=True)
    shutil.copyfile(nvram, work/"vars.fd")
    user_script, observer = scripts_for_revision(revision)
    files = {"user.sh": (user_script, "/usr/local/libexec/vaioqa-user.sh"),
             "observer.sh": (observer, "/usr/local/libexec/vaioqa-observer.sh"),
             "observer.service": (session.UNIT.replace("360","480"), "/etc/systemd/system/vaioqa-observer.service"),
             "desktop": (session.DESKTOP, "/home/vaioqa/.config/autostart/vaioqa-probe.desktop")}
    # User creation is a prerequisite of this test, not evidence of OOBE.
    setup = """set -eu
    test -f /usr/lib/systemd/system/plasmalogin.service
    if id vaioqa >/dev/null 2>&1; then exit 1; fi
    useradd -m -c 'VAIO QA' -s /bin/bash vaioqa
    mkdir -p /home/vaioqa/.config/autostart /usr/local/libexec
    touch /etc/plasma-setup-done
    """
    pwd = work/"one-time"
    pwd.write_text(password)
    pwd.chmod(0o600)
    args = ["virt-customize", "-a", str(image), "--no-network", "--run-command", setup,
            "--password", "vaioqa:file:"+str(pwd)]
    for name, (data, path) in files.items():
        (work/name).write_text(data)
        args.extend(["--upload", str(work/name)+":"+path])
    args.extend(["--run-command", """set -eu
        chmod 0755 /usr/local/libexec/vaioqa-user.sh /usr/local/libexec/vaioqa-observer.sh
        chown -R vaioqa:vaioqa /home/vaioqa/.config
        systemctl enable vaioqa-observer.service"""])
    try:
        subprocess.run(args, check=True, timeout=480, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        pwd.unlink(missing_ok=True)


def evidence(log):
    # No raw logs, key events, account databases or post-login screen captures.
    return dict(re.findall(r"^RC7:([A-Z_]+)=([A-Za-z0-9_-]{1,64})$", log.replace("\r",""), re.M))


def verdict(data, n, previous):
    checks = {"SELINUX":"Enforcing", "FIREWALL":"active", "KIT":"ok",
              "GREETER":"present", "READY":"yes", "DESKTOP":str(n), "OFF":str(n)}
    return (all(data.get(k) == v for k, v in checks.items())
            and data.get("SERVICE") in ("plasmalogin", "plasmalogin-password")
            and data.get("ROOT_STATUS") in ("L", "LK")
            and data.get("USER_STATUS") in ("P", "PS")
            and re.fullmatch("[0-9a-f-]{36}", data.get("BOOT","")) is not None
            and previous != data["BOOT"] and "ERROR_LINE" not in data and "TIMEOUT" not in data
            and data.get("PRIVILEGES") == "ordinary")


def login(work, cmd, password, n, prev, output):
    socket = work/"qmp.sock"
    serial = work/"guest.txt"
    screen = work/"before.ppm"
    for path in (serial, socket, screen):
        path.unlink(missing_ok=True)
    def signals():
        return evidence(serial.read_text(errors="ignore")) if serial.exists() else {}
    process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sent = False
    start = time.monotonic()
    try:
        deadline = time.monotonic()+(570 if "q35,accel=kvm" in cmd else 900)
        while process.poll() is None and time.monotonic()<deadline:
            values = signals()
            if "ERROR_LINE" in values or "TIMEOUT" in values or values.get("GREETER") == "missing":
                break
            if not sent and values.get("READY") == "yes":
                if not greeter.visible(runner.probe.qmp,socket,screen):
                    print("No verified login screen. Stopping without typing.")
                    break
                current=signals()
                if (current.get("BOOT")!=values.get("BOOT") or current.get("GREETER")!="present"
                        or any(k in current for k in ("DESKTOP","TIMEOUT","ERROR_LINE","OFF"))):
                    break
                sent = True
                # Local key events only. Never save screen content after this point.
                for char in password+" ":
                    data = "ret" if char==" " else char
                    runner.probe.qmp(socket,[("send-key",{"keys":[{"type":"qcode","data":data}],"hold-time":45})])
                    time.sleep(.13)
            time.sleep(2)
    finally:
        closed = process.poll() == 0
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        values = signals()
        row = {"boot":n, "elapsed_seconds":round(time.monotonic()-start, 2),
               "login_submitted":sent, "clean_exit":closed, "observed":values,
               "passed":sent and closed and verdict(values,n,prev)}
        output.append(row)
        print(json.dumps(row),flush=True)
    return row["passed"]


def installed(disk, nvram, cmd, e, result):
    out = e/"rc7-summary.json"
    revision = result.get("revision")
    if revision not in ("RC6", "RC7"):
        raise ValueError("Missing audited revision")
    report = {"iso":revision, "installation_verified":True, "autologin_configured":False,
              "oobe_user_creation_verified":False, "precreated_test_user":True,
              "hardware_verified":False, "boots":[], "passed":False}
    try:
        with tempfile.TemporaryDirectory(prefix="rc7-",dir=disk.parent) as tmp:
            work = P(tmp)
            boot = clone_command(cmd,disk,nvram,work)
            report["acceleration"] = "kvm" if "q35,accel=kvm" in boot else "tcg"
            print("RC7 VM acceleration:", report["acceleration"], flush=True)
            password = "".join(secrets.choice(string.ascii_lowercase) for _ in range(24))
            provision(work,disk,nvram,password,revision)
            prev = None
            result["disk_only_boot_attempted"]=True
            for n in (1,2):
                if not login(work,boot,password,n,prev,report["boots"]):
                    return 1
                prev = report["boots"][-1]["observed"]["BOOT"]
                if n == 1:
                    report["image_recovery"] = image_recovery.exercise(work)
                else:
                    report["image_recovery"]["restored_boot_verified"] = True
            subprocess.run(["qemu-img","check",str(work/"qa.qcow2")], check=True)
            result["installed_reboot_verified"]=True
            report["passed"] = True
            return 0
    finally:
        out.write_text(json.dumps(report,indent=2)+"\n")
        (e/"result.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    if os.getenv("RUNNER_ENVIRONMENT") != "github-hosted" or os.getenv("GITHUB_ACTIONS") != "true":
        raise SystemExit("Use disposable hosted CI only")
    raise SystemExit(runner.main(installed))

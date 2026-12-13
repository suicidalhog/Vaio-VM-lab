#!/usr/bin/env python3
"""Exercise actual Plasma appearance and restore in a sealed QEMU Live VM.
A single fresh QCOW2 target is attached. Network disabled. Capture evidence for UI automation.
"""
import argparse, importlib.util, json, os, pathlib, shutil, subprocess, tempfile, time
P=pathlib.Path
spec=importlib.util.spec_from_file_location("probe",P(__file__).with_name("qemu-probe.py"))
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--iso",required=True,type=P)
    p.add_argument("--seed",required=True,type=P)
    p.add_argument("--evidence",required=True,type=P)
    a=p.parse_args()
    iso=a.iso.resolve(strict=True);seed=a.seed.resolve(strict=True)
    assert iso.is_file() and seed.is_file() and iso!=seed
    e=a.evidence.resolve();e.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vaio-theme-ci-") as temp:
        work=P(temp);disk=work/"target.qcow2";sock=work/"qmp.sock";vars=work/"vars.fd"
        subprocess.run(["qemu-img","create","-f","qcow2",str(disk),"64G"],check=True)
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd",vars)
        accel="kvm" if os.access("/dev/kvm",os.R_OK|os.W_OK) else "tcg"
        cmd=["qemu-system-x86_64","-machine","q35,accel="+accel,"-cpu","host" if accel=="kvm" else "max",
             "-smp","4","-m","6144","-display","none","-vga","virtio","-serial","file:"+str(e/"serial.txt"),
             "-monitor","none","-qmp","unix:"+str(sock)+",server=on,wait=off","-no-reboot",
             "-smbios","type=1,manufacturer=VAIO-CI,product=VAIO-INSTALL-CI",
             "-drive","if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
             "-drive","if=pflash,format=raw,file="+str(vars),
             "-drive","file="+str(disk)+",format=qcow2,if=virtio",
             "-drive","file="+str(iso)+",format=raw,media=cdrom,readonly=on",
             "-drive","file="+str(seed)+",format=raw,media=cdrom,readonly=on",
             "-boot","once=d","-nic","none"]
        (e/"config.json").write_text(json.dumps({"command":cmd,"target":"fresh 64GiB qcow2","network":"none","test":"desktop theme apply/restore only"},indent=2))
        def q(cmd,args=None):return probe.qmp(sock,[(cmd,args)])[0]
        def keys(*names):
            q("send-key",{"keys":[{"type":"qcode","data":k} for k in names],"hold-time":40})
            time.sleep(.065)
        def type_text(s):
            plain={" ":"spc","/":"slash","-":"minus",".":"dot",";":"semicolon","=":"equal"}
            shifted={'"':"apostrophe","&":"7",":":"semicolon","_":"minus"}
            for ch in s:
                if ch.isascii() and ch.isalnum():
                    keys("shift",ch.lower()) if ch.isupper() else keys(ch)
                elif ch in plain:keys(plain[ch])
                elif ch in shifted:keys("shift",shifted[ch])
                else:raise ValueError("unsupported key "+ch)
        def screen(name):
            q("screendump",{"filename":str(e/(name+".ppm"))})
        def launch(s):
            keys("alt","f2");time.sleep(2);keys("ctrl","a");type_text(s);keys("ret")
        def serial():
            return (e/"serial.txt").read_text(errors="replace").replace("\r","") if (e/"serial.txt").exists() else ""
        def wait_marker(marker,seconds):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                if marker in serial().splitlines():return True
                if proc.poll() is not None:return False
                time.sleep(2)
            return False
        passed=False
        with (e/"qemu.log").open("wb") as log:
            proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
            try:
                # Boot requires desktop readiness; if KRunner is not ready, retry
                # the read-only probe once, not any installer action.
                for _ in range(45):
                    if sock.exists():break
                    time.sleep(1)
                time.sleep(65 if accel=="kvm" else 150)
                screen("01-desktop")
                launch('konsole -e sudo bash -c "mkdir -p /mnt/vaioqa; mount -L VAIOQA /mnt/vaioqa; bash /mnt/vaioqa/probe.sh"')
                if not wait_marker("VAIO_INSTALLER_DISK_PREFLIGHT_PASS",45):
                    screen("02-preflight-retry")
                    launch('konsole -e sudo bash -c "mkdir -p /mnt/vaioqa; mount -L VAIOQA /mnt/vaioqa; bash /mnt/vaioqa/probe.sh"')
                if not wait_marker("VAIO_INSTALLER_DISK_PREFLIGHT_PASS",45):
                    raise RuntimeError("Live disk preflight not observed")
                screen("03-preflight")
                launch("konsole -e bash /mnt/vaioqa/theme.sh")
                if wait_marker("VAIO_THEME_APPLIED",90):screen("04-theme-applied")
                passed=wait_marker("VAIO_THEME_APPLY_RESTORE_PASS",100) and wait_marker("VAIO_THEME_EXIT=0",10)
                screen("05-theme-final")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                result={"theme_apply_restore":passed,"disk_preflight":"VAIO_INSTALLER_DISK_PREFLIGHT_PASS" in serial().splitlines(),"installation_performed":False,"installed_reboot":False}
                (e/"result.json").write_text(json.dumps(result,indent=2))
                print(json.dumps(result,indent=2))
        return 0 if passed else 1

if __name__=="__main__":raise SystemExit(main())

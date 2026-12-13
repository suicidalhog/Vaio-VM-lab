#!/usr/bin/env python3
"""Install into an isolated fresh QCOW2 using accessible Anaconda UI; attempt disk-only reboot.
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
    with tempfile.TemporaryDirectory(prefix="vaio-install-ci-") as temp:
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
        (e/"config.json").write_text(json.dumps({"command":cmd,"target":"fresh 64GiB qcow2","network":"none","test":"isolated guided installation and disk-only reboot"},indent=2))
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
                launch("liveinst")
                time.sleep(25);screen("04-installer")
                launch("konsole -e bash /mnt/vaioqa/drive.sh")
                deadline=time.monotonic()+1450
                seq=0
                while time.monotonic()<deadline and proc.poll() is None:
                    lines=serial().splitlines()
                    if "VAIO_INSTALL_GUI_COMPLETE" in lines:
                        passed=True
                        screen("05-completed")
                        break
                    if any("VAIO_INSTALL_A11Y_FAIL" in x for x in lines):
                        screen("05-a11y-failed")
                        break
                    if seq%6==0:screen("progress-"+str((seq//6)%4))
                    seq+=1
                    time.sleep(5)
                if passed:
                    q("system_powerdown")
                    proc.wait(timeout=120)
                    if proc.returncode!=0:raise RuntimeError("Guest did not shut down cleanly")

            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                result={"disk_preflight":"VAIO_INSTALLER_DISK_PREFLIGHT_PASS" in serial().splitlines(),"installer_review":"VAIO_INSTALL_REVIEW_PASS" in serial().splitlines(),"installation_performed":passed,"installed_disk_verified":False,"disk_only_boot_attempted":False,"installed_reboot_verified":False}
                (e/"result.json").write_text(json.dumps(result,indent=2))
                print(json.dumps(result,indent=2))
        if not passed:return 1
        subprocess.run(["qemu-img","check",str(disk)],check=True,stdout=(e/"qcow2-check.txt").open("w"))
        # Read-only inspection of the installed image, no writes/mounts on host.
        env={**os.environ,"LIBGUESTFS_BACKEND":"direct"}
        for guestpath,filename in [("/etc/os-release","installed-os-release.txt"),("/opt/vaio-gaming-kit/PAYLOAD.sha256","installed-payload-manifest.txt"),("/etc/fstab","installed-fstab.txt")]:
            with (e/filename).open("w") as out:
                subprocess.run(["virt-cat","-a",str(disk),guestpath],check=True,timeout=180,stdout=out,env=env)
        assert "VERSION_ID=45" in (e/"installed-os-release.txt").read_text()
        assert "dashboard.py" in (e/"installed-payload-manifest.txt").read_text()
        result["installed_disk_verified"]=True
        # Boot same virtual disk and NVRAM, WITHOUT either installation medium.
        bootcmd=[];skip=False
        for arg in cmd:
            if skip:skip=False;continue
            if arg=="-boot":skip=True;continue
            if "media=cdrom" in arg:
                assert bootcmd.pop()=="-drive"
                continue
            bootcmd.append(arg.replace("file:"+str(e/"serial.txt"),"file:"+str(e/"installed-serial.txt")))
        bootcmd+=["-boot","c"]
        assert not any("media=cdrom" in x or str(iso) in x or str(seed) in x for x in bootcmd)
        (e/"disk-only-command.json").write_text(json.dumps(bootcmd,indent=2))
        sock.unlink(missing_ok=True)
        with (e/"installed-qemu.log").open("wb") as log:
            proc=subprocess.Popen(bootcmd,stdout=log,stderr=subprocess.STDOUT)
            try:
                time.sleep(90 if accel=="kvm" else 180)
                if proc.poll() is not None:raise RuntimeError("Disk-only guest exited early")
                screen("06-installed-disk-only")
                result["disk_only_boot_attempted"]=True
                # Screenshot must be reviewed; never infer login/boot approval
                # solely from the fact that QEMU remains running.
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                (e/"result.json").write_text(json.dumps(result,indent=2))
                print(json.dumps(result,indent=2))
        return 0 if result["installed_disk_verified"] and result["disk_only_boot_attempted"] else 1

if __name__=="__main__":raise SystemExit(main())

#!/usr/bin/env python3
"""Install into an isolated fresh QCOW2 using accessible Anaconda UI; attempt disk-only reboot.
One fresh QCOW2; restricted host-loopback networking only during Live install.
"""
import argparse, importlib.util, hashlib, json, os, pathlib, shutil, subprocess, tempfile, time, sys, socket
P=pathlib.Path
spec=importlib.util.spec_from_file_location("probe",P(__file__).with_name("qemu-probe.py"))
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)

def main(installed_probe=None):
    """Allow a stricter, isolated installed-system test to reuse the RC6 installer."""
    if not __debug__:
        raise RuntimeError("Installer safety checks require assertions")
    p=argparse.ArgumentParser()
    p.add_argument("--iso",required=True,type=P)
    p.add_argument("--seed",required=True,type=P)
    p.add_argument("--evidence",required=True,type=P)
    p.add_argument("--revision",choices=["RC4","RC5","RC6","RC7"],default="RC4")
    p.add_argument("--language-reference",type=P)
    p.add_argument("--focus-reference",type=P)
    p.add_argument("--keyboard-reference",required=installed_probe is None,type=P)
    p.add_argument("--theme-reference",required=installed_probe is None,type=P)
    a=p.parse_args()
    iso=a.iso.resolve(strict=True);seed=a.seed.resolve(strict=True)
    assert iso.is_file() and seed.is_file() and iso!=seed
    e=a.evidence.resolve();e.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vaio-install-ci-") as temp:
        work=P(temp);disk=work/"target.qcow2";sock=work/"qmp.sock";vars=work/"vars.fd";control=work/"shutdown.sock"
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
             "-boot","once=d","-netdev","user,id=qa,restrict=on,hostfwd=tcp:127.0.0.1:18780-10.0.2.15:18080","-device","virtio-net-pci,netdev=qa",
             "-chardev","socket,id=vaioctl,path="+str(control)+",server=on,wait=off","-device","isa-serial,chardev=vaioctl,index=1"]
        (e/"config.json").write_text(json.dumps({"command":cmd,"target":"fresh 64GiB qcow2","network":"restricted QEMU slirp; loopback host relay only","test":"isolated guided installation and disk-only reboot"},indent=2))
        # Software emulation has much higher boot/input latency. Scope the
        # extended budget to the isolated installed-system qualification.
        slow_live = installed_probe is not None and accel == "tcg"
        def q(cmd,args=None):return probe.qmp(sock,[(cmd,args)])[0]
        def keys(*names):
            q("send-key",{"keys":[{"type":"qcode","data":k} for k in names],"hold-time":40})
            time.sleep(.15 if slow_live else .065)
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
            keys("alt","f2");time.sleep(8 if slow_live else 2);keys("ctrl","a");type_text(s);keys("ret")
        def serial():
            return (e/"serial.txt").read_text(errors="replace").replace("\r","") if (e/"serial.txt").exists() else ""
        def wait_marker(marker,seconds):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                if marker in serial().splitlines():return True
                if proc.poll() is not None:return False
                time.sleep(2)
            return False
        ctl=None
        passed=False
        clean_guest_shutdown=False
        qemu_closed_for_diagnostic=False
        with (e/"qemu.log").open("wb") as log:
            proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
            try:
                # Boot requires desktop readiness; if KRunner is not ready, retry
                # the read-only probe once, not any installer action.
                for _ in range(45):
                    if sock.exists():break
                    time.sleep(1)
                time.sleep(420 if slow_live else (65 if accel=="kvm" else 150))
                screen("01-desktop")
                launch('konsole -e sudo bash -c "mkdir -p /mnt/vaioqa; mount -L VAIOQA /mnt/vaioqa; bash /mnt/vaioqa/probe.sh"')
                if not wait_marker("VAIO_INSTALLER_DISK_PREFLIGHT_PASS",120 if slow_live else 45):
                    screen("02-preflight-retry")
                    launch('konsole -e sudo bash -c "mkdir -p /mnt/vaioqa; mount -L VAIOQA /mnt/vaioqa; bash /mnt/vaioqa/probe.sh"')
                if not wait_marker("VAIO_INSTALLER_DISK_PREFLIGHT_PASS",120 if slow_live else 45):
                    raise RuntimeError("Live disk preflight not observed")
                screen("03-preflight")
                if not wait_marker("VAIO_CI_SHUTDOWN_CHANNEL_READY",60):
                    screen("03-serial-not-ready")
                    raise RuntimeError("Serial service did not initialize during preflight")
                ctl=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
                ctl.settimeout(10)
                ctl.connect(str(control))
                ctl.sendall(b"VAIO_CI_PING\n")
                if not wait_marker("VAIO_CI_SERIAL_PING_ACK",45):raise RuntimeError("Serial roundtrip handshake failed before installation")
                # The guarded seed service launches liveinst after the serial ping.
                # No keyboard input during installer startup.
                if not wait_marker("VAIO_CI_INSTALLER_LAUNCH_REQUESTED",75):
                    screen("04-launch-not-requested")
                    raise RuntimeError("Session service did not request installer launch")
                if not wait_marker("VAIO_CI_INSTALLER_LAUNCH_BACKEND_READY",250):
                    screen("04-backend-failed")
                    raise RuntimeError("Backend readiness not observed")
                screen("04-installer")
                if not wait_marker("VAIO_RESTRICTED_WEBUI_PROXY_READY",90):
                    screen("05-proxy-failed")
                    raise RuntimeError("Restricted installer relay not ready")
                browser_dir=e/"webui"
                browser_dir.mkdir(exist_ok=True)
                with (e/"browser.log").open("w") as out:
                    ret=subprocess.run([sys.executable,str(P(__file__).with_name("installer-webui-drive.py")),str(browser_dir)],stdout=out,stderr=subprocess.STDOUT,timeout=2050)
                passed=ret.returncode==0 and (browser_dir/"installer-success.json").is_file()
                if proc.poll() is None:
                    screen("05-after-browser")
                if passed:
                    # A successful native reboot may already have closed QEMU.
                    # Otherwise issue a single fixed command over the dedicated
                    # local serial port, never depend on desktop focus.
                    time.sleep(5)
                    if proc.poll() is None:
                        ctl.sendall(b"VAIO_CI_SYNC_POWEROFF\n")
                        wait_marker("VAIO_CI_SYNC_POWEROFF_REQUESTED",60)
                    try:
                        proc.wait(timeout=150)
                    except subprocess.TimeoutExpired:
                        screen("05-shutdown-timeout")
                        q("quit");proc.wait(timeout=60)
                        qemu_closed_for_diagnostic=True
                    if proc.returncode!=0:raise RuntimeError("QEMU process did not close normally")
                    clean_guest_shutdown=not qemu_closed_for_diagnostic

            finally:
                if ctl is not None:ctl.close()
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                result={"disk_preflight":"VAIO_INSTALLER_DISK_PREFLIGHT_PASS" in serial().splitlines(),"installer_review":(e/"webui/review-verified.json").is_file(),"installation_performed":passed,"guest_shutdown_verified":clean_guest_shutdown,"serial_handshake_verified":"VAIO_CI_SERIAL_PING_ACK" in serial().splitlines(),"serial_poweroff_requested":"VAIO_CI_SYNC_POWEROFF_REQUESTED" in serial().splitlines(),"qemu_closed_for_diagnostic":qemu_closed_for_diagnostic,"installed_disk_verified":False,"disk_only_boot_attempted":False,"installed_reboot_verified":False}
                (e/"result.json").write_text(json.dumps(result,indent=2))
                print(json.dumps(result,indent=2))
        if not passed:return 1
        subprocess.run(["qemu-img","check",str(disk)],check=True,stdout=(e/"qcow2-check.txt").open("w"))
        # Read-only inspection of the installed image, no writes/mounts on host.
        env={**os.environ,"LIBGUESTFS_BACKEND":"direct"}
        for guestpath,filename in [("/etc/os-release","installed-os-release.txt"),("/opt/vaio-gaming-kit/PAYLOAD.sha256","installed-payload-manifest.txt"),("/etc/fstab","installed-fstab.txt")]:
            with (e/filename).open("w") as out:
                subprocess.run(["virt-cat","-a",str(disk),guestpath],check=True,timeout=180,stdout=out,env=env)
        assert any(line in {"VERSION_ID=45",'VERSION_ID="45"'} for line in (e/"installed-os-release.txt").read_text().splitlines())
        assert "dashboard.py" in (e/"installed-payload-manifest.txt").read_text()
        subprocess.run([sys.executable,str(P(__file__).with_name("installed-image-audit.py")),str(disk),str(e/"installed-audit"),"--revision",a.revision],check=True,timeout=1200)
        result["installed_disk_verified"]=True
        (e/"result.json").write_text(json.dumps(result,indent=2))
        # Boot same virtual disk and NVRAM, WITHOUT either installation medium.
        bootcmd=[];skip=False
        for arg in cmd:
            if skip:skip=False;continue
            if arg in {"-boot","-netdev","-chardev"}:skip=True;continue
            if arg in {"virtio-net-pci,netdev=qa","isa-serial,chardev=vaioctl,index=1"}:
                assert bootcmd.pop()=="-device"
                continue
            if "media=cdrom" in arg:
                assert bootcmd.pop()=="-drive"
                continue
            bootcmd.append(arg.replace("file:"+str(e/"serial.txt"),"file:"+str(e/"installed-serial.txt")))
        bootcmd+=["-boot","c","-nic","none","-device","qemu-xhci","-device","usb-tablet"]
        assert not any("media=cdrom" in x or str(iso) in x or str(seed) in x for x in bootcmd)
        (e/"disk-only-command.json").write_text(json.dumps(bootcmd,indent=2))
        if installed_probe is not None:
            if (a.revision not in {"RC6","RC7"} or not all(result[key] for key in (
                    "disk_preflight","serial_handshake_verified","installer_review",
                    "installation_performed","guest_shutdown_verified","installed_disk_verified"))):
                raise RuntimeError("Cannot start installed probe without clean RC6/RC7 installation")
            result["revision"]=a.revision
            return installed_probe(disk,vars,bootcmd,e,result)
        fs=importlib.util.spec_from_file_location("fixture",P(__file__).with_name("installed-session-fixture.py"))
        fixture=importlib.util.module_from_spec(fs);fs.loader.exec_module(fixture)
        try:
            result["installed_autologin_fixture_passed"]=fixture.run(disk,vars,bootcmd,e)
        except Exception as exc:
            result["installed_autologin_fixture_passed"]=False
            (e/"fixture-error.txt").write_text(str(exc))
        (e/"result.json").write_text(json.dumps(result,indent=2))
        sock.unlink(missing_ok=True)
        with (e/"installed-qemu.log").open("wb") as log:
            proc=subprocess.Popen(bootcmd,stdout=log,stderr=subprocess.STDOUT)
            try:
                time.sleep(90 if accel=="kvm" else 180)
                if proc.poll() is not None:raise RuntimeError("Disk-only guest exited early")
                screen("06-installed-disk-only")
                result["disk_only_boot_attempted"]=True
                # In RC5, capture one keyboard navigation attempt on first-run UI.
                # No account creation, authentication, or success inferred.
                if a.revision in {"RC5","RC6"}:
                    keys("ret")
                    time.sleep(8)
                    screen("07-first-run-next")
                    # Capture focus progression on known language page; no further
                    # selection or login is certified from keyboard input alone.
                    keys("tab");time.sleep(1);screen("08-first-run-tab-1")
                    keys("tab");time.sleep(1);screen("09-first-run-tab-2")
                    if a.language_reference and a.focus_reference:
                        # Two tabs selected Next in the reviewed RC5 recording.
                        # Require both the initial screen and the focused screen
                        # to match the known language page before sending Enter.
                        check=[sys.executable,str(P(__file__).with_name("first-run-screen.py"))]
                        guard=[]
                        for name in ("07-first-run-next","09-first-run-tab-2"):
                            focused=name=="09-first-run-tab-2"
                            ref=a.focus_reference if focused else a.language_reference
                            r=subprocess.run(check+[str(e/(name+".ppm")),"--reference",str(ref)]+(["--focused"] if focused else []),capture_output=True,text=True)
                            guard.append({"capture":name,"exit":r.returncode,"output":r.stdout})
                        (e/"language-guard.json").write_text(json.dumps(guard,indent=2))
                        if all(x["exit"]==0 for x in guard):
                            keys("ret");time.sleep(8);screen("10-after-language-next")
                            result["language_navigation_attempted"]=True
                            ref=a.keyboard_reference.read_bytes()
                            candidate=(e/"10-after-language-next.ppm").read_bytes()
                            header=b"P6\n1280 800\n255\n"
                            assert hashlib.sha256(ref).hexdigest()=="7fdf8584981473e9e44157e5eff1ce2ef7c9eff15529ba5abbe914a0f4db06ac"
                            good=len(candidate)==len(ref) and candidate.startswith(header)
                            errors=[]
                            if good:
                                for x,y,x2,y2 in [(530,140,750,175),(490,190,790,218),(803,635,866,655),(654,280,830,302)]:
                                    total=count=0
                                    for row in range(y,y2):
                                        i=len(header)+(row*1280+x)*3;j=len(header)+(row*1280+x2)*3
                                        total+=sum(abs(m-n) for m,n in zip(candidate[i:j],ref[i:j]));count+=j-i
                                    errors.append(round(total/count,3))
                            good=good and len(errors)==4 and all(x<=6 for x in errors)
                            (e/"keyboard-guard.json").write_text(json.dumps({"matched":good,"errors":errors}))
                            result["keyboard_navigation_attempted"]=False
                            if good:
                                q("input-send-event",{"events":[{"type":"abs","data":{"axis":"x","value":round(835/1279*32767)}},{"type":"abs","data":{"axis":"y","value":round(645/799*32767)}}]})
                                time.sleep(.4)
                                q("input-send-event",{"events":[{"type":"btn","data":{"button":"left","down":True}}]})
                                time.sleep(.15)
                                q("input-send-event",{"events":[{"type":"btn","data":{"button":"left","down":False}}]})
                                time.sleep(8);screen("11-after-keyboard-next")
                                result["keyboard_navigation_attempted"]=True
                                # Both earlier RC6 runs produced byte-identical theme screens.
                                theme=a.theme_reference.read_bytes()
                                expected="58a86f1615c7385dab7d1cf466ee2de8e838139b73fea7076080eb15e0ba8a73"
                                assert hashlib.sha256(theme).hexdigest()==expected
                                actual=(e/"11-after-keyboard-next.ppm").read_bytes()
                                matched=hashlib.sha256(actual).hexdigest()==expected
                                result["theme_screen_verified"]=matched
                                if matched:
                                    # The focused Next button is verified; leave default theme.
                                    keys("ret");time.sleep(8);screen("12-after-theme-next")
                                    result["theme_navigation_attempted"]=True
                                else:result["theme_navigation_attempted"]=False
                        else:result["language_navigation_attempted"]=False
                    else:
                        keys("tab");time.sleep(1);screen("10-first-run-tab-3")
                # Screenshot must be reviewed; never infer login/boot approval
                # solely from the fact that QEMU remains running.
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                (e/"result.json").write_text(json.dumps(result,indent=2))
                print(json.dumps(result,indent=2))
        # A diagnostic boot after a non-clean guest close cannot pass the full gate.
        return 0 if result["guest_shutdown_verified"] and result["installed_disk_verified"] and result["disk_only_boot_attempted"] and result.get("installed_autologin_fixture_passed") and result.get("keyboard_navigation_attempted") else 1

if __name__=="__main__":raise SystemExit(main())

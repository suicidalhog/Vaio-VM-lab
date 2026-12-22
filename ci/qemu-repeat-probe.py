#!/usr/bin/env python3
"""Bounded QEMU Live probe with serial log and QMP screen capture.
Only attaches a read-only ISO and private copy of OVMF variables, never a disk.
Direct kernel mode is diagnostics only; it cannot certify UEFI boot.
"""
import argparse, json, os, pathlib, shutil, socket, subprocess, tempfile, time

def qmp(sockpath, commands):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(3)
        sock.connect(str(sockpath))
        with sock.makefile("rwb") as stream:
            def recv():
                while True:
                    line = stream.readline()
                    if not line:
                        raise RuntimeError("QMP disconnected")
                    item = json.loads(line)
                    if "event" not in item:
                        return item
            recv()
            def send(command, args=None):
                obj = {"execute": command}
                if args is not None:
                    obj["arguments"] = args
                stream.write((json.dumps(obj)+"\n").encode())
                stream.flush()
                response = recv()
                if "error" in response:
                    raise RuntimeError(str(response["error"]))
                return response.get("return")
            send("qmp_capabilities")
            return [send(cmd,args) for cmd,args in commands]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--iso",required=True,type=pathlib.Path)
    p.add_argument("--evidence",required=True,type=pathlib.Path)
    p.add_argument("--timeout",type=int,default=600)
    p.add_argument("--kernel",type=pathlib.Path)
    p.add_argument("--initrd",type=pathlib.Path)
    p.add_argument("--firmware",type=pathlib.Path,default=pathlib.Path("/usr/share/OVMF/OVMF_CODE_4M.fd"))
    p.add_argument("--vars",type=pathlib.Path,default=pathlib.Path("/usr/share/OVMF/OVMF_VARS_4M.fd"))
    p.add_argument("--secure",action="store_true")
    p.add_argument("--ram",type=int,choices=[4096,6144,8192],default=6144)
    p.add_argument("--vcpus",type=int,choices=[2,4,8],default=4)
    p.add_argument("--usb",action="store_true",help="Expose exact ISO as a read-only USB drive")
    a=p.parse_args()
    if a.usb and a.kernel:
        p.error("USB validation requires a native firmware boot")
    if not 30<=a.timeout<=1200 or bool(a.kernel)!=bool(a.initrd) or (a.secure and a.kernel):
        p.error("invalid probe options")
    e=a.evidence.resolve();e.mkdir(parents=True,exist_ok=True)
    iso=a.iso.resolve(strict=True)
    if not iso.is_file():p.error("regular ISO required")
    accel="kvm" if os.access("/dev/kvm",os.R_OK|os.W_OK) else "tcg"
    cpu="host" if accel=="kvm" else "max"
    mode="direct-kernel" if a.kernel else "native-uefi"
    serial=e/"serial.txt"
    vars_copy=e/"guest-vars.fd"
    shutil.copyfile(a.vars,vars_copy)
    with tempfile.TemporaryDirectory(prefix="vaio-qmp-") as tmp:
        qpath=pathlib.Path(tmp)/"qmp.sock"
        cmd=["qemu-system-x86_64","-machine","q35,accel="+accel+(",smm=on" if a.secure else ""),"-cpu",cpu,"-smp",str(a.vcpus),"-m",str(a.ram),"-display","none","-vga","virtio","-serial","file:"+str(serial),"-monitor","none","-qmp","unix:"+str(qpath)+",server=on,wait=off","-no-reboot","-smbios","type=1,manufacturer=VAIO-CI,product=VAIO-LIVE-CI","-drive","if=pflash,format=raw,readonly=on,file="+str(a.firmware),"-drive","if=pflash,format=raw,file="+str(vars_copy),"-drive","file="+str(iso)+",format=raw,media=cdrom,readonly=on","-boot","d","-nic","none"]
        if a.usb:
            pos = cmd.index("file="+str(iso)+",format=raw,media=cdrom,readonly=on")
            assert cmd[pos-1]=="-drive" and cmd[pos+1:pos+3]==["-boot","d"]
            cmd[pos:pos+3]=["file="+str(iso)+",format=raw,if=none,readonly=on,id=stick",
                            "-device","qemu-xhci,id=xhci","-device","usb-storage,drive=stick,bus=xhci.0,bootindex=1,removable=on"]
        if a.secure:
            cmd+=["-global","driver=cfi.pflash01,property=secure,value=on"]
        if a.kernel:
            cmd+=["-kernel",str(a.kernel.resolve(strict=True)),"-initrd",str(a.initrd.resolve(strict=True)),"-append","root=live:CDLABEL=Fedora_Linux rd.live.image ro console=tty0 console=ttyS0,115200n8 rd.debug"]
        (e/"config.json").write_text(json.dumps({"media":"usb" if a.usb else "cdrom","mode":mode,"secure_configuration":a.secure,"accelerator":accel,"cpu":cpu,"vcpus":a.vcpus,"ram_mib":a.ram,"command":cmd},indent=2))
        start=time.monotonic();last_capture=0;counter=0
        with (e/"qemu.log").open("wb") as log:
            proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
            try:
                while proc.poll() is None and time.monotonic()-start<a.timeout:
                    elapsed=time.monotonic()-start
                    if elapsed-last_capture>=20 and qpath.exists():
                        try:
                            status, _=qmp(qpath,[("query-status",None),("screendump",{"filename":str(e/("screen-%d.ppm"%(counter%2)))})])
                            with (e/"qmp-status.jsonl").open("a") as out:out.write(json.dumps({"seconds":round(elapsed,1),"status":status})+"\n")
                            counter+=1
                        except (OSError,ValueError,RuntimeError) as exc:
                            with (e/"qmp-errors.txt").open("a") as out:out.write(str(exc)+"\n")
                        last_capture=elapsed
                    time.sleep(2)
                timedout=proc.poll() is None
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
        raw=serial.read_bytes().decode(errors="replace") if serial.exists() else ""
        lines=raw.replace("\r","").splitlines()
        result={"media":"usb" if a.usb else "cdrom","mode":mode,"elapsed_seconds":round(time.monotonic()-start,1),"timed_out":timedout,"qemu_exit":proc.returncode,"early_userspace":"VAIO_LIVE_USERSPACE_REACHED" in lines,"gui_tests_passed":"VAIO_LIVE_TESTS_PASSED" in lines,"guest_exit_zero":"VAIO_LIVE_TEST_EXIT=0" in lines,"uefi_guest":"VAIO_BOOT_FIRMWARE=UEFI" in lines,"secureboot_enforced":"VAIO_SECUREBOOT_VALUE=1" in lines}
        result["passed"]=not timedout and proc.returncode==0 and result["early_userspace"] and result["gui_tests_passed"] and result["guest_exit_zero"] and (mode!="native-uefi" or result["uefi_guest"]) and (not a.secure or result["secureboot_enforced"])
        (e/"result.json").write_text(json.dumps(result,indent=2))
        print(json.dumps(result,indent=2),flush=True)
        vars_copy.unlink(missing_ok=True)
        return 0 if result["passed"] else 1

if __name__=="__main__":
    raise SystemExit(main())

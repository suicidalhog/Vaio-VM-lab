#!/usr/bin/env python3
"""Read-only, opt-in physical QA. No sudo, serial numbers, account data or journal."""
import argparse, csv, json, os, platform, re, shutil, subprocess, tempfile, time, zipfile
from pathlib import Path

def run(args):
    if not shutil.which(args[0]):
        return {"available":False,"exit":None,"output":""}
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                         errors="replace",timeout=15,env={**os.environ,"LC_ALL":"C"})
        return {"available":True,"exit":p.returncode,"output":p.stdout[:60000]}
    except (OSError,subprocess.TimeoutExpired) as e:
        return {"available":True,"exit":None,"output":type(e).__name__}

def read(path):
    try:return Path(path).read_text().strip()
    except OSError:return None

PACKAGES=["gamescope","mangohud","goverlay","gamemode","mesa-vulkan-drivers.x86_64",
          "mesa-vulkan-drivers.i686","mesa-dri-drivers.i686","steam","python3-tkinter",
          "qt6-qtbase","qt6-qtdeclarative","vulkan-tools","lm_sensors","mokutil"]
STEPS=["boot_live","wifi","audio","display","keyboard_touchpad","sleep_resume",
       "installer_opens","install_spare_disk","reboot_without_usb","kde_login",
       "control_center","theme_apply_restore","steam_login","proton_game",
       "gamescope","lsfg","mangohud_qualified","poe1","poe2","cloud_optional"]

def collect():
    cpu=run(["lscpu","-J"])
    # Keep an explicit allowlist, never host name, serial, UUID or network addresses.
    info={}
    try:
        for item in json.loads(cpu["output"])["lscpu"]:
            k=item["field"].rstrip(":")
            if k in {"Architecture","CPU(s)","Model name","Thread(s) per core","Core(s) per socket","Socket(s)","CPU max MHz","CPU min MHz"}:
                info[k]=item["data"]
    except (ValueError,KeyError,TypeError):pass
    root=run(["findmnt","-n","-o","FSTYPE","/"])
    mem={}
    for line in (read("/proc/meminfo") or "").splitlines():
        k,_,v=line.partition(":")
        if k in {"MemTotal","MemAvailable","SwapTotal","SwapFree"}:mem[k]=v.strip()
    pci=run(["lspci","-nn"])
    # Only display controllers.
    gpu=[x for x in pci["output"].splitlines() if re.search(r"VGA compatible controller|3D controller|Display controller",x,re.I)]
    secure=None
    for p in Path("/sys/firmware/efi/efivars").glob("SecureBoot-*"):
        try:
            b=p.read_bytes()
            if len(b)==5 and b[4] in (0,1):secure=bool(b[4])
        except OSError:pass
    os_release={}
    for line in (read("/etc/os-release") or "").splitlines():
        k,_,v=line.partition("=")
        if k in {"ID","VERSION_ID","PRETTY_NAME"}:os_release[k]=v.strip('"')
    payload=Path("/opt/vaio-gaming-kit")
    integrity={"available":False}
    if (payload/"PAYLOAD.sha256").is_file():
        import hashlib
        count=0; bad=[]
        for line in (payload/"PAYLOAD.sha256").read_text().splitlines():
            digest,sep,name=line.partition("  ")
            if not sep or not re.fullmatch(r"[0-9a-f]{64}",digest) or not re.fullmatch(r"[A-Za-z0-9_.-]+",name) or name in {".",".."}:
                bad.append("invalid manifest entry");continue
            p=payload/name
            if p.is_symlink() or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:bad.append(name)
            count+=1
        integrity={"available":True,"count":count,"bad":bad,"passed":count>0 and not bad}
    # Vulkan summary can include UUIDs; only retain selected fields, no UUIDs.
    vk=run(["vulkaninfo","--summary"])
    vk_lines=[x.strip() for x in vk["output"].splitlines() if re.match(r"\s*(deviceName|deviceType|apiVersion|driverVersion|driverName|driverInfo|Vulkan Instance Version)\b",x)]
    return {"schema":1,"kernel":platform.release(),"os":os_release,"cpu":info,"gpu":gpu,
        "memory":mem,"root_fstype":root["output"].strip(),"uefi":Path("/sys/firmware/efi").is_dir(),
        "secure_boot":secure,"desktop":os.environ.get("XDG_CURRENT_DESKTOP",""),
        "session_type":os.environ.get("XDG_SESSION_TYPE",""),"virtualization":run(["systemd-detect-virt"]),
        "packages":run(["rpm","-q",*PACKAGES]),"vulkan":{"exit":vk["exit"],"selected_fields":vk_lines},
        "payload":integrity,"not_a_benchmark":True}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--phase",choices=["live","installed","existing-linux"],required=True)
    a=p.parse_args()
    if a.output.exists():p.error("output already exists")
    a.output.mkdir(mode=0o700,parents=False)
    report=collect(); report["declared_phase"]=a.phase
    (a.output/"diagnostic.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    with (a.output/"checklist.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["test","result_PASS_FAIL_SKIP","notes"])
        w.writerows((s,"","") for s in STEPS)
    (a.output/"LEIA-ME.txt").write_text("Preencha o checklist manualmente. Nenhum teste manual foi aprovado automaticamente.\nRevise os arquivos antes de enviar. Nao inclua credenciais, URLs pessoais, logs de conta ou identificadores.\nCompacte a pasta somente depois de preencher o checklist.\n")
    print(a.output)
if __name__=="__main__":main()

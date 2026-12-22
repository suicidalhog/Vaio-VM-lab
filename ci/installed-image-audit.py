#!/usr/bin/env python3
"""Read-only audit of the fresh CI QCOW2 after Anaconda installation.

Never run against a physical disk or an image with a backing file. This checks
installation contents, not actual native boot or KDE login.
"""
import argparse,hashlib,json,os,pathlib,re,subprocess,tempfile
P=pathlib.Path
EXPECTED={"dashboard.py","dashboard_core.py","setup.sh","system.sh","launch.sh",
          "hud-qualify.sh","physical-qa.py","cloud-benchmark.py","RC4-NOTICE.md",
          "verify-installed.sh","install-files.txt"}

RC5_EXTRA={"RESOURCE-LAB.md","resource-lab.py","telemetry_policy.py","visual-lite.py"}

RC6_EXTRA={"GAMING-READINESS.md","gaming-readiness.py"}

RC7_EXTRA={"maintenance.py","recovery.py","MANUTENCAO.md"}
RC7_PIN=P(__file__).resolve().parent/"rc7/payload.sha256"

def verify_payload(root,revision="RC4"):
    root=P(root)
    manifest=root/"PAYLOAD.sha256"
    if not manifest.is_file() or manifest.is_symlink():
        raise ValueError("Missing regular payload manifest")
    files={}
    for line in manifest.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64}) [ *]([A-Za-z0-9][A-Za-z0-9_.-]*)",line)
        if not m:raise ValueError("Invalid manifest entry: "+line[:100])
        digest,name=m.groups()
        if name in files:raise ValueError("Duplicate manifest entry: "+name)
        path=root/name
        if path.is_symlink() or not path.is_file():raise ValueError("Missing or unsafe payload: "+name)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError("Hash mismatch: "+name)
        files[name]=digest
    expected = set(EXPECTED)
    if revision in ("RC5","RC6","RC7"):
        expected.update(RC5_EXTRA)
    if revision in ("RC6","RC7"):
        expected.update(RC6_EXTRA)
    if revision == "RC7":
        expected.update(RC7_EXTRA)
    count={"RC4":35,"RC5":39,"RC6":41,"RC7":44}[revision]
    if not expected.issubset(files) or len(files)!=count:
        raise ValueError("Incomplete or unexpected "+revision+" manifest")
    actual={p.name for p in root.iterdir() if p.name!="PAYLOAD.sha256"}
    if actual!=set(files):raise ValueError("Untracked payload entries: "+str(sorted(actual-set(files))))
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    if revision == "RC7" and digest != RC7_PIN.read_text().strip():
        raise ValueError("Not the reviewed RC7 payload")
    return {"checked_files":len(files),"manifest_sha256":digest}

def audit(disk,out,revision="RC4"):
    disk=P(disk).resolve(strict=True);out=P(out)
    if not disk.is_file() or disk.suffix!=".qcow2" or disk.name!="target.qcow2" or not disk.parent.name.startswith("vaio-install-ci-"):
        raise ValueError("Only the harness-created target.qcow2 is accepted")
    out.mkdir(parents=True,exist_ok=True)
    env={**os.environ,"LIBGUESTFS_BACKEND":"direct"}
    def run(*args):
        return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=240,env=env)
    info=json.loads(run("qemu-img","info","--output=json",str(disk)))
    if info.get("format")!="qcow2" or info.get("virtual-size")!=64*1024**3 or info.get("backing-filename") or info.get("full-backing-filename"):
        raise ValueError("Unexpected disk format, size or backing file")
    listing=run("virt-filesystems","-a",str(disk),"--all","--long","--uuid","-h")
    (out/"filesystems.txt").write_text(listing)
    os_release=run("virt-cat","-a",str(disk),"/etc/os-release")
    (out/"os-release.txt").write_text(os_release)
    if not re.search(r"(?m)^VERSION_ID=\"?45\"?$",os_release) or not re.search(r"(?m)^ID=\"?fedora\"?$",os_release):
        raise ValueError("Unexpected installed OS")
    # guestfish --ro: no host mount or modification of installed filesystem.
    with tempfile.TemporaryDirectory(prefix="vaio-payload-audit-") as tmp:
        run("guestfish","--ro","-a",str(disk),"-i","copy-out","/opt/vaio-gaming-kit",tmp)
        payload=verify_payload(P(tmp)/"vaio-gaming-kit",revision)
    if revision == "RC7":
        if run("virt-cat","-a",str(disk),"/usr/share/vaio-rc7/payload.sha256").strip() != payload["manifest_sha256"]:
            raise ValueError("Missing or invalid installed digest")
        accounts=run("virt-cat","-a",str(disk),"/etc/passwd").splitlines()
        if any(line.split(":",1)[0] in {"liveuser","vaioqa","vaiotest"} for line in accounts):
            raise ValueError("Unexpected live or QA account")
    efi=run("virt-ls","-a",str(disk),"-R","/boot/efi/EFI")
    (out/"efi-files.txt").write_text(efi)
    efi_lower=efi.lower()
    if not any(x in efi_lower for x in ["fedora/shimx64.efi","fedora/grubx64.efi"]):
        raise ValueError("Fedora EFI loader not found")
    bls=run("virt-ls","-a",str(disk),"/boot/loader/entries")
    (out/"boot-entries.txt").write_text(bls)
    if not any(x.endswith(".conf") for x in bls.splitlines()):
        raise ValueError("No installed BLS boot entry")
    result={"passed":True,"revision":revision,"disk_read_only":True,"fedora45":True,"efi_loader_present":True,"boot_entry_present":True,
            "payload":payload,"native_boot_verified":False,"desktop_login_verified":False}
    (out/"installed-image-audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("disk",type=P);p.add_argument("output",type=P)
    p.add_argument("--revision",choices=["RC4","RC5","RC6","RC7"],default="RC4")
    a=p.parse_args();audit(a.disk,a.output,a.revision)

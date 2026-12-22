#!/usr/bin/env python3
"""Read-only collection and fail-closed comparison of native Fedora kernel boots."""
import argparse
import json
from pathlib import Path
import platform
import re
import subprocess

def command(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=15).strip()

def capture():
    running = platform.release()
    installed = command("rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}.%{ARCH}\\n", "kernel-core").splitlines()
    entries = sorted(p.name for p in Path("/boot/loader/entries").glob("*.conf")
                     if p.is_file() and not p.is_symlink())
    # Do not export machine ID embedded in entry name.
    return {"boot_id":Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "running_kernel":running, "installed_kernels":installed,
            "bls_count":len(entries), "uefi":Path("/sys/firmware/efi").is_dir(),
            "selinux":command("getenforce"), "firewall":command("systemctl","is-active","firewalld.service"),
            "root_fstype":command("findmnt","-n","-o","FSTYPE","/"),
            "machine":Path("/sys/class/dmi/id/product_name").read_text().strip()}

def validate(rows):
    if len(rows)!=3:return False
    before, updated, fallback = rows
    try:
        for row in rows:
            if (not re.fullmatch(r"[0-9a-f-]{36}",row["boot_id"]) or row["uefi"] is not True
                or row["selinux"]!="Enforcing" or row["firewall"]!="active"
                or row["root_fstype"] in ("overlay","tmpfs","squashfs","erofs")
                or row["running_kernel"] not in row["installed_kernels"]):
                return False
        old, new = before["running_kernel"], updated["running_kernel"]
        return (len({r["boot_id"] for r in rows})==3 and old != new
                and new not in before["installed_kernels"] and fallback["running_kernel"]==old
                and all({old,new}.issubset(r["installed_kernels"]) and r["bls_count"]>=2
                        for r in (updated,fallback))
                and len({r["machine"] for r in rows})==1)
    except (KeyError,TypeError,ValueError):
        return False

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["capture","compare"])
    p.add_argument("reports",nargs="*",type=Path)
    a=p.parse_args()
    if a.mode=="capture":
        if a.reports:p.error("capture writes to stdout")
        print(json.dumps(capture(),indent=2))
        return 0
    if len(a.reports)!=3:p.error("expected before, updated and fallback reports")
    rows=[json.loads(f.read_text()) for f in a.reports]
    ok=validate(rows)
    print(json.dumps({"passed":ok,"checks":"three distinct boot IDs, new kernel then previous kernel, both retained; UEFI, firewall and SELinux",
                      "manual_evidence":True,"cryptographic_attestation":False},indent=2))
    return 0 if ok else 1

if __name__=="__main__":
    raise SystemExit(main())

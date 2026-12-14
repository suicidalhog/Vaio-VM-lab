#!/usr/bin/env python3
"""Verify installer evidence, without upgrading a screenshot into a login pass."""
import argparse,json,pathlib,re
P=pathlib.Path
def verify(root,revision):
    root=P(root)
    load=lambda name:json.loads((root/name).read_text())
    report=load("result.json")
    audit=load("installed-audit/installed-image-audit.json")
    config=load("config.json")
    boot=load("disk-only-command.json")
    assert isinstance(boot,list) and boot[0]=="qemu-system-x86_64"
    expected=35 if revision=="RC4" else 39 if revision=="RC5" else 41
    assert audit.get("revision",revision)==revision and audit.get("passed") is True
    assert audit.get("disk_read_only") is True and audit.get("fedora45") is True
    assert audit.get("efi_loader_present") is True and audit.get("boot_entry_present") is True
    assert audit["payload"]["checked_files"]==expected
    assert re.fullmatch(r"[a-f0-9]{64}",audit["payload"]["manifest_sha256"])
    assert all(report.get(k) is True for k in ("disk_preflight","installer_review","installation_performed","installed_disk_verified","disk_only_boot_attempted"))
    # Exactly one regular target image and two private/readonly firmware drives.
    drives=[boot[i+1] for i,x in enumerate(boot) if x=="-drive"]
    targets=[x for x in drives if "format=qcow2,if=virtio" in x]
    assert len(drives)==3 and len(targets)==1
    assert targets[0].startswith("file=") and "/vaio-install-ci-" in targets[0] and "/target.qcow2," in targets[0]
    assert sum("if=pflash" in x for x in drives)==2
    assert targets[0] in config["command"]
    assert not any("media=cdrom" in x or ".iso" in x.lower() or "-kernel"==x or "-initrd"==x or "-netdev"==x or "hostfwd=" in x for x in boot)
    assert [boot[i+1] for i,x in enumerate(boot) if x=="-nic"]==["none"]
    assert [boot[i+1] for i,x in enumerate(boot) if x=="-boot"]==["c"]
    serial=(root/"installed-serial.txt").read_text(errors="replace")
    loader=bool(re.search(r'BdsDxe: starting Boot[0-9A-Fa-f]+ "Fedora" from HD\([^\r\n]+\\EFI\\fedora\\shimx64\.efi',serial,re.I))
    assert loader,"Installed Fedora shim start not recorded"
    screen=root/"06-installed-disk-only.ppm"
    assert screen.is_file() and screen.stat().st_size>10000 and screen.open("rb").read(2)==b"P6"
    return {"revision":revision,"installed_integrity_verified":True,"no_install_media":True,"network_disabled":True,
            "installed_uefi_loader_started":True,"first_run_screenshot_available":True,
            "first_run_ui_requires_visual_review":True,"desktop_login_verified":False,
            "clean_guest_shutdown":report.get("guest_shutdown_verified") is True and report.get("qemu_closed_for_diagnostic") is False,
            "release_approved":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("evidence",type=P);p.add_argument("--revision",choices=["RC4","RC5","RC6"],required=True);a=p.parse_args()
    print(json.dumps(verify(a.evidence,a.revision),indent=2))

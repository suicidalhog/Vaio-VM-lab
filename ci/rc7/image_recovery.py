"""Full offline QCOW2 + EFI recovery, only for the isolated installer clone."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=900)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def exercise(work):
    work = Path(work)
    require(work.is_dir() and not work.is_symlink() and work.name.startswith("rc7-")
            and work.parent.name.startswith("vaio-install-ci-"), "Private VM clone required")
    disk, efi = work/"qa.qcow2", work/"vars.fd"
    for p in (disk, efi):
        require(p.is_file() and not p.is_symlink() and p.stat().st_nlink == 1,
                "Regular private file required")
    source = json.loads(run("qemu-img", "info", "--output=json", str(disk)))
    require(source["format"] == "qcow2" and source["virtual-size"] == 64*1024**3,
            "Unexpected virtual disk")
    vault = work/"recovery-vault"
    vault.mkdir(mode=0o700)
    backup, backup_efi = vault/"disk.qcow2", vault/"vars.fd"
    run("qemu-img", "convert", "-f", "qcow2", "-O", "qcow2", "-c", str(disk), str(backup))
    run("qemu-img", "check", str(backup))
    run("qemu-img", "compare", "-f", "qcow2", "-F", "qcow2", str(disk), str(backup))
    info = json.loads(run("qemu-img", "info", "--output=json", str(backup)))
    require(not info.get("backing-filename") and info["virtual-size"] == source["virtual-size"],
            "Backup is not independent")
    shutil.copyfile(efi, backup_efi)
    hashes = {p.name: digest(p) for p in (backup, backup_efi)}
    # Simulate loss of both private files, only after the whole backup compares equal.
    disk.unlink()
    efi.unlink()
    require(not disk.exists() and not efi.exists(), "Loss simulation failed")
    require(all(digest(p) == hashes[p.name] for p in (backup, backup_efi)), "Backup corrupted")
    run("qemu-img", "convert", "-f", "qcow2", "-O", "qcow2", str(backup), str(disk))
    shutil.copyfile(backup_efi, efi)
    run("qemu-img", "check", str(disk))
    run("qemu-img", "compare", "-f", "qcow2", "-F", "qcow2", str(backup), str(disk))
    require(digest(efi) == hashes[backup_efi.name], "EFI restore mismatch")
    restored = json.loads(run("qemu-img", "info", "--output=json", str(disk)))
    require(not restored.get("backing-filename") and restored["virtual-size"] == source["virtual-size"],
            "Restore is not independent")
    return {"virtual_disk_recovered": True, "efi_recovered": True,
            "full_disk_compare": True, "standalone_image": True,
            "backup_sha256": hashes, "backup_bytes": backup.stat().st_size,
            "physical_disk": False, "separate_physical_media": False,
            "restored_boot_verified": False}

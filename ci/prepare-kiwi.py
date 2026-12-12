#!/usr/bin/env python3
"""Add the VAIO kit to Fedora's upstream KDE live profile; no disk or firmware writes."""
import pathlib, re, shutil, sys
from lxml import etree

upstream, kit = (pathlib.Path(p).resolve() for p in sys.argv[1:])
profile = "KDE-Desktop-Live"
description = upstream / "Fedora.kiwi"
if not description.is_file():
    raise SystemExit("Expected official Fedora.kiwi, inspect upstream layout")
parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False, no_network=True)
tree = etree.parse(str(description), parser)
root = tree.getroot()
if root.tag != "image":
    raise SystemExit("Unexpected KIWI root element")
if not any(profile in p.read_text(errors="replace") for p in upstream.rglob("*.xml")) and profile not in description.read_text():
    raise SystemExit("KDE-Desktop-Live profile not found")
packages = """gamescope mangohud gamemode goverlay vulkan-tools mesa-vulkan-drivers qt6-qtbase qt6-qtdeclarative lm_sensors python3 python3-tkinter git stress-ng btop nvtop pciutils flatpak xorg-x11-server-Xvfb xorg-x11-xauth mokutil mesa-vulkan-drivers.i686 mesa-dri-drivers.i686""".split()
section = etree.SubElement(root, "packages", type="image", profiles=profile)
for name in packages:
    etree.SubElement(section, "package", name=name)
tree.write(str(description), encoding="utf-8", xml_declaration=True, pretty_print=True)

# Replace the upstream custom live GRUB template with a minimal template
# using documented KIWI substitution variables. Keep a media-check entry,
# a basic graphics fallback, and a serial diagnostic option. Do not replace
# signed EFI executables or weaken signature enforcement.
templates = list(upstream.rglob("grub-x86.cfg.iso-template"))
if len(templates) != 1:
    raise SystemExit("Expected exactly one upstream x86 live GRUB template")
template = templates[0]
original = template.read_text()
if not all(v in original for v in ("${kernel_file}", "${initrd_file}", "${boot_options}", "${search_params}")):
    raise SystemExit("Unexpected upstream GRUB template contract")
# Keep the original in evidence outside the image description.
(upstream.parent / "evidence" / "grub-upstream.template.txt").write_text(original)
template.write_text("""set default=0
set timeout=10
set timeout_style=menu
terminal_input console
terminal_output console
search ${search_params}
menuentry "Start Fedora VAIO Live" {
    linux ($$root)${bootpath}/${kernel_file} ${boot_options}
    initrd ($$root)${bootpath}/${initrd_file}
}
menuentry "Test media and start Fedora VAIO Live" {
    linux ($$root)${bootpath}/${kernel_file} ${boot_options} rd.live.check
    initrd ($$root)${bootpath}/${initrd_file}
}
menuentry "Start Fedora VAIO Live - basic graphics" {
    linux ($$root)${bootpath}/${kernel_file} ${boot_options} nomodeset
    initrd ($$root)${bootpath}/${initrd_file}
}
menuentry "VAIO Live diagnostics - serial console" {
    linux ($$root)${bootpath}/${kernel_file} ${boot_options} console=tty0 console=ttyS0,115200n8 rd.debug
    initrd ($$root)${bootpath}/${initrd_file}
}
""")
(upstream.parent / "evidence" / "grub-vaio.template.txt").write_text(template.read_text())

overlay = upstream / "root"
target = overlay / "opt/vaio-gaming-kit"
target.mkdir(parents=True, exist_ok=False)
for name in (kit / "install-files.txt").read_text().splitlines():
    src = kit / name
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or not src.is_file() or src.is_symlink():
        raise SystemExit("Invalid kit manifest entry: "+name)
    shutil.copy2(src, target / name)
    (target / name).chmod(0o644)
desktop = overlay / "usr/share/applications/vaio-first-run.desktop"
desktop.parent.mkdir(parents=True, exist_ok=True)
desktop.write_text("""[Desktop Entry]
Type=Application
Name=VAIO Gaming Kit - primeira configuracao
Exec=konsole --hold -e bash /opt/vaio-gaming-kit/setup.sh
Icon=utilities-system-monitor
Terminal=false
Categories=System;Utility;
""")
# A safe local first-run action, not an automatic firmware or power change.
launcher = overlay / "usr/local/bin/vaio-first-run"
launcher.parent.mkdir(parents=True, exist_ok=True)
launcher.write_text('#!/usr/bin/env bash\nexec bash /opt/vaio-gaming-kit/setup.sh "$@"\n')
launcher.chmod(0o755)
# Keep default KDE theme and layout until the user explicitly applies macOS style.
print("Prepared", profile, "with", len(packages), "packages and VAIO first-run launcher")

# Automated live QA is gated by the exact DMI product of our disposable QEMU guest.
# No autoinstall, no power changes, and no execution on the physical VAIO.
import hashlib
manifest = target / "PAYLOAD.sha256"
manifest.write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in sorted(target.iterdir()) if p.is_file()))
test = overlay / "usr/local/libexec/vaio-live-qa"
test.parent.mkdir(parents=True, exist_ok=True)
test.write_text("""#!/usr/bin/env bash
set -euo pipefail
[[ $(cat /sys/class/dmi/id/product_name 2>/dev/null) == VAIO-LIVE-CI ]] || exit 0
exec >/run/vaio-live-qa.log 2>&1
trap 'rc=$?; trap - EXIT; cat /run/vaio-live-qa.log >/dev/ttyS0; echo VAIO_LIVE_TEST_EXIT=$rc >/dev/ttyS0; systemctl --no-block poweroff || true' EXIT
echo VAIO_LIVE_QA_STARTED >/dev/ttyS0
set -x
echo VAIO_LIVE_STARTED
cat /etc/os-release
uname -r
findmnt /
free -h
swapon --show
if [[ -d /sys/firmware/efi ]]; then
    echo VAIO_BOOT_FIRMWARE=UEFI
    mokutil --sb-state || true
    for efivar in /sys/firmware/efi/efivars/SecureBoot-*; do
        if [[ -f "$efivar" ]]; then
            printf 'VAIO_SECUREBOOT_VALUE='
            od -An -tu1 -j4 -N1 "$efivar" | tr -d ' '
        fi
    done
fi
systemctl is-active display-manager.service
cd /opt/vaio-gaming-kit
sha256sum -c PAYLOAD.sha256
rpm -q gamescope mangohud gamemode goverlay vulkan-tools mesa-vulkan-drivers qt6-qtbase qt6-qtdeclarative lm_sensors python3-tkinter stress-ng btop nvtop
for p in gamescope mangohud goverlay gamemoderun; do command -v "$p"; done
useradd -m -s /bin/bash vaioqa
runuser -u vaioqa -- bash -c 'bash /opt/vaio-gaming-kit/setup.sh --profiles-only && xvfb-run -a -s "-screen 0 2560x1440x24" "$HOME/.local/bin/vaio-control-center" --smoke-test'
echo VAIO_LIVE_TESTS_PASSED
""")
test.chmod(0o755)
unit = overlay / "etc/systemd/system/vaio-live-qa.service"
unit.parent.mkdir(parents=True, exist_ok=True)
unit.write_text("""[Unit]
Description=VAIO disposable QEMU live smoke test
ConditionVirtualization=vm
ConditionPathExists=/dev/ttyS0
ConditionKernelCommandLine=!vaio.qa.disable
After=display-manager.service
[Service]
Type=oneshot
ExecStart=/usr/local/libexec/vaio-live-qa
TimeoutStartSec=180
[Install]
WantedBy=graphical.target
""")
link = unit.parent / "graphical.target.wants" / unit.name
link.parent.mkdir(parents=True, exist_ok=True)
link.symlink_to("../"+unit.name)

# Early boot proof independent of KDE and the GUI acceptance service.
early = overlay / "etc/systemd/system/vaio-live-early.service"
early.write_text("""[Unit]
Description=VAIO CI early userspace marker
ConditionVirtualization=vm
ConditionPathExists=/dev/ttyS0
[Service]
Type=oneshot
ExecStart=/usr/local/libexec/vaio-live-early
[Install]
WantedBy=multi-user.target
""")
early_script = overlay / "usr/local/libexec/vaio-live-early"
early_script.write_text("""#!/usr/bin/env bash
[[ $(cat /sys/class/dmi/id/product_name 2>/dev/null) == VAIO-LIVE-CI ]] || exit 0
{
echo VAIO_LIVE_USERSPACE_REACHED
uname -r
cat /proc/cmdline
findmnt /
} >/dev/ttyS0 2>&1
""")
early_script.chmod(0o755)
early_link = early.parent / "multi-user.target.wants" / early.name
early_link.parent.mkdir(parents=True, exist_ok=True)
early_link.symlink_to("../"+early.name)

# Fedora's first-boot preset-all removed both manually created .wants symlinks.
# Explicit early preset entries are needed for the test units; execution still
# requires our disposable VM's exact DMI product. No changes to other presets.
preset = overlay / "usr/lib/systemd/system-preset/00-vaio-ci.preset"
preset.parent.mkdir(parents=True, exist_ok=True)
preset.write_text("enable vaio-live-early.service\nenable vaio-live-qa.service\n")

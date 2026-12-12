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
packages = """gamescope mangohud gamemode goverlay vulkan-tools mesa-vulkan-drivers qt6-qtbase qt6-qtdeclarative lm_sensors python3 python3-tkinter git stress-ng btop nvtop pciutils flatpak xorg-x11-server-Xvfb xorg-x11-xauth""".split()
section = etree.SubElement(root, "packages", type="image", profiles=profile)
for name in packages:
    etree.SubElement(section, "package", name=name)
tree.write(str(description), encoding="utf-8", xml_declaration=True, pretty_print=True)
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
exec >/dev/ttyS0 2>&1
trap 'rc=$?; echo VAIO_LIVE_TEST_EXIT=$rc; systemctl --no-block poweroff || true' EXIT
echo VAIO_LIVE_STARTED
cat /etc/os-release
uname -r
findmnt /
free -h
swapon --show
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

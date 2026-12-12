#!/usr/bin/env python3
"""Static acceptance for the new boot tooling; no VM or image writes to host disks."""
import pathlib, subprocess, tempfile, unittest, importlib.util, string, socket, threading, json, shutil
from lxml import etree
HERE=pathlib.Path(__file__).resolve().parent
class BootTools(unittest.TestCase):
    def test_overlay_and_grub_template(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td); upstream=root/"upstream"; upstream.mkdir()
            (root/"evidence").mkdir()
            kit=root/"kit"; kit.mkdir()
            (kit/"install-files.txt").write_text("setup.sh\ninstall-files.txt\n")
            (kit/"setup.sh").write_text("#!/bin/bash\nexit 0\n")
            (upstream/"Fedora.kiwi").write_text('<image name="Fedora"><profiles><profile name="KDE-Desktop-Live"/></profiles></image>')
            (upstream/"grub-x86.cfg.iso-template").write_text("search ${search_params}\nlinux ${kernel_file} ${boot_options}\ninitrd ${initrd_file}\n")
            subprocess.run(["python3",str(HERE/"prepare-kiwi.py"),str(upstream),str(kit)],check=True)
            packages=etree.parse(str(upstream/"Fedora.kiwi")).xpath("//packages/package/@name")
            self.assertIn("gamescope",packages); self.assertIn("mokutil",packages)
            self.assertIn("mesa-vulkan-drivers.i686",packages)
            overlay=upstream/"root"
            preset=overlay/"usr/lib/systemd/system-preset/00-vaio-ci.preset"
            self.assertEqual(set(preset.read_text().splitlines()),{"enable vaio-live-early.service","enable vaio-live-qa.service"})
            payload=overlay/"opt/vaio-gaming-kit"
            subprocess.run(["sha256sum","-c","PAYLOAD.sha256"],cwd=payload,check=True)
            for script in [overlay/"usr/local/libexec/vaio-live-qa",overlay/"usr/local/libexec/vaio-live-early"]:
                subprocess.run(["bash","-n",str(script)],check=True)
                self.assertIn("VAIO-LIVE-CI",script.read_text())
            for sub,unit in [("graphical.target.wants","vaio-live-qa.service"),("multi-user.target.wants","vaio-live-early.service")]:
                link=overlay/"etc/systemd/system"/sub/unit
                self.assertTrue(link.is_symlink() and link.resolve().is_file())
            rendered=string.Template((upstream/"grub-x86.cfg.iso-template").read_text()).substitute(search_params="--no-floppy --set=root --label Fedora_Linux",bootpath="/boot/x86_64/loader",kernel_file="linux",initrd_file="initrd",boot_options="root=live:CDLABEL=Fedora_Linux rd.live.image")
            self.assertIn("rd.live.check",rendered)
            self.assertIn("nomodeset",rendered)
            self.assertNotIn("${",rendered)
            (root/"grub.cfg").write_text(rendered)
            subprocess.run(["grub-script-check",str(root/"grub.cfg")],check=True)
    def test_qmp_mock_socket(self):
        spec=importlib.util.spec_from_file_location("probe",HERE/"qemu-probe.py")
        probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
        with tempfile.TemporaryDirectory() as td:
            path=pathlib.Path(td)/"mock.sock"
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
                server.bind(str(path));server.listen(1)
                def serve():
                    conn,_=server.accept()
                    with conn,conn.makefile("rwb") as f:
                        def send(obj):
                            f.write((json.dumps(obj)+"\n").encode());f.flush()
                        send({"QMP":{"version":{},"capabilities":[]}})
                        self.assertEqual(json.loads(f.readline())["execute"],"qmp_capabilities")
                        send({"return":{}})
                        self.assertEqual(json.loads(f.readline())["execute"],"query-status")
                        send({"event":"TEST_EVENT"});send({"return":{"status":"running"}})
                t=threading.Thread(target=serve,daemon=True);t.start()
                self.assertEqual(probe.qmp(path,[("query-status",None)]),[{"status":"running"}])
                t.join(3);self.assertFalse(t.is_alive())
if __name__=="__main__":unittest.main(verbosity=2)

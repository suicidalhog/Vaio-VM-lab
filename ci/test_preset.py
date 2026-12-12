import pathlib, subprocess, sys, tempfile, unittest

class LiveOverlayTest(unittest.TestCase):
    def test_first_boot_preset_retains_both_gated_services(self):
        with tempfile.TemporaryDirectory() as d:
            base = pathlib.Path(d)
            u, kit = base / 'upstream', base / 'kit'
            for folder in [u, kit, base / 'evidence']:
                folder.mkdir()
            (u/'Fedora.kiwi').write_text('<image><profiles><profile name="KDE-Desktop-Live"/></profiles></image>')
            template = u/'grub-x86.cfg.iso-template'
            template.write_text('${kernel_file} ${initrd_file} ${boot_options} ${search_params}')
            (kit/'install-files.txt').write_text('')
            subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('prepare-kiwi.py')), str(u), str(kit)], check=True)
            root = u/'root'
            vendor = root/'usr/lib/systemd/system-preset'
            vendor.mkdir(parents=True)
            (vendor/'99-default.preset').write_text('disable *\n')
            subprocess.run(['systemctl', '--root='+str(root), 'preset-all'], check=True, capture_output=True)
            for target, name, script in [('multi-user', 'early', 'early'), ('graphical', 'qa', 'qa')]:
                units = root/'etc/systemd/system'
                self.assertTrue((units/f'{target}.target.wants'/f'vaio-live-{name}.service').is_symlink(), name)
                self.assertIn('ConditionVirtualization=vm', (units/f'vaio-live-{name}.service').read_text())
                self.assertIn('== VAIO-LIVE-CI ]] || exit 0', (root/f'usr/local/libexec/vaio-live-{script}').read_text())
            self.assertNotIn('terminal_output', template.read_text())
            self.assertIn('console=ttyS0,115200n8 rd.debug', template.read_text())

if __name__ == '__main__':
    unittest.main()

"""Real QEMU sparse disk with synthetic data; no system disk is attached."""
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import image_recovery as r

P = pathlib.Path

class RecoveryTest(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.TemporaryDirectory(prefix="vaio-install-ci-")
        self.addCleanup(self.base.cleanup)
        self.parent = P(self.base.name)
        self.work = self.parent/"rc7-test"
        self.work.mkdir()
        self.disk = self.work/"qa.qcow2"
        self.efi = self.work/"vars.fd"
        self.efi.write_bytes(b"synthetic EFI fixture")
        self.original = self.parent/"target.qcow2"
        subprocess.run(["qemu-img","create","-f","qcow2",str(self.original),"64G"],check=True)
        subprocess.run(["qemu-io","-f","qcow2","-c","write -P 0x25 0 4096",str(self.original)],check=True)
        subprocess.run(["qemu-img","create","-f","qcow2","-F","qcow2","-b",str(self.original),str(self.disk)],check=True)
        subprocess.run(["qemu-io","-f","qcow2","-c","write -P 0x65 4096 4096",str(self.disk)],check=True)

    def test_restore_standalone_and_preserve_base(self):
        original = r.digest(self.original)
        result = r.exercise(self.work)
        self.assertTrue(result["full_disk_compare"])
        self.assertFalse(result["restored_boot_verified"])
        self.assertTrue(result["standalone_image"])
        self.assertEqual(r.digest(self.original),original)
        self.assertEqual(self.efi.read_bytes(),b"synthetic EFI fixture")
        for offset, pattern in [(0,"0x25"),(4096,"0x65")]:
            subprocess.run(["qemu-io","-f","qcow2","-c",f"read -P {pattern} {offset} 4096",str(self.disk)],check=True)

    def test_refuse_symlink(self):
        self.disk.unlink()
        self.disk.symlink_to(self.original)
        with self.assertRaises(RuntimeError):
            r.exercise(self.work)
        self.assertTrue(self.original.is_file())

    def test_failure_before_backup_does_not_remove_disk(self):
        real = r.run
        def fail(*args):
            if "compare" in args:
                raise subprocess.CalledProcessError(1,args)
            return real(*args)
        with patch.object(r,"run",side_effect=fail), self.assertRaises(subprocess.CalledProcessError):
            r.exercise(self.work)
        self.assertTrue(self.disk.is_file())
        self.assertTrue(self.efi.is_file())

if __name__ == "__main__":
    unittest.main()

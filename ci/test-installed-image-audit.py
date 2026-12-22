import hashlib,importlib.util,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("audit",Path(__file__).with_name("installed-image-audit.py"))
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

class PayloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.names=sorted(audit.EXPECTED|{f"fixture-{i}.txt" for i in range(35-len(audit.EXPECTED))})
        for n in self.names:(self.root/n).write_text(n)
        self.manifest=self.root/"PAYLOAD.sha256"
        self.manifest.write_text("".join(hashlib.sha256((self.root/n).read_bytes()).hexdigest()+"  "+n+"\n" for n in self.names))
    def test_valid(self):
        self.assertEqual(audit.verify_payload(self.root)["checked_files"],35)
    def test_rc5_valid(self):
        for n in sorted(audit.RC5_EXTRA):
            (self.root/n).write_text(n)
        with self.manifest.open("a") as f:
            for n in sorted(audit.RC5_EXTRA):
                f.write(hashlib.sha256((self.root/n).read_bytes()).hexdigest()+"  "+n+"\n")
        self.assertEqual(audit.verify_payload(self.root,"RC5")["checked_files"],39)
        with self.assertRaises(ValueError):audit.verify_payload(self.root,"RC4")
    def test_rc6_valid(self):
        with self.manifest.open("a") as f:
            for n in sorted(audit.RC5_EXTRA|audit.RC6_EXTRA):
                (self.root/n).write_text(n)
                f.write(hashlib.sha256((self.root/n).read_bytes()).hexdigest()+"  "+n+"\n")
        self.assertEqual(audit.verify_payload(self.root,"RC6")["checked_files"],41)
        with self.assertRaises(ValueError):audit.verify_payload(self.root,"RC5")
    def test_rc7_pinned_and_cannot_relabel_rc6(self):
        from unittest.mock import patch
        self.test_rc6_valid()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            audit.verify_payload(self.root,"RC7")
        with self.manifest.open("a") as f:
            for n in sorted(audit.RC7_EXTRA):
                (self.root/n).write_text(n)
                f.write(hashlib.sha256((self.root/n).read_bytes()).hexdigest()+"  "+n+"\n")
        with self.assertRaisesRegex(ValueError, "reviewed RC7"):
            audit.verify_payload(self.root,"RC7")
        with patch.object(audit,"RC7_PIN") as pin:
            pin.read_text.return_value=hashlib.sha256(self.manifest.read_bytes()).hexdigest()
            self.assertEqual(audit.verify_payload(self.root,"RC7")["checked_files"],44)
            (self.root/"maintenance.py").write_text("broken")
            with self.assertRaisesRegex(ValueError,"Hash mismatch"):
                audit.verify_payload(self.root,"RC7")
    def test_rc4_cannot_pass_rc5(self):
        with self.assertRaises(ValueError):audit.verify_payload(self.root,"RC5")
    def test_modified(self):
        (self.root/"dashboard.py").write_text("modified")
        with self.assertRaisesRegex(ValueError,"Hash mismatch"):audit.verify_payload(self.root)
    def test_extra(self):
        (self.root/"untracked.sh").write_text("extra")
        with self.assertRaisesRegex(ValueError,"Untracked"):audit.verify_payload(self.root)
    def test_missing(self):
        (self.root/"dashboard.py").unlink()
        with self.assertRaisesRegex(ValueError,"Missing"):audit.verify_payload(self.root)
    def test_symlink(self):
        p=self.root/"dashboard.py";p.unlink();p.symlink_to(self.root/"setup.sh")
        with self.assertRaisesRegex(ValueError,"unsafe"):audit.verify_payload(self.root)
    def test_traversal(self):
        self.manifest.write_text("0"*64+"  ../outside\n")
        with self.assertRaisesRegex(ValueError,"Invalid manifest"):audit.verify_payload(self.root)
    def test_duplicate(self):
        s=self.manifest.read_text();self.manifest.write_text(s+s.splitlines()[0]+"\n")
        with self.assertRaisesRegex(ValueError,"Duplicate"):audit.verify_payload(self.root)
    def test_incomplete(self):
        lines=self.manifest.read_text().splitlines()
        self.manifest.write_text("\n".join(x for x in lines if not x.endswith("  system.sh"))+"\n")
        with self.assertRaisesRegex(ValueError,"Incomplete"):audit.verify_payload(self.root)
if __name__=="__main__":unittest.main(verbosity=2)

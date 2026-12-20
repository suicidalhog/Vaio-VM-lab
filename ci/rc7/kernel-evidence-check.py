"""Unit tests of the gate; no boot or kernel installation is exercised."""
import importlib.util
from pathlib import Path
import unittest
import uuid

spec=importlib.util.spec_from_file_location("gate",Path(__file__).with_name("kernel-evidence.py"))
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)

def row(k,ks):
    return dict(boot_id=str(uuid.uuid4()),running_kernel=k,installed_kernels=ks,
                bls_count=len(ks),uefi=True,selinux="Enforcing",firewall="active",
                root_fstype="btrfs",machine="Virtual")

class Check(unittest.TestCase):
    def setUp(self):
        self.a=row("old",["old"])
        self.b=row("new",["old","new"])
        self.c=row("old",["old","new"])
    def test_three_distinct_boots(self):
        self.assertTrue(gate.validate([self.a,self.b,self.c]))
    def test_reject_same_boot(self):
        self.assertFalse(gate.validate([self.a,self.b,self.b]))
    def test_reject_removed_kernel(self):
        self.assertFalse(gate.validate([self.a,self.b,row("old",["old"])]))
    def test_reject_live_or_permissive(self):
        for changes in ({"root_fstype":"overlay"},{"selinux":"Permissive"},{"firewall":"inactive"}):
            self.assertFalse(gate.validate([self.a,self.b,{**self.c,**changes}]))
    def test_reject_new_kernel_already_present(self):
        self.assertFalse(gate.validate([{**self.a,"installed_kernels":["old","new"]},self.b,self.c]))
if __name__=="__main__":
    unittest.main()

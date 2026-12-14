import importlib.util,os,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("readiness",Path(__file__).with_name("gaming-readiness.py"))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
class Tests(unittest.TestCase):
    def test_pid_reuse(self):
        before={(5,1):{"pid":5,"name":"old","cpu_ticks":10,"rss_mib":3}}
        after={(5,2):{"pid":5,"name":"new","cpu_ticks":20,"rss_mib":4}}
        result=r.process_delta(before,after,2,100)
        self.assertIsNone(result["by_rss"][0]["cpu_pct_one_core"]);self.assertEqual(result["by_cpu"],[])
    def test_cpu_delta(self):
        before={(5,1):{"pid":5,"name":"x","cpu_ticks":10,"rss_mib":3}}
        after={(5,1):{"pid":5,"name":"x","cpu_ticks":260,"rss_mib":4}}
        self.assertEqual(r.process_delta(before,after,2,100)["by_cpu"][0]["cpu_pct_one_core"],125)
    def test_proc_parse(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"123";p.mkdir()
            fields=["0"]*22;fields[0]="S";fields[11]="10";fields[12]="15";fields[19]="42";fields[21]="100"
            (p/"stat").write_text("123 (name with ) paren) "+" ".join(fields))
            rows,partial=r.process_snapshot(Path(t),os.getuid())
            self.assertFalse(partial);self.assertEqual(rows[(123,42)]["cpu_ticks"],25)
            self.assertEqual(rows[(123,42)]["name"],"name with ) paren")
    def test_scan_no_symlink_and_hardlinks(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"file").write_bytes(b"x"*1048576);os.link(p/"file",p/"hard");(p/"sym").symlink_to("/etc")
            s=r.storage_scan(p);self.assertEqual(s["files"],1);self.assertEqual(s["apparent_mib"],1);self.assertFalse(s["partial"])
    def test_scan_bounded(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            for i in range(3):(p/str(i)).write_text("x")
            self.assertTrue(r.storage_scan(p,limit=2)["partial"])
    def test_low_headroom(self):
        codes={x["code"] for x in r.recommendations({"MemAvailable":512*1024,"MemTotal":16*1024**2},10,1000,{},"local")}
        self.assertIn("memory-headroom",codes);self.assertIn("disk-headroom",codes);self.assertIn("steam-cli",codes)
    def test_cloud_no_local_steam_requirement(self):
        codes={x["code"] for x in r.recommendations({},100,200,{},"cloud")}
        self.assertEqual(codes,{"cloud-separate"})
if __name__=="__main__":unittest.main(verbosity=2)

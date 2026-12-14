import importlib.util,tempfile,unittest,json
from pathlib import Path
from telemetry_policy import poll_policy
def load(name):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+".py"));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=load("resource-lab");v=load("visual-lite")
class FakeKDE:
    def __init__(self):self.values={v.ident(k):None for k in v.KEYS};self.fail=False
    def read(self,k):return self.values[v.ident(k)]
    def write(self,k,value):self.values[v.ident(k)]=value
    def reload(self):
        if self.fail:self.fail=False;raise RuntimeError("reload failed")
class Tests(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(poll_policy(True,True,False),(2000,True,True))
        self.assertEqual(poll_policy(False,True,False),(5000,False,False))
        self.assertEqual(poll_policy(False,False,False),(15000,False,False))
        self.assertEqual(poll_policy(False,False,True),(2000,True,False))
    def test_delta(self):
        a={"monotonic_s":0,"cpu_ticks":[100,50],"disk_bytes":{"sda":[0,0]}}
        b={"monotonic_s":2,"cpu_ticks":[200,75],"disk_bytes":{"sda":[2*1024**2,4*1024**2]},"gpu_busy_pct":None}
        d=r.delta(a,b);self.assertEqual(d["cpu_busy_pct"],75);self.assertEqual(d["disk_read_mib_s"],1);self.assertEqual(d["disk_write_mib_s"],2);self.assertIsNone(d["gpu_busy_pct"])
        b["disk_bytes"]["sda"]=[-1,0];self.assertIsNone(r.delta(a,b)["disk_read_mib_s"])
    def test_missing(self):
        a={"monotonic_s":0,"cpu_ticks":None,"disk_bytes":{}}
        b={**a,"monotonic_s":5,"gpu_busy_pct":None}
        self.assertIsNone(r.delta(a,b)["cpu_busy_pct"]);self.assertEqual(r.summarize([{"x":None}]),{})
    def test_comparison(self):
        a={"kind":"resource_observation","complete":True,"profile":"base","conditions":dict.fromkeys(("scenario","duration_s","interval_s","host_tag","display","session_type","kernel","workload"),"test"),"metrics":{"cpu":{"median":2}}}
        b={**a,"profile":"light","metrics":{"cpu":{"median":1}}}
        self.assertEqual(r.compare(a,b)["median_delta"]["cpu"],-1)
        with self.assertRaises(ValueError):r.compare(a,{**b,"complete":False})
        with self.assertRaises(ValueError):r.compare(a,{**b,"conditions":{**a["conditions"],"display":"different"}})
    def test_apply_restore(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"state.json";k=FakeKDE();k.values[v.ident(v.KEYS[0])]="true";before=dict(k.values)
            v.apply(k,p);self.assertTrue(all(x=="false" for x in k.values.values()))
            with self.assertRaises(RuntimeError):v.apply(k,p)
            v.restore(k,p,json.loads(p.read_text()));self.assertEqual(k.values,before);self.assertFalse(p.exists())
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"state.json";k=FakeKDE();k.fail=True;before=dict(k.values)
            with self.assertRaises(RuntimeError):v.apply(k,p)
            self.assertEqual(k.values,before);self.assertFalse(p.exists())
    def test_restore_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"state.json";k=FakeKDE();v.apply(k,p);k.values[v.ident(v.KEYS[0])]="true"
            with self.assertRaises(RuntimeError):v.restore(k,p,json.loads(p.read_text()))
            self.assertTrue(p.exists())
if __name__=="__main__":unittest.main(verbosity=2)

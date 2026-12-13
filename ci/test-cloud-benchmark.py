import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location("cloud",Path(__file__).with_name("cloud-benchmark.py"))
cloud=importlib.util.module_from_spec(spec);spec.loader.exec_module(cloud)

def rows(count=3):
    for i in range(count):
        for t in [0,30,60,90,120]:
            r=dict.fromkeys(cloud.FIELDS,"")
            r.update(session_id=str(i),game="PoE2",provider="synthetic",plan="test",region="test",client="android",connection="wifi",scenario="town",stream_resolution="1080p",target_stream_fps="60",elapsed_s=str(t),stream_fps=str(58+i),network_rtt_ms="22")
            yield r

class CloudTests(unittest.TestCase):
    def test_repeated(self):
        result=cloud.analyze(rows())
        self.assertTrue(result["not_local_gpu_benchmark"])
        m=result["groups"][0]["comparable_metrics"]
        self.assertEqual(m["stream_fps"]["median_of_session_medians"],59)
        self.assertNotIn("server_game_fps",m)
    def test_insufficient(self):
        self.assertEqual(cloud.analyze(rows(2))["groups"][0]["comparable_metrics"],{})
    def test_duplicate(self):
        r=list(rows());r.append(dict(r[0]))
        with self.assertRaises(ValueError):cloud.analyze(r)
    def test_invalid(self):
        r=list(rows());r[0]["network_rtt_ms"]="nan"
        with self.assertRaises(ValueError):cloud.analyze(r)
    def test_split_conditions(self):
        r=list(rows())
        for x in r:
            if x["session_id"]=="2":x["client"]="fedora"
        result=cloud.analyze(r)
        self.assertEqual(len(result["groups"]),2)
        self.assertTrue(all(not g["comparable_metrics"] for g in result["groups"]))
if __name__=="__main__":unittest.main(verbosity=2)

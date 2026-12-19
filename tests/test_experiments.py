import json
import tempfile
import unittest
from earthobs.experiments import ExperimentLibrary,run_batch,render_manifest
from earthobs.simulation import sha

class ExperimentTests(unittest.TestCase):
    def input(self):
        source=b"fixture source bytes, not NOAA"
        values=[[None]*180 for _ in range(89)]
        for i in range(89):
            for j in range(180):
                if i*180+j<10988:values[i][j]=16.0 + (j%20)*0.1
        obj={"kind":"reconstruction","month":"2025-01","units":"degC",
             "valid_cells":10988,"grid":[89,180],"values_c":values}
        return source,obj
    def test_batch_rejects_duplicates_and_invalid(self):
        src,obj=self.input()
        with self.assertRaises(ValueError):run_batch(src,obj,[(0.1,3),(0.1,3)])
        with self.assertRaises(ValueError):run_batch(src,obj,[(0.4,3)])
        with self.assertRaises(ValueError):run_batch(src,obj,[])
    def test_immutable_library_and_replay(self):
        src,obj=self.input()
        batch=run_batch(src,obj,[(0.0,2),(0.12,2)])
        with tempfile.TemporaryDirectory() as tmp:
            with ExperimentLibrary(tmp) as lib:
                ids=[lib.add(*r) for r in batch]
                self.assertEqual(len(set(ids)),2)
                self.assertEqual(len(lib.list()),2)
                self.assertEqual(lib.add(*batch[0]),ids[0])
                scenario,receipt,summary=lib.get(ids[1])
                self.assertEqual(scenario["classification"],"numerical_scenario_not_prediction")
                self.assertEqual(summary["output_sha256"],ids[1])
                self.assertEqual(render_manifest(lib.list())["offline_godrender"],"handoff_only")
                (lib.objects/(ids[1]+".json")).write_bytes(b"changed")
                with self.assertRaises(ValueError):lib.get(ids[1])
                with self.assertRaises(ValueError):lib.add(*batch[1])
    def test_identity_not_forecast(self):
        src,obj=self.input()
        batch=run_batch(src,obj,[(0.0,1)])
        s,r,summary=batch[0]
        self.assertAlmostEqual(summary["min_c"],16.0)
        self.assertEqual(summary["max_c"],17.9)
        self.assertNotIn("forecast",s["source"]["kind"])
        self.assertTrue(summary["source_sha256"]==sha(src))

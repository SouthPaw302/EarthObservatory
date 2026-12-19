import unittest
from earthobs.studio import difference, sweep

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.raw=b"synthetic fixture only"
        values=[[None]*180 for _ in range(89)]
        for i in range(10988):
            values[i//180][i%180]=16+0.1*(i%23)
        self.source={"kind":"reconstruction","month":"2025-01","units":"degC",
                     "valid_cells":10988,"grid":[89,180],"values_c":values}

    def test_process_results_equal_serial_outputs(self):
        presets=[(0.0,2),(0.12,2)]
        baseline,a=sweep(self.raw,self.source,presets,1)
        batch,b=sweep(self.raw,self.source,presets,2)
        self.assertEqual(baseline,batch)
        self.assertEqual(a["receipt_set_sha256"],b["receipt_set_sha256"])
        self.assertEqual(b["execution"],"local_process_pool")
        self.assertEqual(difference(batch[0],batch[0])["rms_delta_c"],0)
        change=difference(*batch)
        self.assertEqual(change["paired_cells"],10988)
        self.assertGreater(change["max_abs_delta_c"],0)
        self.assertAlmostEqual(change["mean_delta_c"],0)
        with self.assertRaises(ValueError):
            difference(batch[1],batch[0])
        batch[1][0]["result"]["values_c"][0][0]+=1
        with self.assertRaises(ValueError):
            difference(*batch)

    def test_admission(self):
        for workers in (0,4,True):
            with self.assertRaises(ValueError):
                sweep(self.raw,self.source,[(0.0,2)],workers)
        with self.assertRaises(ValueError):
            sweep(self.raw,self.source,[(0.0,2)]*2,2)

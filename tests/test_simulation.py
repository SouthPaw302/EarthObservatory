import copy
import unittest
from earthobs.simulation import SCHEMA,canonical,compute,run,sha,validate_request,verify

class ScenarioTests(unittest.TestCase):
    def request(self,source_hash="a"*64):
        return {"schema":SCHEMA,"operation":"masked_diffusion_experiment",
                "source_sha256":source_hash,"period":"2025-01",
                "parameters":{"coefficient":0.15,"steps":3}}
    def test_diffusion_conservation_and_determinism(self):
        x=[[1.,2.,3.,4.],[1.,None,4.,4.],[2.,3.,4.,4.]]
        a=compute(x,.15,9)
        self.assertEqual(a,compute(x,.15,9))
        self.assertEqual(a["valid_cells"],11)
        self.assertAlmostEqual(a["global_unweighted_sum_change_c"],0,places=9)
        self.assertEqual(x[1][1],None)
        self.assertNotEqual(a["values_c"],x)
    def test_stability_and_bad_fields(self):
        for k in (-.1,.2500001,True,float("nan")):
            with self.assertRaises(ValueError):compute([[1.]*4 for _ in range(3)],k,2)
        for n in (0,129,1.5,True):
            with self.assertRaises(ValueError):compute([[1.]*4 for _ in range(3)],.1,n)
        with self.assertRaises(ValueError):compute([[1.,2.],[3.,4.]],.1,1)
        with self.assertRaises(ValueError):compute([[None]*4 for _ in range(3)],.1,1)
    def test_request_validation(self):
        self.assertEqual(validate_request(self.request())["operation"],"masked_diffusion_experiment")
        for change in ({"operation":"arbitrary_shell"},{"source_sha256":"123"},{"period":"2025-99"},{"parameters":{"coefficient":1,"steps":2}}):
            bad={**self.request(),**change}
            with self.assertRaises(ValueError):validate_request(bad)
    def test_digest_integrity_and_receipt(self):
        raw=b"original source bytes"
        r=self.request(sha(raw))
        values=[[None]*180 for _ in range(89)]
        # 10988 cells admitted by the strict source contract.
        for i in range(89):
            for j in range(180):
                if i*180+j<10988:values[i][j]=18.0
        src={"kind":"reconstruction","month":"2025-01","units":"degC","grid":[89,180],
             "valid_cells":10988,"values_c":values}
        obj,receipt=run(r,raw,src)
        self.assertTrue(verify(obj,receipt))
        changed=copy.deepcopy(obj);changed["result"]["values_c"][0][0]=37
        self.assertFalse(verify(changed,receipt))
        with self.assertRaises(ValueError):run(r,b"tampered",src)
        with self.assertRaises(ValueError):run(r,raw,{**src,"kind":"forecast"})

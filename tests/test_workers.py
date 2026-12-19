import unittest
from earthobs.workers import request,validate_receipt
class WorkerTests(unittest.TestCase):
    def test_unknown_rejected(self):
        with self.assertRaises(ValueError):request({},{},"arbitrary")
        with self.assertRaises(ValueError):request({},{},"GodRender")
    def test_receipt_is_scoped(self):
        env={"scenario_sha256":"a"*64}
        valid={"schema":"earthobs.worker-receipt.v1","project":"EarthObservatory",
               "scenario_sha256":"a"*64,"status":"completed","render_sha256":"b"*64}
        self.assertTrue(validate_receipt(env,valid))
        self.assertFalse(validate_receipt(env,{**valid,"project":"NeuralMesh"}))
        self.assertFalse(validate_receipt(env,{**valid,"render_sha256":None}))

"""Scientific evidence contracts for Steps 11–17."""
import unittest
from earthobs.comparison import public_manifest,model_catalog,paired_comparison,study_registry,hadcrut_verified_pilot

class ComparisonTests(unittest.TestCase):
    def test_manifest_is_bounded(self):
        report=public_manifest()
        self.assertFalse(report["comparison"]["skill_scores_available"])
        self.assertEqual(set(report["models"]),{"gfs","ifs"})
        self.assertEqual(report["stations_in_sample"],4918)
        self.assertGreaterEqual(len(report["studies"]),9)
        self.assertEqual(report["research_gates"]["15"],"attribution experiments not qualified")
        self.assertIn("no private memory or visitor job dispatch",report["research_gates"]["18"])
        self.assertIn("continuous ingestion is not active",report["research_gates"]["20"])
    def test_model_origin_and_common_time(self):
        m=public_manifest()["models"]
        self.assertEqual(m["gfs"]["valid_utc"],m["ifs"]["valid_utc"])
        self.assertEqual(m["gfs"]["grid"],m["ifs"]["grid"])
        self.assertEqual(len(m["ifs"]["source_sha256"]),64)
    def test_verified_climate_pilot_is_not_independent(self):
        result=hadcrut_verified_pilot()
        self.assertFalse(result["independent_reconstruction"])
        self.assertFalse(result["causal_attribution"])
        self.assertEqual(len(result["rows"]),2)
        self.assertAlmostEqual(result["rows"][1]["analysis"]["slope_c_per_decade"],0.2072271)
    def test_no_unqualified_records(self):
        with self.assertRaises(ValueError):
            model_catalog({"status":"planned","summary":{},"manifest":{}})
        with self.assertRaises(ValueError):
            study_registry("id\tstatus\nS01\tplanned")
    def test_paired_metrics(self):
        x=paired_comparison([1,2,3],[2,3,4],[1,2,4],[1,1,1])
        self.assertEqual(x["n"],3)
        self.assertLess(x["gfs"]["rmse"],x["ifs"]["rmse"])
    def test_mismatched_and_missing_rejected(self):
        with self.assertRaises(ValueError):
            paired_comparison([1,2],[3],[1,2],[1,1])
        with self.assertRaises(ValueError):
            paired_comparison([1,None],[3,4],[1,2],[1,1])

if __name__=="__main__":
    unittest.main()

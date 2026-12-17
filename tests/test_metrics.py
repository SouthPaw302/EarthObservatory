import unittest
import math
from earthobs.metrics import area_mean,cell_area_weight,rebase,trend,forecast_scores,crps

class MetricsTests(unittest.TestCase):
    def test_global_area(self):
        self.assertAlmostEqual(sum(cell_area_weight(a,a+30,60) for a in range(-90,90,30) for _ in range(6)),4*math.pi)
    def test_latitude_weight(self):
        self.assertLess(cell_area_weight(60,90,30),cell_area_weight(0,30,30))
    def test_invalid_bounds(self):
        with self.assertRaises(ValueError): cell_area_weight(30,10,1)
    def test_missing_mask(self):
        self.assertEqual(area_mean([2,None],[1,3])["mean"],None)
        self.assertEqual(area_mean([2,None],[1,3],.2),{"mean":2,"coverage":.25})
    def test_weighted_mean(self):
        self.assertAlmostEqual(area_mean([0,4],[1,3])["mean"],3)
    def test_nan_rejected(self):
        with self.assertRaises(ValueError): area_mean([float("nan")],[1])
    def test_zero_weight_rejected(self):
        with self.assertRaises(ValueError): area_mean([1],[0])
    def test_baseline_invariance(self):
        s={y:0.03*(y-1900)+.1*math.sin(y) for y in range(1900,2026)}
        a=rebase(s,1961,1990); b=rebase(s,1991,2020)
        self.assertAlmostEqual(sum(a[y] for y in range(1961,1991)),0)
        self.assertAlmostEqual(trend(a,1979,2025)["slope_per_decade"],trend(b,1979,2025)["slope_per_decade"])
    def test_linear_trend(self):
        s={y:.02*(y-1900) for y in range(1900,1950)}
        r=trend(s,1900,1949)
        self.assertAlmostEqual(r["slope_per_decade"],.2)
        self.assertAlmostEqual(r["hac_se_per_decade"],0)
    def test_hac_nonzero(self):
        s={y:.02*(y-1900)+math.sin(y/3) for y in range(1900,1950)}
        self.assertGreater(trend(s,1900,1949)["hac_se_per_decade"],0)
        self.assertNotAlmostEqual(trend(s,1900,1949,1)["hac_se_per_decade"],trend(s,1900,1949,5)["hac_se_per_decade"])
    def test_missing_year(self):
        with self.assertRaises(ValueError): trend({2000:1,2002:2},2000,2004)
    def test_scores(self):
        r=forecast_scores([2,4],[1,2],[1,3],[0,0])
        self.assertAlmostEqual(r["bias"],1.75)
        self.assertAlmostEqual(r["mae"],1.75)
        self.assertAlmostEqual(r["rmse"],math.sqrt(3.25))
        self.assertAlmostEqual(r["acc"],1)
    def test_acc_undefined(self):
        self.assertIsNone(forecast_scores([0],[1],[1],[0])["acc"])
    def test_mismatched_forecast(self):
        with self.assertRaises(ValueError): forecast_scores([1],[1,2],[1])
    def test_crps(self):
        self.assertAlmostEqual(crps([2],1),1)
        self.assertAlmostEqual(crps([0,2],1),.5)
        self.assertAlmostEqual(crps([1,1],1),0)

if __name__=="__main__": unittest.main()

import copy
import unittest

from earthobs.monthly_comparison import MONTHS, PRESETS, build_comparison
from earthobs.simulation import canonical, compute, sha


def fixture():
    sources, sweeps = [], []
    for i, month in enumerate(MONTHS):
        source = {"month": month, "grid": [3, 3], "latitudes": [-2, 0, 2],
                  "longitudes": [0, 2, 4], "valid_cells": 8,
                  "values_c": [[12, None, 13], [11, 14 + i, 12], [11, 12, 15]]}
        runs = []
        raw_sha = sha(month.encode())
        for c, steps in PRESETS:
            scenario = {
                "source": {"month": month, "raw_sha256": raw_sha},
                "solver": "fixture",
                "classification": "numerical_scenario_not_prediction",
                "request": {"parameters": {"coefficient": c, "steps": steps}},
                "result": compute(source["values_c"], c, steps),
            }
            receipt = {
                "schema": "earthobs.simulation-receipt.v1",
                "input_sha256": sha(canonical(scenario["request"])),
                "output_sha256": sha(canonical(scenario)),
                "source_sha256": raw_sha,
                "classification": "scenario_not_observation",
            }
            runs.append((scenario, receipt, {}))
        sources.append(source)
        sweeps.append(runs)
    return sources, sweeps


class MonthlyComparisonTests(unittest.TestCase):
    def test_response_is_paired_and_not_subtraction_of_rms(self):
        s, runs = fixture()
        result = build_comparison(s, runs)
        first = result["comparisons"][0]
        self.assertEqual(first["paired_cells"], 8)
        self.assertEqual(first["runs"][1]["output_sha256"], runs[1][1][1]["output_sha256"])
        expected = []
        for jan, feb, ja, fb in zip(s[0]["values_c"], s[1]["values_c"],
                                   runs[0][1][0]["result"]["values_c"],
                                   runs[1][1][0]["result"]["values_c"]):
            expected.extend((d - b) - (c - a) for a, b, c, d in zip(jan, feb, ja, fb) if a is not None)
        diff = first["february_minus_january"]
        self.assertAlmostEqual(diff["rms_c"], (sum(x*x for x in expected)/8)**.5)
        self.assertAlmostEqual(diff["max_abs_c"], max(map(abs,expected)))
        self.assertAlmostEqual(diff["mean_c"], 0.)
        self.assertEqual(canonical(result), canonical(build_comparison(s, runs)))

    def test_refuses_coordinates_and_tampering(self):
        s, runs = fixture()
        changed = copy.deepcopy(s)
        changed[1]["longitudes"].reverse()
        with self.assertRaisesRegex(ValueError, "coordinates"):
            build_comparison(changed, runs)
        runs[1][1][0]["result"]["values_c"][0][0] = 44
        with self.assertRaisesRegex(ValueError, "unverified"):
            build_comparison(s, runs)

    def test_refuses_swapped_baselines_and_changed_ocean_mask(self):
        s, runs = fixture()
        with self.assertRaisesRegex(ValueError, "unverified"):
            build_comparison(s, [runs[0], [runs[0][0], *runs[1][1:]]])
        s[1]["values_c"][0][1], s[1]["values_c"][1][1] = 15, None
        for field, proof, _ in runs[1]:
            field["result"] = compute(s[1]["values_c"], **field["request"]["parameters"])
            proof["output_sha256"] = sha(canonical(field))
        with self.assertRaisesRegex(ValueError, "ocean masks differ"):
            build_comparison(s, runs)

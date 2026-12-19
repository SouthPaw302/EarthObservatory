"""Matched numerical responses to diffusion, not ENSO or climate attribution."""
from math import fsum, sqrt

from .simulation import verify

SCHEMA = "earthobs.monthly-response-comparison.v1"
MONTHS = ("2025-01", "2025-02")
PRESETS = ((0.0, 8), (0.06, 8), (0.12, 8))
CLASSIFICATION = "numerical_response_not_forecast_or_observed_change"
METHOD = "February response minus January response, each relative to its own zero-diffusion run; equal cell weights"


def _response(source, reference, case, coefficient, steps):
    ref, ref_receipt, _ = reference
    result, receipt, _ = case
    for field, proof, strength in ((ref, ref_receipt, 0.0), (result, receipt, coefficient)):
        if (not verify(field, proof) or field["source"]["month"] != source["month"]
                or field["classification"] != "numerical_scenario_not_prediction"
                or field["request"]["parameters"] != {"coefficient": strength, "steps": steps}):
            raise ValueError("mismatched or unverified scenario")
    if ref["source"] != result["source"] or ref["solver"] != result["solver"]:
        raise ValueError("comparison requires each month’s own baseline")
    values = []
    shape = source["grid"]
    fields = [source["values_c"], ref["result"]["values_c"], result["result"]["values_c"]]
    if any(len(grid) != shape[0] or any(len(row) != shape[1] for row in grid) for grid in fields):
        raise ValueError("unexpected scenario grid")
    for original_row, base_row, case_row in zip(*fields, strict=True):
        for original, a, b in zip(original_row, base_row, case_row, strict=True):
            if original != a or (a is None) != (b is None):
                raise ValueError("source or within-month mask changed")
            values.append(None if a is None else b - a)
    return values, {
        "month": source["month"],
        "source_sha256": receipt["source_sha256"],
        "baseline_sha256": ref_receipt["output_sha256"],
        "output_sha256": receipt["output_sha256"],
        "solver": result["solver"],
    }


def _stats(values):
    if not values:
        raise ValueError("empty paired sample")
    return {
        "mean_c": fsum(values) / len(values),
        "rms_c": sqrt(fsum(v * v for v in values) / len(values)),
        "max_abs_c": max(map(abs, values)),
    }


def build_comparison(sources, sweeps):
    if tuple(source["month"] for source in sources) != MONTHS or len(sweeps) != len(MONTHS):
        raise ValueError("expected the two approved months, in chronological order")
    if any(sources[0][key] != sources[1][key] for key in ("grid", "latitudes", "longitudes")):
        raise ValueError("coordinates differ; no remapping is admitted")
    if any(len(sweep) != len(PRESETS) for sweep in sweeps):
        raise ValueError("incomplete comparison sweep")
    comparisons = []
    for i, (strength, steps) in enumerate(PRESETS[1:], start=1):
        (a, start), (b, end) = [
            _response(source, runs[0], runs[i], strength, steps)
            for source, runs in zip(sources, sweeps, strict=True)
        ]
        if start["solver"] != end["solver"] or start["source_sha256"] == end["source_sha256"]:
            raise ValueError("comparison requires two sources and one solver")
        if any((x is None) != (y is None) for x, y in zip(a, b, strict=True)):
            raise ValueError("ocean masks differ; no imputation is admitted")
        paired = [(x, y) for x, y in zip(a, b, strict=True) if x is not None]
        if any(source["valid_cells"] != len(paired) for source in sources):
            raise ValueError("paired cell count does not match source")
        start.update(_stats([x for x, _ in paired]))
        end.update(_stats([y for _, y in paired]))
        comparisons.append({
            "parameters": {"coefficient": strength, "steps": steps},
            "grid": sources[0]["grid"],
            "paired_cells": len(paired),
            "runs": [start, end],
            "february_minus_january": _stats([y - x for x, y in paired]),
        })
    return {
        "schema": SCHEMA, "classification": CLASSIFICATION, "method": METHOD,
        "dataset": "NOAA ERSST v5", "dataset_doi": "10.7289/V5T72FNM",
        "units": "degC", "comparisons": comparisons,
    }

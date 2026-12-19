"""Bounded process execution and comparisons for the simulation studio."""
from concurrent.futures import ProcessPoolExecutor
from math import fsum, sqrt
from .experiments import run_batch
from .simulation import canonical, sha, verify


def _work(source_bytes, source, preset):
    return run_batch(source_bytes, source, [preset])[0]


def sweep(source_bytes, source, presets, workers):
    """Run independent, disjoint tasks across local CPU processes (not NeuralMesh)."""
    if type(workers) is not int or not 1 <= workers <= 3:
        raise ValueError("expected 1–3 local workers")
    if not 1 <= len(presets) <= 12 or len(set(presets)) != len(presets):
        raise ValueError("expected 1–12 distinct presets")
    if workers == 1:
        records = run_batch(source_bytes, source, presets)
    else:
        with ProcessPoolExecutor(max_workers=min(workers, len(presets))) as pool:
            records = [future.result() for future in
                       [pool.submit(_work, source_bytes, source, preset) for preset in presets]]
    receipts = []
    for record, (coefficient, steps) in zip(records, presets, strict=True):
        scenario, receipt, summary = record
        if (not verify(scenario, receipt) or receipt["source_sha256"] != sha(source_bytes)
                or scenario["request"]["parameters"] != {"coefficient": coefficient, "steps": steps}
                or summary["output_sha256"] != receipt["output_sha256"]):
            raise ValueError("worker result does not match its assigned experiment")
        receipts.append({"request_sha256": receipt["input_sha256"],
                         "scenario_sha256": receipt["output_sha256"]})
    return records, {"schema": "earthobs.studio-execution.v1",
                     "execution": "local_process_pool" if workers > 1 and len(presets) > 1 else "local_serial",
                     "worker_limit": min(workers, len(presets)), "tasks": receipts,
                     "source_sha256": sha(source_bytes), "receipt_set_sha256": sha(canonical(receipts))}


def difference(reference, candidate):
    """Paired numeric diagnostics against the zero-diffusion run, never forecast skill."""
    a, ar, _ = reference
    b, br, _ = candidate
    if not verify(a, ar) or not verify(b, br) or a["source"] != b["source"]:
        raise ValueError("comparison requires verified results from the identical source")
    if a["request"]["parameters"]["coefficient"] != 0:
        raise ValueError("comparison requires the zero-diffusion reference")
    delta = []
    for row_a, row_b in zip(a["result"]["values_c"], b["result"]["values_c"], strict=True):
        for x, y in zip(row_a, row_b, strict=True):
            if (x is None) != (y is None):
                raise ValueError("comparison mask changed")
            if x is not None:
                delta.append(y - x)
    if not delta:
        raise ValueError("empty paired sample")
    return {"reference_sha256": ar["output_sha256"], "paired_cells": len(delta),
            "mean_delta_c": fsum(delta) / len(delta),
            "rms_delta_c": sqrt(fsum(d*d for d in delta) / len(delta)),
            "max_abs_delta_c": max(map(abs, delta))}

"""Research-workspace read model: only evidence-backed claims, no fabricated scores."""
import csv
import io
import json
import math
from pathlib import Path
from earthobs.metrics import forecast_scores

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/"research/step06-evidence.json"
STUDIES=ROOT/"research/studies.tsv"

def model_catalog(evidence):
    if evidence.get("status") != "bounded_gate_pass" or evidence.get("replay") is None:
        raise ValueError("Unqualified evidence")
    info=evidence["summary"]
    manifest=evidence["manifest"]
    cycle=info["common_cycle"]
    valid=info["valid"]
    models={}
    for key,display,region in (("gfs","NOAA GFS","United States"),("ifs","ECMWF IFS","Europe")):
        model=info["models"][key]
        record=manifest["sources"][key]
        grid=model["grid"]
        if grid != [721,1440] or not record.get("raw_sha256") or not record.get("normalized_sha256"):
            raise ValueError("Scientific model evidence incomplete")
        models[key]={"name":display,"origin":region,"kind":"forecast","cycle_utc":cycle,
                     "valid_utc":valid,"grid":grid,"variable":"air temperature",
                     "units":"degC","min_c":model["min_c"],"max_c":model["max_c"],
                     "source_sha256":record["raw_sha256"],"normalized_sha256":record["normalized_sha256"],
                     "availability":"qualified historical sample"}
    return models

def paired_comparison(gfs,ifs,observed,weights):
    """Measured paired scores only; never infer forecast skill from extrema."""
    if not (len(gfs)==len(ifs)==len(observed)==len(weights)) or not gfs:
        raise ValueError("Paired grid and weights required")
    # forecast_scores enforces finite common-mask fields and valid weights.
    a=forecast_scores(gfs,observed,weights)
    b=forecast_scores(ifs,observed,weights)
    return {"gfs":a,"ifs":b,"n":len(gfs),"basis":"paired observations on identical grid and valid time"}

def study_registry(tsv_text):
    rows=list(csv.DictReader(io.StringIO(tsv_text),delimiter="\t"))
    if not rows or any(not row.get("id") or not row.get("url") or not row.get("status") for row in rows):
        raise ValueError("Incomplete study registry")
    return [{"id":r["id"],"study":r["study"],"url":r["url"],"status":r["status"],
             "replication":r["planned_replication"]} for r in rows]

def public_manifest():
    evidence=json.loads(EVIDENCE.read_text())
    studies=study_registry(STUDIES.read_text())
    return {"version":1,"release_stage":"bounded research, not an operational forecast service",
            "evidence":{"run":evidence["run"],"as_of_utc":evidence["manifest"]["as_of_utc"],
                        "common_cycle_utc":evidence["summary"]["common_cycle"],
                        "valid_utc":evidence["summary"]["valid"],
                        "replay":evidence["replay"]},
            "models":model_catalog(evidence),"stations_in_sample":evidence["summary"]["stations"],
            "countries_pending":["China","Russia"],
            "comparison":{"status":"metadata comparison only","skill_scores_available":False,
                          "reason":"Paired forecasts and matching observed verification fields are not published together"},
            "research_gates":{"11":"sample metadata available; paired skill not qualified",
               "12":"deterministic exploratory calculator, user-provided data",
               "13":"independent reconstruction not qualified",
               "14":"urbanization and adjustment study not qualified",
               "15":"attribution experiments not qualified",
               "16":"historical forecast scoring not qualified",
               "17":"replication registry only; no replications claimed",
               "18":"NeuralMesh passed one scoped live test; no private memory or visitor job dispatch",
               "19":"local checks only; production security and browser acceptance pending",
               "20":"public Netlify build verified for bundled data; continuous ingestion is not active"},
            "studies":studies,"hadcrut_pilot":hadcrut_verified_pilot()}

def hadcrut_verified_pilot():
    """Extract already qualified trend results from Step 03 closeout, not a new reconstruction."""
    import re
    record=(ROOT/"research/STEP03.md").read_text()
    rows=[]
    for line in record.splitlines():
        if not (line.strip().startswith("| 1901–2025 |") or line.strip().startswith("| 1979–2025 |")):
            continue
        cols=[part.strip() for part in line.strip().strip("|").split("|")]
        if len(cols) != 3:
            raise ValueError("HadCRUT pilot table schema: "+repr(cols))
        parsed=[]
        for col in cols[1:]:
            m=re.fullmatch(r"([0-9.]+) \[([0-9.]+), ([0-9.]+)\]",col)
            if not m:
                raise ValueError("Malformed pilot interval: "+repr(col))
            slope,lo,hi=map(float,m.groups())
            if not lo<=slope<=hi: raise ValueError("Inconsistent pilot interval")
            parsed.append({"slope_c_per_decade":slope,"conditional_ci95":[lo,hi]})
        rows.append({"period":cols[0],"analysis":parsed[0],"noninfilled":parsed[1],
                     "analysis_minus_noninfilled_c_per_decade":round(parsed[0]["slope_c_per_decade"]-parsed[1]["slope_c_per_decade"],7)})
    if len(rows)!=2:
        raise ValueError("Missing verified HadCRUT closeout")
    return {"kind":"shared-source conditional trend comparison",
            "products":"HadCRUT5 5.2.0.0 analysis vs non-infilled",
            "independent_reconstruction":False,"causal_attribution":False,
            "baseline":"1961–1990","method":"OLS slope, HAC lag 3 approximate interval",
            "evidence_url":"https://github.com/SouthPaw302/EarthObservatory/actions/runs/50175209377",
            "scope":"annual global summary; not independent station reconstruction","rows":rows}

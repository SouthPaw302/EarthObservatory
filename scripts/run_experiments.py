"""Owner run: execute a small certified source-backed parameter sweep."""
import argparse,json
from pathlib import Path
from scripts.domains_ingest import SOURCES,normalize
from scripts.history_ingest import fetch
from earthobs.simulation import sha,canonical
from earthobs.experiments import ExperimentLibrary,PARAMETERS,render_manifest
from earthobs.studio import sweep,difference

def load_qualified(month):
    key="ersst_"+month.replace("-","")
    if key not in SOURCES:raise ValueError("Unqualified source month")
    url,cap,*_=SOURCES[key]
    registry=json.loads(Path("research/step08-evidence.json").read_text())["sources"]
    raw=fetch(url,cap)
    if sha(raw)!=registry[key]["raw_sha256"]:raise ValueError("NOAA source digest mismatch")
    source=normalize(key,raw)
    return raw,source

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--month",default="2025-01")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--workers",type=int,choices=(1,2,3),default=1)
    a=p.parse_args()
    raw,source=load_qualified(a.month)
    result,execution=sweep(raw,source,PARAMETERS,a.workers)
    a.output.mkdir(parents=True,exist_ok=True)
    with ExperimentLibrary(a.output/"private-library") as library:
        for scenario,receipt,summary in result:
            library.add(scenario,receipt,summary)
        records=library.list()
        comparisons={r[1]["output_sha256"]:difference(result[0],r) for r in result}
        for summary in records:
            summary["comparison"]=comparisons[summary["output_sha256"]]
        (a.output/"variants.json").write_bytes(canonical({"schema":"earthobs.scenario-variants.v1","variants":[scenario for scenario,receipt,summary in result],"ids":[r[1]["output_sha256"] for r in result]}))
        # Stable artifact; no user-supplied paths in manifest.
        (a.output/"experiments.json").write_bytes(canonical(render_manifest(records)))
        (a.output/"execution.json").write_bytes(canonical(execution))
        # Canonical variants and receipts travel separately; no private index is published.
        (a.output/"scenario_receipts.json").write_bytes(canonical([r[1] for r in result]))
    print("QUALIFIED EXPERIMENT SWEEP",len(records))
if __name__=="__main__":main()

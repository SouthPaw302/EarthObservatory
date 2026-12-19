"""Owner run: execute a small certified source-backed parameter sweep."""
import argparse,json
from pathlib import Path
from scripts.domains_ingest import SOURCES,normalize
from scripts.history_ingest import fetch
from earthobs.simulation import sha,canonical
from earthobs.experiments import ExperimentLibrary,run_batch,render_manifest

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--month",default="2025-01")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    key="ersst_"+a.month.replace("-","")
    if key not in SOURCES:raise SystemExit("Unqualified source month")
    url,cap,*_=SOURCES[key]
    registry=json.loads(Path("research/step08-evidence.json").read_text())["sources"]
    raw=fetch(url,cap)
    if sha(raw)!=registry[key]["raw_sha256"]:raise ValueError("NOAA source digest mismatch")
    source=normalize(key,raw)
    result=run_batch(raw,source)
    a.output.mkdir(parents=True,exist_ok=True)
    with ExperimentLibrary(a.output/"private-library") as library:
        for scenario,receipt,summary in result:
            library.add(scenario,receipt,summary)
        records=library.list()
        (a.output/"variants.json").write_bytes(canonical({"schema":"earthobs.scenario-variants.v1","variants":[scenario for scenario,receipt,summary in result]}))
        # Stable artifact; no user-supplied paths in manifest.
        (a.output/"experiments.json").write_bytes(canonical(render_manifest(records)))
    print("QUALIFIED EXPERIMENT SWEEP",len(records))
if __name__=="__main__":main()

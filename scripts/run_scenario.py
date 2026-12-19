"""Owner-operated, source-verified SST scenario execution.

Downloads only the pinned source in EarthObservatory's own registry, verifies
the Step 08 raw byte digest, then stores separate scenario and receipt artifacts.
No user URL, shell, arbitrary path from a request or synthetic source fallback.
"""
import argparse,json,pathlib
from scripts.domains_ingest import SOURCES,normalize
from scripts.history_ingest import fetch
from earthobs.simulation import SCHEMA,sha,canonical,run,verify

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--month",default="2025-01")
    p.add_argument("--coefficient",type=float,default=0.12)
    p.add_argument("--steps",type=int,default=8)
    p.add_argument("--out",type=pathlib.Path,required=True)
    args=p.parse_args()
    key="ersst_"+args.month.replace("-","")
    if key not in SOURCES:raise SystemExit("Month not in qualified Step 08 source registry")
    url,cap,*_=SOURCES[key]
    evidence=json.loads(pathlib.Path("research/step08-evidence.json").read_text())["sources"][key]
    raw=fetch(url,cap)
    if sha(raw)!=evidence["raw_sha256"]:raise ValueError("NOAA source changed since qualified revision")
    source=normalize(key,raw)
    request={"schema":SCHEMA,"operation":"masked_diffusion_experiment","source_sha256":sha(raw),
             "period":args.month,"parameters":{"coefficient":args.coefficient,"steps":args.steps}}
    obj,receipt=run(request,raw,source)
    if not verify(obj,receipt):raise ValueError("invalid generated receipt")
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"scenario.json").write_bytes(canonical(obj))
    (args.out/"receipt.json").write_bytes(canonical(receipt))
    # The scientific source isn't redistributed in this artifact.
    print("QUALIFIED SCENARIO",json.dumps({"period":args.month,"output_sha256":receipt["output_sha256"],
       "valid_cells":obj["result"]["valid_cells"],"scenario_only":True},sort_keys=True))
if __name__=="__main__":main()

"""Owner-operated, source-verified SST scenario execution.

Downloads only the pinned source in EarthObservatory's own registry, verifies
the Step 08 raw byte digest, then stores separate scenario and receipt artifacts.
No user URL, shell, arbitrary path from a request or synthetic source fallback.
"""
import argparse,json,math,pathlib,re
from scripts.domains_ingest import SOURCES,normalize
from scripts.history_ingest import fetch
from earthobs.simulation import SCHEMA,sha,canonical,run,verify,validate_request
from earthobs.experiments import run_batch
from earthobs.studio import difference

def load_recipe(path):
    if path.stat().st_size>65536:
        raise ValueError("browser recipe exceeds size limit")
    data=json.loads(path.read_bytes())
    if (not isinstance(data,dict) or set(data)!={"schema","solver","classification","execution","source","parameters","diagnostics","field_sha256"}
            or data["schema"]!="earthobs.browser-experiment.v1" or data["solver"]!="earthobs.godot_masked_diffusion.v1"
            or data["classification"]!="numerical_scenario_not_prediction" or data["execution"]!="local_godot_wasm"):
        raise ValueError("unexpected browser recipe")
    source=data["source"]
    if not isinstance(source,dict) or set(source)!={"name","month","sha256","units"} or source["name"]!="NOAA ERSST v5" or source["units"]!="degC":
        raise ValueError("unexpected browser source")
    fingerprint=data["field_sha256"]
    if not isinstance(fingerprint,str) or not re.fullmatch("[a-f0-9]{64}",fingerprint):
        raise ValueError("invalid browser field digest")
    validate_request({"schema":SCHEMA,"operation":"masked_diffusion_experiment","source_sha256":source["sha256"],
                      "period":source["month"],"parameters":data["parameters"]})
    if data["parameters"]["steps"]>32:
        raise ValueError("browser recipe exceeds 32 iterations")
    return data


def verify_recipe(recipe, raw, source, result, receipt):
    baseline=run_batch(raw,source,[(0.0,1)])[0]
    check=difference(baseline,(result,receipt,{}))
    reported=recipe["diagnostics"]
    if not isinstance(reported,dict) or reported.get("valid_cells")!=check["paired_cells"]:
        raise ValueError("browser comparison cell count does not match replay")
    for key in ("rms_delta_c","max_abs_delta_c"):
        number=reported.get(key)
        if type(number) not in (int,float) or not math.isclose(number,check[key],rel_tol=1e-9,abs_tol=1e-9):
            raise ValueError("browser comparison diagnostics do not match replay")
    return {"schema":"earthobs.browser-replay.v1","browser_receipt_sha256":sha(canonical(recipe)),
            "python_scenario_sha256":receipt["output_sha256"],"source_sha256":receipt["source_sha256"],
            "comparison":check,"verified":"paired_diagnostic_parity_1e-9_not_cross_runtime_byte_identity"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--month",default="2025-01")
    p.add_argument("--coefficient",type=float,default=0.12)
    p.add_argument("--steps",type=int,default=8)
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--recipe",type=pathlib.Path,help="Replay a downloaded browser experiment")
    args=p.parse_args()
    recipe=load_recipe(args.recipe) if args.recipe else None
    if recipe:
        args.month=recipe["source"]["month"]
        args.coefficient=recipe["parameters"]["coefficient"]
        args.steps=recipe["parameters"]["steps"]
    key="ersst_"+args.month.replace("-","")
    if key not in SOURCES:raise SystemExit("Month not in qualified Step 08 source registry")
    url,cap,*_=SOURCES[key]
    evidence=json.loads(pathlib.Path("research/step08-evidence.json").read_text())["sources"][key]
    raw=fetch(url,cap)
    if sha(raw)!=evidence["raw_sha256"]:raise ValueError("NOAA source changed since qualified revision")
    if recipe and recipe["source"]["sha256"]!=sha(raw):
        raise ValueError("browser recipe source does not match the verified source")
    source=normalize(key,raw)
    request={"schema":SCHEMA,"operation":"masked_diffusion_experiment","source_sha256":sha(raw),
             "period":args.month,"parameters":{"coefficient":args.coefficient,"steps":args.steps}}
    obj,receipt=run(request,raw,source)
    if not verify(obj,receipt):raise ValueError("invalid generated receipt")
    replay=verify_recipe(recipe,raw,source,obj,receipt) if recipe else None
    args.out.mkdir(parents=True,exist_ok=True)
    if replay:
        (args.out/"browser-replay.json").write_bytes(canonical(replay))
    (args.out/"scenario.json").write_bytes(canonical(obj))
    (args.out/"receipt.json").write_bytes(canonical(receipt))
    # The scientific source isn't redistributed in this artifact.
    print("QUALIFIED SCENARIO",json.dumps({"period":args.month,"output_sha256":receipt["output_sha256"],
       "valid_cells":obj["result"]["valid_cells"],"scenario_only":True},sort_keys=True))
if __name__=="__main__":main()

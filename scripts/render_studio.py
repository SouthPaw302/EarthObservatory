"""Render one allowlisted NOAA experiment using the real pinned GodRender runtime."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from earthobs.simulation import canonical, sha, verify

PIN="794f891e87d560ffd22c67d5b6b879a8c5592407"
ROOT=Path(__file__).resolve().parents[1]

def render(engine, science, series, out, replay=None):
    engine=engine.resolve()
    if subprocess.check_output(["git","-C",str(engine),"rev-parse","HEAD"], text=True).strip()!=PIN:
        raise ValueError("GodRender must be checked out at the reviewed revision")
    if replay:
        scenario=json.loads((replay/"scenario.json").read_bytes())
        receipt=json.loads((replay/"receipt.json").read_bytes())
        browser_proof=json.loads((replay/"browser-replay.json").read_bytes())
        if browser_proof.get("python_scenario_sha256")!=receipt["output_sha256"]:
            raise ValueError("replay receipt does not match exported scenario")
    else:
        raw=json.loads((science/"variants.json").read_bytes())
        receipts=json.loads((science/"scenario_receipts.json").read_bytes())
        pairs=list(zip(raw["variants"],receipts,strict=True))
        scenario,receipt=next((s,r) for s,r in pairs if s["request"]["parameters"]=={"coefficient":0.12,"steps":8})
    if not verify(scenario,receipt) or scenario["classification"]!="numerical_scenario_not_prediction":
        raise ValueError("scenario provenance check failed")
    series_data=json.loads(series.read_bytes())
    frame=next(f for f in series_data["frames"] if f["month"]==scenario["source"]["month"])
    if (frame["raw_sha256"]!=receipt["source_sha256"] or series_data["units"]!="degC"
            or series_data["valid_cells"]!=10988 or len(series_data["latitudes"])!=89
            or len(series_data["longitudes"])!=180):
        raise ValueError("coordinate grid does not match the qualified source")
    original=frame["values_c"]
    values=scenario["result"]["values_c"]
    if [(x is None) for row in original for x in row]!=[(x is None) for row in values for x in row]:
        raise ValueError("source and scenario masks differ")
    coords={"dataset":"NOAA ERSST v5","units":"degC","valid_cells":10988,
            "latitudes":series_data["latitudes"],"longitudes":series_data["longitudes"],"frames":[frame]}
    sys.path.insert(0,str(engine))
    from render.godrender_runtime import SCHEMA, render_one
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        project=root/"projects"/"earth-observatory"/"godot"
        project.mkdir(parents=True)
        # Explicit scene dependency closure; the NOAA shot does not use Gaia data.
        scene_files = ("project.godot", "earth.tscn", "earth.gd", "live_diffusion.gd",
                       "navigator/space.gd", "navigator/globe.gdshader", "navigator/stars.gdshader",
                       "navigator/terrain.gd")
        for name in scene_files:
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "godot" / name, target)
        scene_hashes = {name: sha((project / name).read_bytes()) for name in scene_files}
        (project/"sst_series.json").write_bytes(canonical(coords))
        (root/"scenario.json").write_bytes(canonical(scenario))
        (root/"coordinates.json").write_bytes(canonical(coords))
        shot={"id":"earth-studio-orbit","mode":"godot","scene":"projects/earth-observatory/godot/earth.tscn",
              "seconds":2,"fx_ids":[],
              "godot_inputs":{"source":{"path":"scenario.json","sha256":receipt["output_sha256"]},
                              "clean":{"path":"coordinates.json","sha256":sha(canonical(coords))}},
              "godot_parameters":{"classification":"numerical_scenario_not_prediction"}}
        result=render_one({"schema":SCHEMA,"fps":24,"width":960,"height":540,"shots":[shot]},shot,root,out,scene_root=root)
        if (result.get("source_main_sha")!=PIN or result.get("frames")!=48 or not result.get("godot_pre_fx_moving_frames")
                or result.get("source_sha256")!=receipt["output_sha256"]):
            raise ValueError("GodRender did not attest the source-bound moving shot")
        evidence={"schema":"earthobs.studio-render.v1","science":receipt,"scene_sha256":scene_hashes,
                  "render":result,"classification":"numerical_scenario_not_prediction",
                  "human_visual_approval":False}
        if replay:
            evidence["browser_replay"]=browser_proof
        (out/"studio-render.json").write_bytes(canonical(evidence))
        return evidence

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("godrender","science","series","output"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--replay",type=Path,help="Verified replay directory from run_scenario --recipe")
    a=parser.parse_args()
    print(json.dumps(render(a.godrender,a.science,a.series,a.output,a.replay),sort_keys=True))

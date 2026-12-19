"""Render handoff with source-byte and scenario receipts; not render execution."""
import hashlib,json,pathlib,sys
from earthobs.simulation import canonical,verify,sha
def package(scenario_path,receipt_path,destination):
    src=pathlib.Path(scenario_path);rec=pathlib.Path(receipt_path)
    if not src.is_file() or src.stat().st_size>25_000_000:raise ValueError("missing or large scenario")
    obj=json.loads(src.read_bytes());receipt=json.loads(rec.read_bytes())
    if not verify(obj,receipt):raise ValueError("scenario receipt failed")
    if obj["classification"]!="numerical_scenario_not_prediction":raise ValueError("not an experimental scenario")
    dest=pathlib.Path(destination);dest.mkdir(parents=True,exist_ok=True)
    bundle={"schema":"earthobs.renderer-handoff.v1","domain":"earth",
      "scene_type":"scientific_scalar_field","coordinate_system":"geographic_WGS84_grid",
      "period":obj["source"]["month"],"values_units":"degC",
      "scientific_class":"numerical_scenario_not_prediction",
      "input_digest":receipt["source_sha256"],"scenario_digest":receipt["output_sha256"],
      "engine_choice":["Godot4","GodRender"],"render_is_evidence":False,
      "source_engine":{"name":"EarthObservatory","operation":obj["solver"]},
      "render_status":"unrendered","provenance":"receipt.json"}
    (dest/"handoff.json").write_bytes(canonical(bundle))
    return bundle
if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("Usage: python -m scripts.render_handoff SCENARIO RECEIPT OUTPUT_DIR")
    print(json.dumps(package(*sys.argv[1:]),sort_keys=True))

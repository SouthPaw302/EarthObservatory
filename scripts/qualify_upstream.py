"""Smoke test real upstream APIs at pinned commits; never promote synthetic output."""
import json,pathlib,sys,tempfile,hashlib
from pathlib import Path

def main(possibly_root,godrender_root):
    p=Path(possibly_root).resolve();g=Path(godrender_root).resolve()
    if not (p/"possibly/navigator.py").is_file() or not (g/"render/native_scene_inputs.py").is_file():
        raise ValueError("Pinned engines missing")
    # Use actual PossiblyEngine navigator snapshot in synthetic terrain domain.
    sys.path.insert(0,str(p))
    from possibly.navigator import snapshot
    from possibly.store import Store
    with tempfile.TemporaryDirectory() as scratch:
        scratch=Path(scratch)
        with Store(scratch/"navigator.sqlite") as store:
            result=snapshot(store,"terrain",candidate=0,limit=8)
        if result.get("schema")!="possibly.navigator.v1" or result["domain"]!="terrain":
            raise ValueError("Invalid upstream PossiblyEngine result")
        # This upstream data is explicitly synthetic and cannot become Earth data.
        if "synthetic" not in result["description"].lower():
            raise ValueError("Expected synthetic demonstration")
        sys.path.insert(0,str(g))
        from render.native_scene_inputs import prepare
        asset=scratch/"scene-data.json";asset.write_text(json.dumps({"source":"synthetic-bridge-smoke","schema":result["schema"]}))
        digest=hashlib.sha256(asset.read_bytes()).hexdigest()
        (scratch/"godrender").mkdir()
        handoff,config,spatial=prepare({"godot_inputs":{"source":{"path":"scene-data.json","sha256":digest}},
                                "godot_parameters":{"fixture_only":True}},
                                scratch,scratch/"godrender")
        assert handoff.is_file() and config["hashes"]["source"]==digest and not spatial
        print(json.dumps({"possibly":{"status":"verified_synthetic_smoke","schema":result["schema"]},
                          "godrender":{"status":"input_staging_only","digest":digest},
                          "scientific_simulation_qualified":False},sort_keys=True))
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("Usage: python -m scripts.qualify_upstream POSSIBLY_ROOT GODRENDER_ROOT")
    main(sys.argv[1],sys.argv[2])

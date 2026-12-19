"""Build read-only, qualified research manifest for the Netlify static workspace."""
import json,pathlib
from earthobs.comparison import public_manifest
manifest=public_manifest()
target=pathlib.Path("web/research.json")
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(json.dumps(manifest,sort_keys=True,separators=(",",":"))+"\n")
print("RESEARCH WORKSPACE MANIFEST PASS",len(manifest["models"]),len(manifest["studies"]))

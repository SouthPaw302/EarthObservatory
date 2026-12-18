import json,pathlib,hashlib
from scripts.domains_ingest import SOURCES,normalize
from scripts.history_ingest import fetch
key="ersst_202501"
url,cap,*_=SOURCES[key]
raw=fetch(url,cap)
expected=json.loads(pathlib.Path("research/step08-evidence.json").read_text())["sources"][key]["raw_sha256"]
assert hashlib.sha256(raw).hexdigest()==expected,"source revision changed"
obj=normalize(key,raw)
obj["source"]=url
obj["sha256"]=expected
assert obj["valid_cells"]==10988
pathlib.Path("godot/sst.json").write_text(json.dumps(obj,allow_nan=False))
print("Verified SST cells:",obj["valid_cells"])

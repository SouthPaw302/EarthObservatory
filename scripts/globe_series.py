"""Produce a bounded, source-verified ERSST v5 timeline for Godot.

All 14 months originate from the qualified Step 08 manifest. A changed upstream
byte digest is a hard rejection for that month, not a silently changed result.
"""
import argparse,hashlib,json,pathlib
from scripts.domains_ingest import SOURCES,normalize,SST_MONTHS
from scripts.history_ingest import fetch

evidence=json.loads(pathlib.Path("research/step08-evidence.json").read_text())["sources"]
months=("1980-01","2000-01")+tuple(f"2025-{m:02d}" for m in range(1,13))
assert months==SST_MONTHS
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--month",choices=months,action="append",help="Export specified independently qualified months; repeat as needed")
parser.add_argument("--output",type=pathlib.Path,default=pathlib.Path("godot/sst_series.json"))
args=parser.parse_args()
if args.month:
    months=tuple(sorted(set(args.month)))
frames=[]
for month in months:
    key="ersst_"+month.replace("-","")
    url,cap,*_=SOURCES[key]
    raw=fetch(url,cap)
    digest=hashlib.sha256(raw).hexdigest()
    assert digest==evidence[key]["raw_sha256"], f"Changed provider data for {month}"
    obj=normalize(key,raw)
    assert obj["month"]==month and obj["valid_cells"]==10988
    assert len(obj["latitudes"])==89 and len(obj["longitudes"])==180
    assert obj["kind"]=="reconstruction" and obj["units"]=="degC"
    frames.append({"month":month,"values_c":obj["values_c"],"raw_sha256":digest,"source":url})
first=frames[0]["values_c"]
mask=[value is not None for row in first for value in row]
assert sum(mask)==10988
for frame in frames:
    assert [v is not None for row in frame["values_c"] for v in row]==mask,"Ocean mask changed"
output={"dataset":"NOAA ERSST v5","kind":"reconstruction","units":"degC",
        "latitudes":obj["latitudes"],"longitudes":obj["longitudes"],
        "valid_cells":10988,"frames":frames,"provenance":"research/step08-evidence.json"}
args.output.write_text(json.dumps(output,allow_nan=False,separators=(",",":")))
print("QUALIFIED ERSST FRAMES",len(frames),[f["month"] for f in frames])

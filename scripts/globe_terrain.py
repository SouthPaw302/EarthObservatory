"""Bounded NOAA ETOPO1 global elevation samples via ERDDAP."""
import csv,io,json,hashlib,pathlib,urllib.request,math
url="https://oceanwatch.aoml.noaa.gov/erddap/griddap/etopo360.csv?altitude%5B0:120:10800%5D%5B0:120:21480%5D"
# NOAA ETOPO1 ERDDAP grid: 1 arc-minute; stride 120 yields 2-degree samples.
for host in ("oceanwatch.aoml.noaa.gov","cwcgom.aoml.noaa.gov"):
    url=url.replace("oceanwatch.aoml.noaa.gov",host)
    try:
        with urllib.request.urlopen(url,timeout=120) as response:
            raw=response.read(4*1024*1024+1)
        break
    except (OSError,TimeoutError) as exc:
        print("Terrain endpoint failed:",host,exc)
else:
    raise RuntimeError("All NOAA endpoints failed")
assert len(raw)<=4*1024*1024
rows=list(csv.reader(io.StringIO(raw.decode())))
assert rows[0]==["latitude","longitude","altitude"],rows[:2]
assert rows[1][2] in ("m","meters","meter"),rows[1]
points=[]
for row in rows[2:]:
    lat,lon,z=map(float,row)
    assert -90<=lat<=90 and 0<=lon<=360
    if not math.isfinite(z) or z==32767:continue
    assert -12000<=z<=10000
    points.append([lat,lon,z])
assert len(rows[2:])==91*180
assert len(points)>10000 and len({(p[0],p[1]) for p in points})==len(points)
pathlib.Path("godot/terrain.json").write_text(json.dumps({"source":url,"dataset":"NOAA ETOPO1","units":"m","sha256":hashlib.sha256(raw).hexdigest(),"points":points},allow_nan=False))
print("Terrain samples:",len(points))

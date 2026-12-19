"""Build the bounded PO satellite archive from NASA GIBS. Requires Pillow.
Run only when deliberately preparing a source snapshot, not at site deploy time.
"""
import argparse
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

HOST = "https://gibs.earthdata.nasa.gov"
LAYER = "GOES-East_ABI_GeoColor"
BOUNDS = (-160, -70, 13, 75)
SIZE = (640, 536)
SIDE = 544
CENTER = (-74, 10)
TIMES = tuple(f"2026-12-18T15:{m}:00Z" for m in ("00", "20", "40"))
OUTPUT = Path(__file__).resolve().parents[1] / "web/weather-assets"

def source_url(stamp):
    return HOST + "/wms/epsg4326/best/wms.cgi?" + urlencode({
        "SERVICE":"WMS", "VERSION":"1.1.1", "REQUEST":"GetMap",
        "LAYERS":LAYER, "STYLES":"", "SRS":"EPSG:4326",
        "BBOX":",".join(map(str,BOUNDS)), "WIDTH":SIZE[0], "HEIGHT":SIZE[1],
        "FORMAT":"image/jpeg", "TIME":stamp,
    })

def source_data(stamp):
    url = source_url(stamp)
    with urlopen(Request(url, headers={"User-Agent":"PlanetaryOverwatch archive (source: NOAA via NASA GIBS)"}), timeout=30) as response:
        if urlparse(response.url).hostname != "gibs.earthdata.nasa.gov" or response.headers.get_content_type() != "image/jpeg":
            raise ValueError("Not a NASA GIBS JPEG response")
        raw = response.read(900_001)
    if len(raw) < 1024 or len(raw) > 900_000:
        raise ValueError("Unexpected source image size")
    with Image.open(BytesIO(raw)) as image:
        if image.format != "JPEG" or image.size != SIZE:
            raise ValueError("Unexpected source image format or dimensions")
        rgb = image.convert("RGB")
        if sum(max(channel)-min(channel) for channel in rgb.getextrema()) < 75:
            raise ValueError("No usable variance in upstream scene")
    return (stamp, url, raw, rgb)

def projection():
    """Map output-pixel centers through inverse orthographic to WGS84."""
    lon0, lat0 = map(math.radians,CENTER)
    sin0, cos0 = math.sin(lat0), math.cos(lat0)
    x0,y0,x1,y1 = BOUNDS
    for py in range(SIDE):
        y = 1 - (py + .5) * 2 / SIDE
        for px in range(SIDE):
            x = (px + .5) * 2 / SIDE - 1
            r2 = x*x + y*y
            if r2 > 1:
                yield None
                continue
            z = math.sqrt(1-r2)
            lat = math.degrees(math.asin(max(-1,min(1,y*cos0+z*sin0))))
            lon = (math.degrees(lon0+math.atan2(x,z*cos0-y*sin0))+180)%360-180
            if not (x0 <= lon < x1 and y0 < lat <= y1):
                yield None
                continue
            yield (min(SIZE[0]-1,int((lon-x0)/(x1-x0)*SIZE[0])),
                   min(SIZE[1]-1,int((y1-lat)/(y1-y0)*SIZE[1])))

def build(out):
    with ThreadPoolExecutor(max_workers=3) as workers:
        received = list(workers.map(source_data,TIMES))
    if len(set(hashlib.sha256(row[2]).digest() for row in received)) != len(TIMES):
        raise ValueError("Identical source images; timestamps are not qualified")
    meshes = list(projection())
    frames = []
    for i,(stamp,url,raw,source) in enumerate(received):
        projected = Image.new("RGB",(SIDE,SIDE))
        pixel = source.load()
        projected.putdata([pixel[p] if p is not None else (10,19,29) for p in meshes])
        candidate = BytesIO()
        projected.save(candidate,"WEBP",quality=87,method=6)
        payload = candidate.getvalue()
        sha = hashlib.sha256(payload).hexdigest()
        name = f"goes-{i+1}-{sha[:12]}.webp"
        frames.append({
            "utc":stamp, "source_url":url, "source_sha256":hashlib.sha256(raw).hexdigest(),
            "src":name, "sha256":sha, "bytes":len(payload),"dimensions":[SIDE,SIDE],
        })
        out.mkdir(parents=True,exist_ok=True)
        (out/name).write_bytes(payload)
    (out/"manifest.json").write_text(json.dumps({
        "schema":"earthobs.weather-archive.v1",
        "layer":LAYER,
        "provider":"NOAA/NESDIS/STAR via NASA GIBS",
        "credit_url":"https://www.earthdata.nasa.gov/data/tools/worldview",
        "archive":True,
        "projection":{"name":"Orthographic", "center_lon_lat":CENTER,"source_bbox_wgs84":BOUNDS,"source_dimensions":SIZE,"sampling":"nearest"},
        "frames":frames,
    },indent=2)+"\n",encoding="utf-8")

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=OUTPUT)
    build(p.parse_args().out)

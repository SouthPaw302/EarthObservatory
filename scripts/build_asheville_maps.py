#!/usr/bin/env python3
"""Normalize the bounded, archived Asheville OSM response for the companion map.

NAIP is a separate, already georeferenced source; checked by
capture_ortho() against the exact terrain crop before delivery.
"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

BOUNDS = (-82.56, 35.59, -82.55, 35.60)
OSM_SOURCE = "https://api.openstreetmap.org/api/0.6/map?" + urlencode({"bbox": ",".join(map(str, BOUNDS))})
OSM_CLASSES = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link",
               "secondary", "secondary_link", "tertiary", "tertiary_link", "residential", "unclassified",
               "living_street", "footway", "pedestrian", "path", "cycleway", "steps", "service"}
NAIP_ITEM = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/nc_m_3508228_ne_17_030_20250829"
PLACES = {"park", "square", "arts_centre", "museum", "gallery", "library", "theatre"}


def screen(x, y):
    west, south, east, north = BOUNDS
    return [round((x-west)/(east-west)*512, 1), round((north-y)/(north-south)*512, 1)]


def clip(a, b):
    """Liang-Barsky segment clipping in lon,lat coordinates."""
    west, south, east, north = BOUNDS
    dx, dy = b[0]-a[0], b[1]-a[1]
    first, last = 0.0, 1.0
    for p, q in ((-dx, a[0]-west),(dx, east-a[0]),(-dy, a[1]-south),(dy, north-a[1])):
        if p == 0:
            if q < 0:
                return None
        elif p < 0:
            first = max(first, q / p)
        else:
            last = min(last, q / p)
    if first >= last:
        return None
    return [screen(a[0]+dx*t,a[1]+dy*t) for t in (first,last)]


def safe_name(tags):
    return tags.get("name", "").strip()[:60]


def in_bounds(p):
    return BOUNDS[0] <= p[0] <= BOUNDS[2] and BOUNDS[1] <= p[1] <= BOUNDS[3]


def parse_osm(raw, snapshot):
    if len(raw) > 4_000_000 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("unexpected OSM XML")
    root = ET.fromstring(raw)
    if root.tag != "osm":
        raise ValueError("missing OSM document")
    bounds = root.find("bounds")
    if bounds is None or any(abs(float(bounds.attrib[k])-n)>1e-8 for k,n in zip(("minlon","minlat","maxlon","maxlat"),BOUNDS)):
        raise ValueError("OSM query extent mismatch")
    datetime.fromisoformat(snapshot.replace("Z","+00:00"))
    nodes = {}
    places = []
    for node in root.findall("node"):
        coord = float(node.attrib["lon"]), float(node.attrib["lat"])
        nodes[node.attrib["id"]] = coord
        tags = {t.attrib["k"]: t.attrib["v"] for t in node.findall("tag")}
        name = safe_name(tags)
        if name and in_bounds(coord) and any(v in PLACES for k,v in tags.items() if k in {"amenity","leisure","place","tourism"}):
            places.append({"name": name, "point": screen(*coord)})
    roads = []
    for way in root.findall("way"):
        tags = {t.attrib["k"]: t.attrib["v"] for t in way.findall("tag")}
        kind = tags.get("highway")
        if kind not in OSM_CLASSES or tags.get("access") in {"private","no"} or tags.get("service") in {"driveway","parking_aisle"}:
            continue
        if kind in {"footway","steps","path","cycleway","service"} and not safe_name(tags):
            continue # no unnamed alleys, sidewalks or walkways in this compact map
        coords = [nodes.get(ref.attrib["ref"]) for ref in way.findall("nd")]
        segs = [p for a,b in zip(coords,coords[1:]) if a is not None and b is not None and (p := clip(a,b))]
        if segs:
            roads.append({"class": kind, "name":safe_name(tags), "segments":segs})
    places.sort(key=lambda p:(p["name"],p["point"]))
    return {"schema":"earthobs.asheville-road-overlay.v1","bbox":BOUNDS,"crs":"EPSG:4326","size":512,
            "license":"ODbL-1.0","license_url":"https://opendatacommons.org/licenses/odbl/1-0/",
            "attribution":"© OpenStreetMap contributors","source":OSM_SOURCE,"retrieved_utc":snapshot,
            "source_sha256":hashlib.sha256(raw).hexdigest(),"roads":roads,"places":places[:100]}


def crop_receipt(data, image, source, snapshot):
    # gdalinfo for the exactly bounded, north-up GeoTIFF intermediate.
    west,south,east,north=BOUNDS
    target=[west,(east-west)/512,0,north,0,-(north-south)/512]
    scale=data.get("geoTransform",[])
    frame=data.get("coordinateSystem",{}).get("wkt","")
    if (len(scale)!=6 or any(abs(a-b)>1e-10 for a,b in zip(scale,target))
        or data.get("size")!=[512,512] or 'ID["EPSG",4326]' not in frame
        or [b.get("colorInterpretation") for b in data.get("bands",[])][:3]!=["Red","Green","Blue"]):
        raise ValueError("NAIP crop extent, CRS or bands differ")
    if not (b"\xff\xd8"==image[:2] and 20_000<=len(image)<=550_000):
        raise ValueError("NAIP does not look like a bounded JPEG export")
    datetime.fromisoformat(snapshot.replace("Z","+00:00"))
    return {"schema":"earthobs.asheville-naip.v1","bbox":BOUNDS,"crs":"EPSG:4326","width":512,"height":512,
            "filename":"asheville.jpg","sha256":hashlib.sha256(image).hexdigest(),"source":source,"retrieved_utc":snapshot,
            "credit":"USDA National Agriculture Imagery Program (NAIP), Microsoft Planetary Computer archive",
            "license":"U.S. public-domain imagery","acquisition_label":"August 29, 2025"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--osm",type=Path)
    parser.add_argument("--ortho-meta",type=Path)
    parser.add_argument("--ortho-jpg",type=Path)
    parser.add_argument("--retrieved-utc",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    if args.osm:
        normalized=parse_osm(args.osm.read_bytes(),args.retrieved_utc)
        (args.out/"roads.json").write_text(json.dumps(normalized,separators=(",",":"),ensure_ascii=False)+"\n",encoding="utf-8")
    if args.ortho_jpg and args.ortho_meta:
        image=args.ortho_jpg.read_bytes()
        receipt=crop_receipt(json.loads(args.ortho_meta.read_bytes()),image,NAIP_ITEM,args.retrieved_utc)
        (args.out/"asheville.jpg").write_bytes(image)
        (args.out/"imagery.json").write_text(json.dumps(receipt,separators=(",",":"))+"\n")


if __name__=="__main__":
    main()

"""Rebuild the bounded Asheville pilot from the checksum-verified archive."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
from zipfile import ZipFile

ARCHIVE = "20e8b364c3a5ac095275afb4ef8d876157efe57caf81ab05e3adfa2ee6e02dd9"
BBOX = [-82.56, 35.59, -82.55, 35.60]
SOURCE = "3d41053feb56f2941c7820f9cd1b24011c59998c9dff23799eada053c346db4a"
EDGE = 41


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dumps(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def heights(archive):
    if digest(archive.read_bytes()) != ARCHIVE:
        raise ValueError("Not the pinned PossiblyEngine SRTM archive")
    with ZipFile(archive) as zipped:
        result = json.loads(zipped.read("result.json"))
        rows = json.loads(zipped.read("samples.json"))
    if result["bbox"] != BBOX or result["download"]["sha256"] != SOURCE or len(rows) != EDGE**2:
        raise ValueError("Unexpected SRTM source, bounds, or grid")
    values = []
    pixels = {}
    for idx, row in enumerate(rows):
        iy, ix = divmod(idx, EDGE)
        lon, lat = BBOX[:2]
        if abs(row["lon"] - (lon + ix*.00025)) > 1e-8 or abs(row["lat"] - (lat + iy*.00025)) > 1e-8:
            raise ValueError("Unsupported grid alignment")
        value = row["height_m"]
        if not isinstance(value, (float, int)) or not math.isfinite(value) or not 0 <= value < 9000:
            raise ValueError("Invalid elevation; this bounded product has no gaps")
        pixel = row["row"], row["col"]
        if pixels.setdefault(pixel, value) != value:
            raise ValueError("Conflicting source pixel")
        values.append(value)
    return values, len(pixels)


def mesh(values, stride):
    width = (EDGE - 1) // stride + 1
    positions, colors, normals, indices = [], [], [], []
    lo, hi = min(values), max(values)
    # Local east-up-north basis, km, fixed 3x vertical exaggeration.
    for iy in range(0, EDGE, stride):
        for ix in range(0, EDGE, stride):
            height = values[iy*EDGE + ix]
            t = (height-lo)/(hi-lo)
            positions.append(((ix-20)*.0278*math.cos(math.radians(35.595)),
                              (height-(hi+lo)/2)*.003, (20-iy)*.0278))
            dx = values[iy*EDGE + min(ix+stride, 40)] - values[iy*EDGE + max(ix-stride, 0)]
            dz = values[max(iy-stride,0)*EDGE+ix] - values[min(iy+stride,40)*EDGE+ix]
            normal = (-dx*.003/(.0452*stride), 1, -dz*.003/(.0556*stride))
            length = math.sqrt(sum(x*x for x in normal))
            normals.append(tuple(x/length for x in normal))
            colors.append((.09+.37*t, .21+.34*t, .14+.25*t))
    for y in range(width-1):
        for x in range(width-1):
            i = y*width+x
            indices.extend((i,i+1,i+width,i+1,i+width+1,i+width))
    blob, views, access = bytearray(), [], []
    def write(chunk, kind, count, component, target, bounds=None):
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(chunk), target=target))
        blob.extend(chunk)
        blob.extend(b"\0"*(-len(blob)%4))
        entry = dict(bufferView=len(views)-1, componentType=component, count=count, type=kind)
        if bounds:
            entry["min"], entry["max"] = bounds
        access.append(entry)

    write(b"".join(struct.pack("<3f", *v) for v in positions), "VEC3", len(positions), 5126, 34962,
          ([min(v[d] for v in positions) for d in range(3)], [max(v[d] for v in positions) for d in range(3)]))
    write(b"".join(struct.pack("<3f", *v) for v in colors), "VEC3", len(colors), 5126, 34962)
    write(b"".join(struct.pack("<3f", *v) for v in normals), "VEC3",len(normals),5126,34962)
    write(struct.pack(f"<{len(indices)}H",*indices), "SCALAR", len(indices), 5123, 34963)
    document = dict(asset={"version":"2.0"}, scene=0, scenes=[{"nodes":[0]}], nodes=[{"mesh":0}],
                    meshes=[{"primitives":[{"attributes":{"POSITION":0,"COLOR_0":1,"NORMAL":2},"indices":3}]}],
                    accessors=access, bufferViews=views, buffers=[{"byteLength":len(blob)}])
    raw = dumps(document)
    raw += b" "*(-len(raw)%4)
    return (struct.pack("<4sII", b"glTF", 2, 28+len(raw)+len(blob)) +
            struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(blob),b"BIN\0")+blob)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=Path("godot/navigator/terrain"))
    args = parser.parse_args()
    values, unique = heights(args.archive)
    args.out.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for label, stride in (("near",1),("far",4)):
        data = mesh(values, stride)
        name = label+".glb.bin"
        (args.out/name).write_bytes(data)
        outputs[name] = {"sha256":digest(data),"bytes":len(data),"triangles":2*(40//stride)**2}
    (args.out/"tile.json").write_bytes(dumps(dict(schema="earthobs.terrain-tile.v1", bbox=BBOX,
        dataset="NASA JPL SRTMGL1.003 via OpenTopography", citation="https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003",
        vertical="EGM96 orthometric", horizontal="WGS84", source_sha256=SOURCE, archive_sha256=ARCHIVE,
        height_range_m=[min(values),max(values)], requested_samples=len(values), distinct_source_pixels=unique,
        relief_exaggeration=3, material="illustrative elevation colors, not imagery", outputs=outputs))+b"\n")

if __name__ == "__main__":
    main()

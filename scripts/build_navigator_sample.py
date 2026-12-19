"""Project a small ESA-licensed public DR3 sample from the existing read-only checkpoint.

No external downloads. No original DB, private paths, or archive metadata enter the viewer.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sqlite3

from earthobs.simulation import canonical

CHECKPOINT = "6b645d25aa41d12b3d4ea3d6e7deed91e86f6d6e0858106a3b86307dfe2f6995"
PUBLIC_COLUMNS = ("ra", "dec", "parallax", "parallax_error", "magnitude")
LICENSE = "CC-BY-NC-3.0-IGO"


def sample(db):
    with db.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != CHECKPOINT:
            raise ValueError("unapproved checkpoint bytes")
    with sqlite3.connect(db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as reader:
        digest, content = reader.execute(
            "SELECT r.digest,r.data FROM active a JOIN revisions r ON a.digest=r.digest WHERE a.layer_key='gaia-dr3'"
        ).fetchone()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError("corrupt source layer")
    layer = json.loads(content)
    origin = layer["source"]
    if (len(layer["rows"]) != 1024 or origin["license"] != LICENSE
            or origin["locator"] != "https://gea.esac.esa.int/tap-server/tap/sync"):
        raise ValueError("Gaia layer not approved for the research preview")
    candidates = []
    for row in layer["rows"]:
        values = row["values"]
        try:
            ra, dec, p, err, g = [float(values[k]) for k in PUBLIC_COLUMNS]
        except (KeyError, ValueError, TypeError):
            continue
        if all(map(math.isfinite, (ra, dec, p, err, g))) and 0 <= ra < 360 and -90 <= dec <= 90 and 0 < err < p:
            ident = row["id"]
            if ident.isascii() and ident.isdigit() and len(ident) <= 19 and float(values["epoch"]) == 2016:
                candidates.append([ident, ra, dec, p, err, g])
    cells = {}
    for record in sorted(candidates, key=lambda r: (r[-1], r[0])):
        key = (int(record[1] // 18), int((record[2] + 90) // 12))
        bucket = cells.setdefault(key, [])
        if len(bucket) < 2:
            bucket.append(record)
    stars = sorted((s for rows in cells.values() for s in rows), key=lambda r: (r[-1], r[0]))[:256]
    if not 64 <= len(stars) <= 256 or len(set(r[0] for r in stars)) != len(stars):
        raise ValueError("insufficient unique data")
    focus = max(stars, key=lambda r: r[4] / r[3])[0]
    return {"schema":"earthobs.navigator-gaia.v1","epoch":2016,"frame":"ICRS",
            "license":LICENSE,"attribution":"ESA / Gaia / DPAC","source_sha256":origin["content_sha256"],
            "focus_id":focus,"columns":["source_id", *PUBLIC_COLUMNS],"stars":stars}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_bytes(canonical(sample(args.checkpoint)))

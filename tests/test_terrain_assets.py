import json
from pathlib import Path
import struct
import unittest

from scripts.build_terrain_tile import EDGE, digest, mesh


def glb(raw):
    magic, version, length, size, typename = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, length, typename) != (b"glTF",2,len(raw),b"JSON"):
        raise ValueError("Bad GLB envelope")
    return json.loads(raw[20:20+size]), raw[28+size:]


class TerrainAssets(unittest.TestCase):
    def test_mesh_reproducible_and_indices_legal(self):
        values = list(range(EDGE**2))
        for stride in (1,4):
            raw = mesh(values,stride)
            self.assertEqual(raw,mesh(values,stride))
            doc, payload = glb(raw)
            accessor = doc["accessors"][3]
            start = doc["bufferViews"][accessor["bufferView"]]["byteOffset"]
            count = accessor["count"]
            self.assertEqual(count, 6*(40//stride)**2)
            indices = struct.unpack_from(f"<{count}H",payload,start)
            self.assertEqual(max(indices),doc["accessors"][0]["count"]-1)

    def test_bundled_levels_attested_and_small(self):
        root = Path("godot/navigator/terrain")
        doc = json.loads((root/"tile.json").read_bytes())
        self.assertEqual(doc["distinct_source_pixels"],1369)
        self.assertEqual(doc["height_range_m"],[639,693])
        for name, entry in doc["outputs"].items():
            data = (root/name).read_bytes()
            self.assertEqual(digest(data),entry["sha256"])
            self.assertEqual(len(data),entry["bytes"])
            self.assertLess(len(data),85000)
            self.assertEqual(glb(data)[0]["accessors"][3]["count"]//3,entry["triangles"])

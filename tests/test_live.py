import datetime as dt,gzip,json,unittest
from earthobs.live import *
class LiveTests(unittest.TestCase):
    def test_cycle(self):
        now=utc("2026-12-17T22:00:00Z")
        self.assertEqual(iso(cycles(now)[0]),"2026-12-17T12:00:00Z")
    def test_gfs(self):
        self.assertEqual(gfs_range(b"1:0:d=2026121712:TMP:2 m above ground:6 hour fcst:\n2:123:d=2026121712:UGRD:10 m above ground:6 hour fcst:\n"),(0,122))
    def test_ifs(self):
        self.assertEqual(ifs_range(json.dumps({"param":"2t","levtype":"sfc","step":"6","_offset":5,"_length":8}).encode()),(5,12))
    def test_missing_field(self):
        with self.assertRaises(ValueError):gfs_range(b"1:0:d=x:TMP:surface:6 hour fcst:\n")
    def test_grib_envelope(self):
        with self.assertRaises(ValueError):check_grib(b"bad")
        check_grib(b"GRIB"+b"\x00\x00\x00\x02"+(20).to_bytes(8,"big")+b"7777")
    def test_metar(self):
        raw=gzip.compress(b"metadata\nstation_id,observation_time,latitude,longitude,temp_c\nKAAA,2026-12-17T21:30:00Z,35,-80,2\nKAAA,2026-12-17T21:45:00Z,35,-80,3\nKBBB,2026-12-17T15:00:00Z,36,-81,8\nKCCC,2026-12-17T21:00:00Z,36,-82,\n")
        r=metars(raw,utc("2026-12-17T22:00:00Z"))
        self.assertEqual(len(r["stations"]),1);self.assertEqual(r["stations"][0]["temperature_c"],3);self.assertEqual(r["rejected_rows"],2)
    def test_metar_missing_header(self):
        with self.assertRaises(ValueError):metars(gzip.compress(b"wrong"),utc("2026-12-17T22:00:00Z"))

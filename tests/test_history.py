import unittest
from earthobs.history import station,rss,station_inventory,STATIONS
def line(key,elem,value,flag=" "):
    return f"{key}202001{elem}"+(f"{value:5d} {flag}S"*31)+"\n"
class HistoryTests(unittest.TestCase):
    def test_midpoint(self):
        key=STATIONS[0];raw=(line(key,"TMAX",200)+line(key,"TMIN",100)).encode()
        r=station(raw,key);self.assertEqual(r["months"][0]["mean_extrema_midpoint_c"],15)
        self.assertEqual(r["months"][0]["paired_days"],31)
    def test_quality(self):
        key=STATIONS[0]
        with self.assertRaises(ValueError):station((line(key,"TMAX",200,"X")+line(key,"TMIN",100)).encode(),key)
    def test_duplicate(self):
        key=STATIONS[0]
        with self.assertRaises(ValueError):station((line(key,"TMAX",200)*2).encode(),key)
    def test_inverted(self):
        key=STATIONS[0]
        with self.assertRaises(ValueError):station((line(key,"TMAX",100)+line(key,"TMIN",200)).encode(),key)
    def test_rss(self):
        lines=["year mon -70.0/","82.5","---"]+[f"{y} {m} "+" ".join(["0.1"]*9) for y in range(1979,2026) for m in range(1,13)]
        self.assertEqual(len(rss("\n".join(lines).encode())["months"]),564)
        with self.assertRaises(ValueError):rss("\n".join(lines[:-1]).encode())
    def test_inventory_missing(self):
        with self.assertRaises(ValueError):station_inventory(b"")

    def test_explicit_empty_hold(self):
        key=STATIONS[0]
        self.assertEqual(station(line(key,"TMAX",200).encode(),key,allow_empty=True)["months"],[])

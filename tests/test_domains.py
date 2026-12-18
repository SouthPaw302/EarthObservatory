"""Synthetic unit fixtures only; hosted gate uses original provider bytes."""
import tempfile,unittest
from pathlib import Path
from earthobs.domains import sst,sunspots,seaice,paleo

def solar_fixture():
    return "\n".join(f"2000;{m};{2000+(m-.5)/12:.3f};30.1;2.1;12;1" for m in range(1,13)).encode()
def ice_fixture():
    return b"year,mo,source_dataset,region,extent,area\n2024,2,NSIDC-0051,N,14.2,11.1\n2025,2,NSIDC-0803,N,13.3,10.1\n"
def paleo_fixture():
    return ("## April-March 1961-1990\nYear\tCowtan & Way instrumental target\tFull ensemble median\tFull ensemble 2.5th percentile\tFull ensemble 97.5th percentile\tInstrumental filtered\tFiltered median\tFiltered lower\tFiltered upper\n"
            "1\tNA\t0.1\t-0.2\t0.3\tNA\tNA\tNA\tNA\n2\tNA\t0.2\t-0.1\t0.4\tNA\tNA\tNA\tNA\n3\t0.5\tNA\tNA\tNA\tNA\tNA\tNA\tNA\n").encode()
def grid_fixture(path,units="degree_C"):
    import netCDF4 as nc
    import numpy as np
    with nc.Dataset(path,"w") as ds:
        for name,size in (("time",1),("lev",1),("lat",89),("lon",180)):ds.createDimension(name,size)
        t=ds.createVariable("time","f8",("time",));t.units="days since 2025-01-01";t[:]=[0]
        ds.createVariable("lev","f8",("lev",))[:]=[0]
        ds.createVariable("lat","f8",("lat",))[:]=np.arange(-88,89,2)
        ds.createVariable("lon","f8",("lon",))[:]=np.arange(0,360,2)
        v=ds.createVariable("sst","f4",("time","lev","lat","lon"),fill_value=-999);v.units=units
        z=np.full((1,1,89,180),-999,dtype="f4");z[:,:,:,:120]=10;v[:]=z
    return Path(path).read_bytes()

class DomainsTests(unittest.TestCase):
    def test_solar_complete(self):
        o=sunspots(solar_fixture(),2000,2000);self.assertEqual(len(o["months"]),12);self.assertFalse(o["months"][0]["provisional"])
    def test_solar_missing(self):
        with self.assertRaises(ValueError):sunspots(solar_fixture().split(b"\n",1)[1],2000,2000)
    def test_solar_duplicate(self):
        with self.assertRaises(ValueError):sunspots(solar_fixture()+b"\n"+solar_fixture(),2000,2000)
    def test_ice_lineage(self):
        o=seaice(ice_fixture(),"N",2,2024,2025);self.assertEqual(o["months"][1]["source_dataset"],"NSIDC-0803")
    def test_ice_bad_area(self):
        with self.assertRaises(ValueError):seaice(ice_fixture().replace(b"10.1",b"20.0"),"N",2,2024,2025)
    def test_ice_wrong_hemisphere(self):
        with self.assertRaises(ValueError):seaice(ice_fixture(),"S",2,2024,2025)
    def test_paleo_target_separate(self):
        o=paleo(paleo_fixture(),1,2);self.assertEqual(len(o["years"]),2);self.assertEqual(o["instrumental_target_separate"][0]["year_ce"],3)
    def test_paleo_bad_interval(self):
        with self.assertRaises(ValueError):paleo(paleo_fixture().replace(b"-0.2",b"0.2"),1,2)
    def test_paleo_missing(self):
        with self.assertRaises(ValueError):paleo(paleo_fixture(),1,3)
    def test_sst_mask_and_timing(self):
        with tempfile.TemporaryDirectory() as d:
            raw=grid_fixture(str(Path(d)/"fixture.nc"));o=sst(raw,"2025-01")
            self.assertEqual(o["masked_grid_mean_c"],10)
            self.assertAlmostEqual(o["valid_fraction_of_native_grid_area"],2/3,places=5)
            self.assertIsNone(o["values_c"][0][-1])
            with self.assertRaises(ValueError):sst(raw,"2025-02")
    def test_sst_reject_units(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):sst(grid_fixture(str(Path(d)/"bad.nc"),"K"),"2025-01")

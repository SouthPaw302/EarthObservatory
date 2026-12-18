"""Download bounded real inputs, preserve raw bytes and independently replay."""
import argparse,datetime as dt,json,os,pathlib
from earthobs.archive import Archive
from earthobs.contracts import SourceReceipt,digest
from earthobs.domains import sst,sunspots,seaice,paleo
from earthobs.live import iso
from scripts.history_ingest import fetch,encoded

SST_MONTHS=("1980-01","2000-01")+tuple(f"2025-{m:02d}" for m in range(1,13))
SOURCES={}
for month in SST_MONTHS:
    key="ersst_"+month.replace("-","")
    SOURCES[key]=(f"https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/netcdf/ersst.v5.{month.replace('-','')}.nc",2*1024**2,"reconstruction","degC","ERSST v5","NOAA NCEI, DOI 10.7289/V5T72FNM; cite and retain provider terms",month)
SOURCES["silso"]=("https://www.sidc.be/SILSO/DATA/SN_m_tot_V2.0.csv",1024**2,"observation","dimensionless","SILSO v2.0","WDC-SILSO Royal Observatory of Belgium, DOI 10.24414/qnza-ac80, CC BY-NC 4.0","monthly sunspot index, 1749-2025")
for hemisphere,region in (("N","north"),("S","south")):
    for month in (2,9):
        key=f"ice_{hemisphere}_{month:02d}"
        SOURCES[key]=(f"https://noaadata.apps.nsidc.org/NOAA/G02135/{region}/monthly/data/{hemisphere}_{month:02d}_extent_v4.0.csv",256*1024,"retrieval","million km2","G02135 v4.0","Fetterer et al. 2025 NSIDC DOI 10.7265/a98x-0f50; required citation",f"{hemisphere} month {month}, 1979-2025")
SOURCES["pages2k"]=("https://www.ncei.noaa.gov/pub/data/paleo/pages2k/neukom2019temp/recons/Full_ensemble_median_and_95pct_range.txt",1024**2,"proxy","degC anomaly","PAGES2k 2019 ensemble summary","Neukom et al. 2019 DOI 10.25921/tkxp-vn12; cite; redistribution review","1-2000 CE")
def normalize(key,raw):
    if key.startswith("ersst_"):return sst(raw,SOURCES[key][-1])
    if key=="silso":return sunspots(raw)
    if key.startswith("ice_"):
        _,h,m=key.split("_");return seaice(raw,h,int(m))
    if key=="pages2k":return paleo(raw)
    raise ValueError("unknown source")
def summary(obj):
    if "grid" in obj:return {k:obj[k] for k in ("kind","month","grid","valid_cells","valid_fraction_of_native_grid_area","masked_grid_mean_c")}
    if "months" in obj:
        rows=obj["months"];return {"kind":obj["kind"],"months":len(rows),"first":rows[0]["month"],"last":rows[-1]["month"],"missing":sum(r.get("extent",r.get("number")) is None for r in rows)}
    rows=obj["years"];return {"kind":obj["kind"],"years":len(rows),"first":rows[0]["year_ce"],"last":rows[-1]["year_ce"],"ensemble_members":obj["ensemble_members"],"instrumental_target_years":len(obj["instrumental_target_separate"])}
def ingest(root):
    root.mkdir(parents=True,exist_ok=True)
    manifest={"commit":os.getenv("GITHUB_SHA","local"),"run":os.getenv("GITHUB_RUN_ID","local"),"sources":{}}
    # Keep explicit errors per source. Never publish a qualified snapshot if any failed.
    failed={}
    with Archive(root/"domains.sqlite") as a:
        for key,(url,cap,kind,units,version,rights,coverage) in SOURCES.items():
            try:
                raw=fetch(url,cap);obj=normalize(key,raw);norm=encoded(obj)
                r=SourceReceipt(key,version,url,iso(dt.datetime.now(dt.timezone.utc)),kind,units,coverage,digest(raw),len(raw),rights)
                ident=a.ingest(r,raw);(root/(key+".json")).write_bytes(norm)
                manifest["sources"][key]={"receipt":ident,"raw_sha256":r.sha256,"raw_bytes":len(raw),"normalized_sha256":digest(norm),"summary":summary(obj)}
                print("DOMAIN SOURCE PASS",key,json.dumps(manifest["sources"][key],sort_keys=True),flush=True)
            except Exception as e:
                failed[key]=f"{type(e).__name__}: {e}"
                print("DOMAIN SOURCE HOLD",key,failed[key],flush=True)
        if failed:raise ValueError("source gate failed: "+json.dumps(failed,sort_keys=True))
        manifest["archive"]=a.audit();a.backup(root/"snapshot.sqlite")
    manifest["snapshot_sha256"]=digest((root/"snapshot.sqlite").read_bytes())
    (root/"manifest.json").write_bytes(encoded(manifest))
    print("DOMAIN INGEST PASS",json.dumps(manifest,sort_keys=True),flush=True)
def replay(root):
    m=json.loads((root/"manifest.json").read_text());p=root/"snapshot.sqlite"
    if m["commit"]!=os.getenv("GITHUB_SHA","local") or m["run"]!=os.getenv("GITHUB_RUN_ID","local") or set(m["sources"])!=set(SOURCES) or digest(p.read_bytes())!=m["snapshot_sha256"]:raise ValueError("snapshot lineage")
    with Archive(p,False) as a:
        if a.audit()!=m["archive"]:raise ValueError("archive mismatch")
        for key,s in m["sources"].items():
            r,raw=a.read(s["receipt"]);obj=normalize(key,raw);norm=encoded(obj)
            if r.source_id!=key or r.url!=SOURCES[key][0] or r.sha256!=s["raw_sha256"] or len(raw)!=s["raw_bytes"] or digest(norm)!=s["normalized_sha256"] or norm!=(root/(key+".json")).read_bytes() or summary(obj)!=s["summary"]:raise ValueError("replay mismatch")
    print("DOMAIN RESTORE REPLAY PASS",json.dumps({"snapshot":m["snapshot_sha256"],"sources":sorted(m["sources"])}),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["ingest","replay"]);p.add_argument("--root",type=pathlib.Path,required=True);a=p.parse_args();(ingest if a.mode=="ingest" else replay)(a.root)

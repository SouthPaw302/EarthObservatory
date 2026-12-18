"""Fetch actual historical sources and independently replay normalized outputs."""
import argparse,datetime as dt,json,os,pathlib,urllib.request
from earthobs.archive import Archive
from earthobs.contracts import SourceReceipt,digest
from earthobs.history import STATIONS,station_inventory,station,rss,reanalysis
from earthobs.live import iso
BASE="https://www.ncei.noaa.gov/pub/data/ghcn/daily/"
SOURCES={"inventory":(BASE+"ghcnd-stations.txt",32*1024**2,"observation","station metadata","GHCN-Daily v3.35","NOAA NCEI; originating provider rights review"),**{k:(BASE+"all/"+k+".dly",16*1024**2,"observation","tenths degC","GHCN-Daily v3.35","NOAA NCEI; originating provider rights review") for k in STATIONS},"rss_tlt":("https://data.remss.com/msu/monthly_time_series/RSS_Monthly_MSU_AMSU_Channel_TLT_Anomalies_Land_and_Ocean_v04_0.txt",1024**2,"retrieval","K anomaly","RSS v4.0","RSS/NASA research use with attribution"),"ncep_r1":("https://psl.noaa.gov/thredds/fileServer/Datasets/ncep.reanalysis.derived/surface/air.mon.mean.nc",64*1024**2,"reanalysis","degC","NCEP/NCAR R1 monthly","NOAA PSL attribution; product-specific terms")}
def normalize(key,raw):
    if key=="inventory":return station_inventory(raw)
    if key=="rss_tlt":return rss(raw)
    if key=="ncep_r1":return reanalysis(raw)
    return station(raw,key,allow_empty=True)
def encoded(obj):return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def fetch(url,cap):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"EarthObservatory/0.1 research","Accept-Encoding":"identity"}),timeout=90) as r:
        raw=r.read(cap+1);size=r.headers.get("Content-Length")
        if not raw or len(raw)>cap or (size and len(raw)!=int(size)):raise ValueError("download cap or size")
        return raw
def summary(key,obj):
    if key=="inventory":return {"stations":obj}
    rows=obj["months"];return {"kind":obj["kind"],"months":len(rows),"first":rows[0]["month"] if rows else None,"last":rows[-1]["month"] if rows else None,**({"grid":obj["grid"],"frames":list(obj["frames"])} if key=="ncep_r1" else {}),**({"exclusions":obj["exclusions"]} if key in STATIONS else {})}
def ingest(root):
    root.mkdir(parents=True,exist_ok=True)
    manifest={"commit":os.getenv("GITHUB_SHA","local"),"run":os.getenv("GITHUB_RUN_ID","local"),"sources":{}}
    with Archive(root/"history.sqlite") as a:
        available=None
        for key,(url,cap,kind,units,version,rights) in SOURCES.items():
            if key in STATIONS and key not in available:continue
            raw=fetch(url,cap);obj=normalize(key,raw);norm=encoded(obj)
            if key=="inventory":available=set(obj);manifest["metadata_holds"]=sorted(set(STATIONS)-available)
            if key in STATIONS and len(obj["months"])<120:print("STATION COVERAGE HOLD",key,len(obj["months"]),flush=True)
            r=SourceReceipt(key,version,url,iso(dt.datetime.now(dt.timezone.utc)),kind,units,"historical archive; selected scope through 2025",digest(raw),len(raw),rights)
            ident=a.ingest(r,raw);(root/(key+".json")).write_bytes(norm)
            manifest["sources"][key]={"receipt":ident,"raw_sha256":r.sha256,"raw_bytes":len(raw),"normalized_sha256":digest(norm),"summary":summary(key,obj)}
            print("HISTORY SOURCE PASS",key,json.dumps(manifest["sources"][key],sort_keys=True),flush=True)
        qual=[k for k in STATIONS if k in manifest["sources"] and manifest["sources"][k]["summary"]["months"]>=120]
        if not set(("US","RS","CH","UK")).issubset({k[:2] for k in qual}):raise ValueError("four-country coverage gate failed")
        manifest["qualified_stations"]=qual;manifest["coverage_holds"]=[k for k in STATIONS if k not in qual]
        manifest["archive"]=a.audit();a.backup(root/"snapshot.sqlite")
    manifest["snapshot_sha256"]=digest((root/"snapshot.sqlite").read_bytes());(root/"manifest.json").write_bytes(encoded(manifest))
    print("HISTORY INGEST PASS",json.dumps(manifest,sort_keys=True),flush=True)
def replay(root):
    m=json.loads((root/"manifest.json").read_text());p=root/"snapshot.sqlite"
    if m["commit"]!=os.getenv("GITHUB_SHA","local") or m["run"]!=os.getenv("GITHUB_RUN_ID","local") or digest(p.read_bytes())!=m["snapshot_sha256"] or set(m["sources"])!=(set(SOURCES)-set(m["metadata_holds"])):raise ValueError("snapshot lineage")
    with Archive(p,False) as a:
        if a.audit()!=m["archive"]:raise ValueError("archive mismatch")
        for key,s in m["sources"].items():
            r,raw=a.read(s["receipt"]);norm=encoded(normalize(key,raw))
            if r.sha256!=s["raw_sha256"] or digest(norm)!=s["normalized_sha256"] or norm!=(root/(key+".json")).read_bytes():raise ValueError("replay mismatch")
    print("HISTORY RESTORE REPLAY PASS",json.dumps({"snapshot":m["snapshot_sha256"],"sources":sorted(m["sources"])}),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["ingest","replay"]);p.add_argument("--root",type=pathlib.Path,required=True);a=p.parse_args();(ingest if a.mode=="ingest" else replay)(a.root)

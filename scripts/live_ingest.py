"""Real download, archive, and independent normalization replay."""
import argparse,datetime as dt,json,os,pathlib,re,urllib.request,urllib.error
from earthobs.archive import Archive
from earthobs.contracts import SourceReceipt,digest
from earthobs.live import cycles,iso,utc,gfs_range,ifs_range,metars,forecast
METAR="https://aviationweather.gov/data/cache/metars.cache.csv.gz"
GFS="https://noaa-gfs-bdp-pds.s3.amazonaws.com/"
IFS="https://data.ecmwf.int/forecasts/"
def fetch(url,cap,byte_range=None):
    headers={"User-Agent":"EarthObservatory/0.1 contact github.com/SouthPaw302/EarthObservatory","Accept-Encoding":"identity"}
    if byte_range:headers["Range"]="bytes=%d-%d"%byte_range
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=45) as r:
        if byte_range:
            a,b=byte_range
            if r.status!=206 or not re.fullmatch(r"bytes "+str(a)+"-"+str(b)+r"/[0-9]+",r.headers.get("Content-Range","")) or b-a+1>cap:raise ValueError("range response mismatch")
        raw=r.read(cap+1)
        if not raw or len(raw)>cap or (r.headers.get("Content-Length") and len(raw)!=int(r.headers["Content-Length"])) or (byte_range and len(raw)!=byte_range[1]-byte_range[0]+1):raise ValueError("bounded download mismatch")
        return raw
def urls(t):
    d=t.strftime("%Y%m%d");h=t.strftime("%H")
    return {"gfs":GFS+f"gfs.{d}/{h}/atmos/gfs.t{h}z.pgrb2.0p25.f006","ifs":IFS+f"{d}/{h}z/ifs/0p25/oper/{d}{h}0000-6h-oper-fc.grib2"}
def get_models(now):
    errors=[]
    for t in cycles(now):
        result={}
        try:
            for key,url in urls(t).items():
                idxurl=url+".idx" if key=="gfs" else url.removesuffix(".grib2")+".index"
                ix=fetch(idxurl,2*1024**2); span=(gfs_range if key=="gfs" else ifs_range)(ix)
                if span[1]-span[0]+1>8*1024**2:raise ValueError("field exceeds cap")
                raw=fetch(url,8*1024**2,span); result[key]=(url,raw,{"index_url":idxurl,"index_sha256":digest(ix),"range":list(span)},forecast(raw,t))
            return t,result
        except (OSError,ValueError,RuntimeError) as e:
            errors.append({"cycle":iso(t),"error":str(e)[:300]});print("CYCLE UNAVAILABLE",errors[-1],flush=True)
    raise RuntimeError("no qualified common cycle: "+str(errors))
def write(p,o):p.write_text(json.dumps(o,sort_keys=True,indent=2,allow_nan=False)+"\n")
def ingest(root):
    root.mkdir(parents=True,exist_ok=True)
    raw=fetch(METAR,8*1024**2); now=dt.datetime.now(dt.timezone.utc); obs=metars(raw,now)
    if len(obs["stations"])<100 or obs["quadrants"]<3:raise ValueError("insufficient fresh station coverage")
    t,models=get_models(now); records={"metar":(METAR,raw,{},obs,"observation","degC","NOAA AWC; originating station rights review pending")}
    for k,(url,b,extra,norm) in models.items():records[k]=(url,b,extra,norm,"forecast","K","ECMWF CC BY 4.0 + terms" if k=="ifs" else "NOAA GFS public dissemination; attribution")
    manifest={"as_of_utc":iso(now),"common_initialization_utc":iso(t),"sources":{},"commit":os.getenv("GITHUB_SHA","local"),"run":os.getenv("GITHUB_RUN_ID","local")}
    with Archive(root/"live.sqlite") as a:
        for k,(url,b,extra,norm,kind,units,rights) in records.items():
            r=SourceReceipt(k,iso(now) if k=="metar" else iso(t),url,iso(dt.datetime.now(dt.timezone.utc)),kind,units,"global station reports" if k=="metar" else "global regular 0.25-degree grid",digest(b),len(b),rights)
            ident=a.ingest(r,b);p=root/(k+".json");write(p,norm)
            manifest["sources"][k]={"receipt":ident,"raw_sha256":r.sha256,"raw_bytes":len(b),"normalized_sha256":digest(p.read_bytes()),**extra}
        manifest["archive"]=a.audit();a.backup(root/"snapshot.sqlite")
    manifest["snapshot_sha256"]=digest((root/"snapshot.sqlite").read_bytes());write(root/"manifest.json",manifest)
    print("LIVE INGEST PASS",json.dumps(manifest),flush=True)
    print("LIVE SUMMARY",json.dumps({"stations":len(obs["stations"]),"quadrants":obs["quadrants"],"common_cycle":iso(t),"valid":models["gfs"][3]["valid_utc"],"models":{k:{"min_c":v[3]["native_min_c"],"max_c":v[3]["native_max_c"],"grid":v[3]["native_grid"]} for k,v in models.items()}}),flush=True)
def replay(root):
    m=json.loads((root/"manifest.json").read_text());p=root/"snapshot.sqlite"
    if digest(p.read_bytes())!=m["snapshot_sha256"] or m["commit"]!=os.getenv("GITHUB_SHA","local") or m["run"]!=os.getenv("GITHUB_RUN_ID","local"):raise ValueError("snapshot lineage mismatch")
    with Archive(p,False) as a:
        if a.audit()!=m["archive"]:raise ValueError("archive mismatch")
        for k,s in m["sources"].items():
            r,b=a.read(s["receipt"])
            if r.sha256!=s["raw_sha256"]:raise ValueError("raw mismatch")
            n=metars(b,utc(m["as_of_utc"])) if k=="metar" else forecast(b,utc(m["common_initialization_utc"]))
            raw=(json.dumps(n,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
            if digest(raw)!=s["normalized_sha256"] or raw!=(root/(k+".json")).read_bytes():raise ValueError("normalization mismatch")
    print("LIVE RESTORE REPLAY PASS",json.dumps({"snapshot":m["snapshot_sha256"],"sources":sorted(m["sources"])}),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["ingest","replay"]);p.add_argument("--root",type=pathlib.Path,required=True);a=p.parse_args();(ingest if a.mode=="ingest" else replay)(a.root)

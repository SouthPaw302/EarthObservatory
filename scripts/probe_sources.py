"""Bounded public-source retrieval. No raw outputs retained or uploaded."""
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import tarfile
import urllib.request

BASE = "https://www.ncei.noaa.gov/pub/data/ghcn/v4/"
HAD = "https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.2.0.0/"
SOURCES = [
    ("ghcn_qcu", BASE+"ghcnm.tavg.latest.qcu.tar.gz", "tar", 64*1024**2),
    ("ghcn_qcf", BASE+"ghcnm.tavg.latest.qcf.tar.gz", "tar", 64*1024**2),
    ("hadcrut_analysis", HAD+"analysis/diagnostics/HadCRUT.5.2.0.0.analysis.summary_series.global.annual.csv", "csv", 1024**2),
    ("hadcrut_noninfilled", HAD+"non-infilled/diagnostics/HadCRUT.5.2.0.0.noninfilled.summary_series.global.annual.csv", "csv", 1024**2),
    ("cmst_metadata", "https://api.figshare.com/v2/articles/16929427/versions/4", "metadata", 2*1024**2),
]
def inspect(raw, kind):
    if kind == "tar":
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
            m = next((m for m in t if m.isfile() and m.name.endswith(".dat")), None)
            if not m: raise ValueError("missing station data member")
            if m.size > 2*1024**3: raise ValueError("uncompressed size cap")
            with t.extractfile(m) as f:
                line = f.readline(1024).decode("ascii").rstrip("\r\n")
            if len(line) != 115 or not line[11:15].isdigit() or line[15:19] != "TAVG": raise ValueError("invalid GHCN fixed-width record")
            vals = [int(line[19+i*8:24+i*8]) for i in range(12)]
            return {"member":m.name,"sample_year":int(line[11:15]),"valid_months":sum(x!=-9999 for x in vals),"units":"hundredths degree C (GHCN spec)","validation":"first data record only"}
    if kind == "csv":
        rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        if len(rows)<100 or len(rows[0])<4: raise ValueError("unexpected CSV")
        years=[int(r[0]) for r in rows[1:] if r]
        if years!=sorted(set(years)) or years[0]!=1850: raise ValueError("unexpected years")
        for r in rows[1:]:
            if r: float(r[1])
        return {"header":rows[0],"first_year":years[0],"last_year":years[-1],"rows":len(years),"units":"degree C anomaly relative to 1961-1990"}
    obj=json.loads(raw)
    if not obj.get("files") or not obj.get("title"): raise ValueError("not dataset metadata")
    return {"title":obj["title"],"license":obj.get("license"),"files":[{"name":f.get("name"),"size":f.get("size")} for f in obj["files"]],"validation":"metadata only; no scientific data"}
def main():
    results=[]
    for name,url,kind,cap in SOURCES:
        r={"id":name,"url":url,"retrieved_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"status":"blocked"}
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"EarthObservatory/0.1 research probe"}),timeout=40) as resp:
                r.update(final_url=resp.url,http_status=resp.status,etag=resp.headers.get("ETag"),last_modified=resp.headers.get("Last-Modified"))
                size=resp.headers.get("Content-Length")
                if size and int(size)>cap: raise ValueError("declared size exceeds cap")
                raw=resp.read(cap+1)
                if len(raw)>cap: raise ValueError("size cap exceeded")
                if size and len(raw)!=int(size): raise ValueError("incomplete response")
            r.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            r["details"]=inspect(raw,kind)
            r["status"]="metadata_only" if kind=="metadata" else "sample_format_pass"
        except Exception as e:
            r["error"]=str(e)[:500]
        results.append(r)
        print(json.dumps(r,ensure_ascii=True),flush=True)
    pathlib.Path("probe-receipts.json").write_text(json.dumps(results,indent=2)+"\n")
    return 0 if all(r["status"]!="blocked" for r in results) else 1
if __name__=="__main__":
    raise SystemExit(main())

"""Real-data intake, independent runner shards, and deterministic reconciliation."""
import argparse,csv,datetime,io,json,math,os,pathlib,urllib.request
from earthobs.archive import Archive
from earthobs.contracts import SourceReceipt,Job,admit,digest
from earthobs.metrics import trend

BASE="https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.2.0.0/"
SOURCES={"analysis":"analysis/diagnostics/HadCRUT.5.2.0.0.analysis.summary_series.global.annual.csv","noninfilled":"non-infilled/diagnostics/HadCRUT.5.2.0.0.noninfilled.summary_series.global.annual.csv"}
def series(raw):
    rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    if rows[0]!=["Time","Anomaly (deg C)","Lower confidence limit (2.5%)","Upper confidence limit (97.5%)"]:raise ValueError("unexpected header")
    s={}
    for row in rows[1:]:
        if not row:continue
        y=int(row[0]);v,lo,hi=map(float,row[1:4])
        if y in s or not all(map(math.isfinite,(v,lo,hi))) or not lo<=v<=hi:raise ValueError("invalid row")
        s[y]=v
    if any(y not in s for y in range(1850,2026)):raise ValueError("missing year")
    return {y:v for y,v in s.items() if y<=2025}
def write(path,obj):pathlib.Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")
def intake(root):
    root.mkdir(parents=True,exist_ok=True)
    with Archive(root/"science.sqlite") as a:
        for key,suffix in SOURCES.items():
            url=BASE+suffix
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"EarthObservatory/0.1"}),timeout=40) as resp:
                raw=resp.read(1024**2+1)
                if len(raw)>1024**2 or (resp.headers.get("Content-Length") and len(raw)!=int(resp.headers["Content-Length"])):raise ValueError("size")
            series(raw)
            r=SourceReceipt(key,"HadCRUT.5.2.0.0",url,datetime.datetime.now(datetime.timezone.utc).isoformat(),"retrieval","degree C anomaly (1961-1990)","global annual, 1850 onward",digest(raw),len(raw),"OGL v3; Met Office/UEA attribution required")
            a.ingest(r,raw)
        summary=a.audit()
        jobs=[Job(k,a.active(k)[0].sha256,"score",a.active(k)[0].size) for k in SOURCES]
        plan=admit(jobs,2,2*1024**2)
        if len(plan["admitted"])!=2:raise ValueError("admission failed")
        a.backup(root/"snapshot.sqlite")
    write(root/"manifest.json",{"snapshot_sha256":digest((root/"snapshot.sqlite").read_bytes()),"archive":summary,"plan":plan,"source_run":os.getenv("GITHUB_RUN_ID","local"),"commit":os.getenv("GITHUB_SHA","local")})
    print("REAL ARCHIVE INTAKE PASS",summary,plan,flush=True)
def verified_snapshot(root):
    m=json.loads((root/"manifest.json").read_text())
    p=root/"snapshot.sqlite"
    if digest(p.read_bytes())!=m["snapshot_sha256"]:raise ValueError("snapshot hash mismatch")
    if m["commit"]!=os.getenv("GITHUB_SHA","local") or m["source_run"]!=os.getenv("GITHUB_RUN_ID","local"):raise ValueError("lineage mismatch")
    return m,p
def worker(root,key,out):
    m,p=verified_snapshot(root)
    if key not in m["plan"]["admitted"]:raise ValueError("not admitted")
    with Archive(p,False) as a:
        if a.audit()!=m["archive"]:raise ValueError("archive mismatch")
        r,raw=a.active(key);s=series(raw)
        result={"task":key,"receipt":r.identity(),"input_sha256":r.sha256,"snapshot_sha256":m["snapshot_sha256"],"commit":m["commit"],"source_run":m["source_run"],"runner":os.getenv("RUNNER_NAME","local"),"job":os.getenv("GITHUB_JOB","local"),"trend":trend(s,1979,2025,3)}
    write(out,result);print("WORKER PASS",json.dumps(result),flush=True)
def reconcile(root,results,out):
    m,p=verified_snapshot(root)
    receipts={}
    for f in results.rglob("worker-*.json"):
        r=json.loads(f.read_text());key=r["task"]
        if key in receipts or key not in SOURCES:raise ValueError("duplicate/unexpected worker")
        receipts[key]=r
    if set(receipts)!=set(m["plan"]["admitted"]):raise ValueError("incomplete worker set")
    with Archive(p,False) as a:
        if a.audit()!=m["archive"]:raise ValueError("archive mismatch")
        for key,result in receipts.items():
            r,raw=a.active(key)
            if (result["receipt"],result["input_sha256"],result["snapshot_sha256"],result["commit"],result["source_run"])!=(r.identity(),r.sha256,m["snapshot_sha256"],m["commit"],m["source_run"]) or result["trend"]!=trend(series(raw),1979,2025,3):raise ValueError("worker replay mismatch")
    report={"status":"pass","archive":m["archive"],"snapshot_sha256":m["snapshot_sha256"],"workers":receipts,"limitation":"Temporary CI snapshot, not provisioned remote production storage. Two matrix jobs; actual runner identity separately verified by Actions."}
    write(out,report);print("ARCHIVE RESTORE AND WORKER REPLAY PASS",json.dumps(report),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["intake","worker","reconcile"]);p.add_argument("--root",type=pathlib.Path,required=True);p.add_argument("--key",choices=list(SOURCES));p.add_argument("--out",type=pathlib.Path);p.add_argument("--results",type=pathlib.Path);a=p.parse_args()
    if a.mode=="intake":intake(a.root)
    elif a.mode=="worker":worker(a.root,a.key,a.out)
    else:reconcile(a.root,a.results,a.out)

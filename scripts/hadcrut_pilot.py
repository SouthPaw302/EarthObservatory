"""Real-data pilot, no raw source files retained."""
import csv,datetime,hashlib,io,json,math,pathlib,urllib.request
from earthobs.metrics import trend,rebase

BASE="https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.2.0.0/"
def fetch(kind,filename):
    url=BASE+kind+"/diagnostics/"+filename
    cap=1024**2
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"EarthObservatory/0.1"}),timeout=40) as r:
        raw=r.read(cap+1); final=r.url
        size=r.headers.get("Content-Length")
        if len(raw)>cap or (size and len(raw)!=int(size)): raise ValueError("invalid download size")
    rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    if rows[0]!=["Time","Anomaly (deg C)","Lower confidence limit (2.5%)","Upper confidence limit (97.5%)"]: raise ValueError("unexpected header")
    s={}
    for row in rows[1:]:
        if not row: continue
        year=int(row[0]); v,lo,hi=map(float,row[1:4])
        if year in s or not all(map(math.isfinite,(v,lo,hi))) or not lo<=v<=hi: raise ValueError("invalid year or interval")
        s[year]=v
    if min(s)!=1850 or any(y not in s for y in range(1850,2026)): raise ValueError("incomplete annual series")
    return {y:v for y,v in s.items() if y<=2025},{"url":url,"final_url":final,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"native_baseline":"1961-1990","excluded_years":[y for y in s if y>2025]}
def main():
    sources={}; data={}; results=[]
    for label,kind,stem in [("analysis","analysis","analysis"),("noninfilled","non-infilled","noninfilled")]:
        data[label],sources[label]=fetch(kind,"HadCRUT.5.2.0.0."+stem+".summary_series.global.annual.csv")
    for b0,b1 in [(1961,1990),(1991,2020)]:
        a={k:rebase(s,b0,b1) for k,s in data.items()}
        for start,end in [(1901,2025),(1979,2025)]:
            r={"baseline":[b0,b1],"period":[start,end],"mean_analysis_minus_noninfilled":sum(a["analysis"][y]-a["noninfilled"][y] for y in range(start,end+1))/(end-start+1)}
            for k,s in a.items(): r[k]=[trend(s,start,end,lag) for lag in (1,3,5)]
            results.append(r)
    out={"sources":sources,"results":results,"limitations":"Shared HadCRUT observations, conditional residual uncertainty only, not independent reconstruction or causal attribution."}
    pathlib.Path("step03-pilot.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out))
if __name__=="__main__":main()

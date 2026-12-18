"""Strict historical normalization; no substitution or interpolation."""
import calendar,datetime as dt,math,re
from collections import defaultdict
from .metrics import cell_area_weight
STATIONS=("USW00094728","RSM00027612","CHM00054511","UKM00003772","UKM00003005","UKE00107650","UKE00105915","UKE00105900")
def station_inventory(raw):
    out={}
    for line in raw.decode("ascii",errors="replace").splitlines():
        key=line[:11]
        if key not in STATIONS:continue
        if key in out or len(line)<71:raise ValueError("duplicate or short inventory record")
        lat,lon,elev=map(float,(line[12:20],line[21:30],line[31:37]))
        if not all(map(math.isfinite,(lat,lon,elev))) or not (-90<=lat<=90 and -180<=lon<=180):raise ValueError("bad station coordinates")
        out[key]={"id":key,"name":line[41:71].strip(),"lat":lat,"lon":lon,"elevation_m":None if elev==-999.9 else elev}
    if not set(STATIONS[:4]).issubset(out):raise ValueError("missing core station metadata")
    return out
def station(raw,key,allow_empty=False):
    daily={}; seen=set(); counts={"missing":0,"quality_flagged":0,"implausible":0,"inverted_pairs":0}
    for line in raw.decode("ascii").splitlines():
        if not line:continue
        if len(line)!=269 or line[:11]!=key:raise ValueError("unexpected GHCN record")
        year,month=int(line[11:15]),int(line[15:17]);elem=line[17:21]
        if not 1<=month<=12:raise ValueError("invalid month")
        if elem not in ("TMAX","TMIN") or year>2025:continue
        ident=(year,month,elem)
        if ident in seen:raise ValueError("duplicate element month")
        seen.add(ident)
        for day in range(1,calendar.monthrange(year,month)[1]+1):
            s=line[21+(day-1)*8:29+(day-1)*8];v=int(s[:5]);q=s[6]
            if v==-9999:counts["missing"]+=1;continue
            if q!=" ":counts["quality_flagged"]+=1;continue
            if not -1000<=v<=650:counts["implausible"]+=1;continue
            daily.setdefault((year,month,day),{})[elem]=v
    bymonth=defaultdict(list)
    for (y,m,d),r in sorted(daily.items()):
        if set(r)!={"TMAX","TMIN"}:continue
        if r["TMIN"]>r["TMAX"]:counts["inverted_pairs"]+=1;continue
        bymonth[y,m].append((r["TMAX"]+r["TMIN"])/20)
    rows=[]
    for (y,m),v in sorted(bymonth.items()):
        days=calendar.monthrange(y,m)[1]
        if len(v)/days>=.8:rows.append({"month":f"{y:04d}-{m:02d}","mean_extrema_midpoint_c":round(math.fsum(v)/len(v),4),"paired_days":len(v),"calendar_days":days})
    
    if not rows and not allow_empty:raise ValueError("no qualified station months")
    return {"kind":"observation","station":key,"units":"degC","method":"paired daily TMIN/TMAX midpoint; >=80% monthly completeness","months":rows,"exclusions":counts}
def rss(raw):
    lines=raw.decode("ascii").splitlines()
    if not lines or "year" not in lines[0].lower() or "-70.0/" not in lines[0] or "82.5" not in lines[1]:raise ValueError("RSS header")
    rows={}
    for line in lines[3:]:
        if not line.strip():continue
        p=line.split()
        if len(p)!=11:raise ValueError("RSS column count")
        y,m=int(p[0]),int(p[1]);v=float(p[2])
        if not 1<=m<=12 or (y,m) in rows or not math.isfinite(v) or abs(v)>20:raise ValueError("invalid RSS record")
        rows[y,m]=v
    keys=[(y,m) for y in range(1979,2026) for m in range(1,13)]
    if any(k not in rows for k in keys):raise ValueError("RSS incomplete historical period")
    return {"kind":"retrieval","variable":"lower_troposphere_temperature_anomaly","units":"K anomaly","latitude_band":[-70,82.5],"baseline":"1979-1998","months":[{"month":f"{y:04d}-{m:02d}","anomaly":rows[y,m]} for y,m in keys]}
def reanalysis(raw):
    import netCDF4 as nc
    import numpy as np
    with nc.Dataset("memory.nc",memory=raw) as ds:
        v=ds.variables["air"];t=ds.variables["time"];lat=np.asarray(ds.variables["lat"][:]);lon=np.asarray(ds.variables["lon"][:])
        if v.dimensions!=("time","lat","lon") or v.units not in ("degC","degrees_Celsius") or v.shape[1:]!=(73,144) or not np.allclose(np.sort(lat),np.linspace(-90,90,73)) or not np.allclose(lon,np.arange(144)*2.5):raise ValueError("unexpected reanalysis grid")
        dates=nc.num2date(t[:],t.units,calendar=getattr(t,"calendar","standard"))
        idx={(d.year,d.month):i for i,d in enumerate(dates)}
        keys=[(y,m) for y in range(1948,2026) for m in range(1,13)]
        if len(idx)!=len(dates) or any(k not in idx for k in keys):raise ValueError("incomplete reanalysis time axis")
        weights=np.array([cell_area_weight(max(-90,float(a)-1.25),min(90,float(a)+1.25),2.5) for a in lat])[:,None]*np.ones((1,144))
        rows=[];frames={}
        for y,m in keys:
            z=np.ma.asarray(v[idx[y,m],:,:],dtype=np.float64)
            mask=~np.ma.getmaskarray(z)&np.isfinite(z.filled(np.nan))
            vals=z.filled(0)
            if np.any((vals[mask]<-110)|(vals[mask]>70)):raise ValueError("implausible reanalysis temperatures")
            cov=float(weights[mask].sum()/weights.sum())
            if cov<.8:raise ValueError("insufficient grid coverage")
            label=f"{y:04d}-{m:02d}"
            rows.append({"month":label,"area_weighted_temperature_c":round(float((weights[mask]*vals[mask]).sum()/weights[mask].sum()),6),"coverage":round(cov,6)})
            if label in ("1980-01","2000-01","2020-01"):
                frames[label]=[[round(float(vals[i,j]),3) if mask[i,j] else None for j in range(144)] for i in range(73)]
        return {"kind":"reanalysis","variable":"air_temperature_sigma_0.995","units":"degC","latitudes":lat.tolist(),"longitudes":lon.tolist(),"grid":[73,144],"months":rows,"frames":frames}

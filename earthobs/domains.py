"""Bounded Earth-system source decoders; data classes remain separate."""
import csv,io,math
from .metrics import cell_area_weight

def number(s,lo,hi):
    x=float(s)
    if not math.isfinite(x) or not lo<=x<=hi:raise ValueError("invalid numeric range")
    return x

def sst(raw,month):
    import netCDF4 as nc
    import numpy as np
    with nc.Dataset("memory.nc",memory=raw) as ds:
        v=ds.variables["sst"];t=ds.variables["time"]
        lat=np.asarray(ds.variables["lat"][:]);lon=np.asarray(ds.variables["lon"][:])
        if v.dimensions not in (("time","lev","lat","lon"),("time","lat","lon")) or v.units.lower() not in ("degree_c","degrees_c","degc","degrees_celsius","degree_celsius","celsius"):
            raise ValueError("unexpected SST variable or units")
        if v.shape[-2:]!=(89,180) or math.prod(v.shape[:-2])!=1 or not np.allclose(lat,np.arange(-88,89,2)) or not np.allclose(lon,np.arange(0,360,2)):
            raise ValueError("unexpected SST grid")
        if "lev" in v.dimensions and (len(ds.variables["lev"])!=1 or float(ds.variables["lev"][0])!=0):
            raise ValueError("not surface")
        dates=nc.num2date(t[:],t.units,calendar=getattr(t,"calendar","standard"))
        if len(dates)!=1 or f"{dates[0].year:04d}-{dates[0].month:02d}"!=month:
            raise ValueError("SST month mismatch")
        z=np.ma.asarray(v[:],dtype=np.float64).reshape(89,180)
        valid=~np.ma.getmaskarray(z)
        a=z.filled(0)
        if not np.isfinite(a[valid]).all() or np.any((a[valid]<-3)|(a[valid]>45)):
            raise ValueError("invalid SST")
        w=np.array([cell_area_weight(float(y)-1,float(y)+1,2) for y in lat])[:,None]*np.ones((1,180))
        cover=float(w[valid].sum()/w.sum())
        if not .5<=cover<=.8:raise ValueError("unexpected ocean mask coverage")
        return {"kind":"reconstruction","variable":"sea_surface_temperature","method":"statistical in-situ SST reconstruction; not direct observations or atmospheric reanalysis","units":"degC","month":month,"grid":[89,180],"latitudes":lat.tolist(),"longitudes":lon.tolist(),"valid_cells":int(valid.sum()),"valid_fraction_of_native_grid_area":round(cover,6),"masked_grid_mean_c":round(float((a[valid]*w[valid]).sum()/w[valid].sum()),6),"values_c":[[round(float(a[i,j]),4) if valid[i,j] else None for j in range(180)] for i in range(89)]}

def sunspots(raw,start=1749,end=2025):
    rows={}
    for p in csv.reader(io.StringIO(raw.decode("ascii")),delimiter=";"):
        if not p:continue
        if len(p)!=7:raise ValueError("SILSO column count")
        y,m=int(p[0]),int(p[1]);k=(y,m)
        if not 1<=m<=12 or k in rows:raise ValueError("SILSO duplicate or date")
        d=number(p[2],y,y+1);s=number(p[3],-1,1000);sd=number(p[4],-1,1000);n=int(p[5]);q=p[6].strip()
        if (-1<s<0) or (-1<sd<0) or n< -1 or q not in ("0","1") or abs(d-(y+(m-.5)/12))>.01:raise ValueError("SILSO quality metadata")
        rows[k]={"month":f"{y:04d}-{m:02d}","number":None if s==-1 else s,"station_sd":None if sd==-1 else sd,"observations":None if n<0 else n,"provisional":q=="0","provider_interpolated":k==(1824,2)}
    keys=[(y,m) for y in range(start,end+1) for m in range(1,13)]
    if not set(keys)<=rows.keys() or any(rows[k]["number"] is None for k in keys):raise ValueError("incomplete sunspot series")
    return {"kind":"observation","variable":"monthly_mean_total_sunspot_number","units":"dimensionless index","not":"irradiance or radiative forcing","months":[rows[k] for k in keys]}

def seaice(raw,hemisphere,month,start=1979,end=2025):
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig")),skipinitialspace=True)
    head=[x.strip().lower() for x in next(reader)]
    if len(head)!=6 or head[:2]!=["year","mo"] or head[2] not in ("source_dataset","data-type") or head[3:]!=["region","extent","area"]:raise ValueError("Sea Ice Index header")
    rows={}
    for p in reader:
        if not p or not any(x.strip() for x in p):continue
        if len(p)!=6:raise ValueError("Sea Ice Index column count")
        y,m=int(p[0]),int(p[1]);source=p[2].strip();region=p[3].strip()
        if m!=month or region!=hemisphere or y in rows or not source:raise ValueError("sea ice key or source mismatch")
        e,a=map(float,p[4:]);missing=e==-9999 and a==-9999
        if not missing and not (math.isfinite(e) and math.isfinite(a) and 0<=a<=e<=30):raise ValueError("sea ice range")
        rows[y]={"month":f"{y:04d}-{m:02d}","extent":None if missing else e,"area":None if missing else a,"source_dataset":source}
    keys=list(range(start,end+1))
    if not set(keys)<=rows.keys() or sum(rows[y]["extent"] is not None for y in keys)<.95*len(keys):raise ValueError("sea ice coverage")
    if rows[end]["extent"] is None:raise ValueError("latest target year missing")
    return {"kind":"retrieval","variable":"sea_ice_extent_and_area","units":"million km2","hemisphere":hemisphere,"calendar_month":month,"months":[rows[y] for y in keys]}

def paleo(raw,start=1,end=2000):
    lines=raw.decode("utf-8-sig").splitlines()
    comments=[s for s in lines if s.startswith("##")]
    if not any("1961-1990" in s and "April-March" in s for s in comments):raise ValueError("paleo baseline or annual window")
    data=[s for s in lines if s.strip() and not s.startswith("##")]
    head=data[0].split("\t")
    if len(head)!=9 or head[:5]!=["Year","Cowtan & Way instrumental target","Full ensemble median","Full ensemble 2.5th percentile","Full ensemble 97.5th percentile"]:raise ValueError("paleo header")
    rows={};target=[]
    for line in data[1:]:
        p=line.split("\t")
        if len(p)!=9:raise ValueError("paleo column count")
        y=int(p[0])
        if y in rows:raise ValueError("duplicate paleo year")
        vals=[None if s=="NA" else number(s,-15,15) for s in p[1:]]
        instrument,mid,lo,hi,filtered_inst,filtered_mid,filtered_lo,filtered_hi=vals
        for trio in ((mid,lo,hi),(filtered_mid,filtered_lo,filtered_hi)):
            if any(x is not None for x in trio) and (any(x is None for x in trio) or not trio[1]<=trio[0]<=trio[2]):raise ValueError("invalid paleo percentile range")
        rows[y]={"year_ce":y,"median":mid,"p025":lo,"p975":hi,"filtered_31yr_median":filtered_mid,"filtered_31yr_p025":filtered_lo,"filtered_31yr_p975":filtered_hi}
        if instrument is not None or filtered_inst is not None:target.append({"year_ce":y,"instrumental_anomaly":instrument,"filtered_31yr":filtered_inst})
    keys=list(range(start,end+1))
    if not set(keys)<=rows.keys() or any(rows[y]["median"] is None for y in keys):raise ValueError("incomplete proxy range")
    if any(r["median"] is not None for y,r in rows.items() if y>end):raise ValueError("unexpected extension beyond declared proxy scope")
    return {"kind":"proxy","variable":"global_mean_surface_temperature_anomaly","units":"degC anomaly","baseline":"1961-1990","annual_window":"April-March (file header; catalog says May-April, alignment on hold)","ensemble_members":7000,"years":[rows[y] for y in keys],"instrumental_target_separate":target}

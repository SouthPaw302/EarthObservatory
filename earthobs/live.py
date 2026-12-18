"""Bounded, explicitly timed live weather normalization."""
import csv,datetime as dt,gzip,io,json,math,re
UTC=dt.timezone.utc
def iso(t):return t.astimezone(UTC).isoformat().replace("+00:00","Z")
def utc(s):
    t=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.tzinfo is None:raise ValueError("missing timezone")
    return t.astimezone(UTC)
def cycles(now):
    t=now.astimezone(UTC)-dt.timedelta(hours=4)
    t=t.replace(hour=(t.hour//12)*12,minute=0,second=0,microsecond=0)
    return [t-dt.timedelta(hours=12*i) for i in range(3) if (now-(t-dt.timedelta(hours=12*i))).total_seconds()<=30*3600]
def gfs_range(index):
    rows=[line.split(":") for line in index.decode("ascii").splitlines() if line.strip()]
    hits=[i for i,r in enumerate(rows) if len(r)>5 and r[3:5]==["TMP","2 m above ground"]]
    if len(hits)!=1 or hits[0]+1>=len(rows):raise ValueError("unique bounded GFS field required")
    i=hits[0];a,b=int(rows[i][1]),int(rows[i+1][1])-1
    if a<0 or b<a:raise ValueError("invalid index offsets")
    return a,b
def ifs_range(index):
    rows=[json.loads(line) for line in index.decode().splitlines() if line.strip()]
    hits=[r for r in rows if r.get("param")=="2t" and r.get("levtype")=="sfc" and str(r.get("step"))=="6"]
    if len(hits)!=1:raise ValueError("unique IFS 2t step 6 required")
    r=hits[0];a=int(r["_offset"]);n=int(r["_length"])
    if a<0 or n<=0:raise ValueError("invalid index offsets")
    return a,a+n-1
def check_grib(raw):
    if len(raw)<20 or raw[:4]!=b"GRIB" or raw[7]!=2 or raw[-4:]!=b"7777" or int.from_bytes(raw[8:16],"big")!=len(raw):
        raise ValueError("invalid GRIB2 envelope")
def metars(raw,now):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:decoded=f.read(32*1024**2+1)
    if len(decoded)>32*1024**2:raise ValueError("decompression limit")
    lines=decoded.decode("utf-8-sig").splitlines()
    idx=next((i for i,line in enumerate(lines[:12]) if "station_id" in line and "observation_time" in line),None)
    if idx is None:raise ValueError("METAR CSV header missing")
    rows=csv.DictReader(lines[idx:]); best={}; rejected=0
    required={"station_id","observation_time","latitude","longitude","temp_c"}
    if not required.issubset(rows.fieldnames or []):raise ValueError("METAR columns missing")
    for r in rows:
        try:
            key=r["station_id"]; t=utc(r["observation_time"]); lat,lon,temp=map(float,(r["latitude"],r["longitude"],r["temp_c"]))
            if not re.fullmatch(r"[A-Z0-9]{3,8}",key) or not all(map(math.isfinite,(lat,lon,temp))) or not (-90<=lat<=90 and -180<=lon<=180 and -100<=temp<=65) or not 0<=(now-t).total_seconds()<=10800:raise ValueError("invalid or stale")
            row={"station":key,"observed_utc":iso(t),"lat":lat,"lon":lon,"temperature_c":temp}
            if key not in best or row["observed_utc"]>best[key]["observed_utc"]:best[key]=row
        except (ValueError,TypeError,KeyError):rejected+=1
    stations=sorted(best.values(),key=lambda r:r["station"])
    quadrants=len({(r["lat"]>=0,r["lon"]>=0) for r in stations})
    return {"kind":"observation","units":"degC","stations":stations,"rejected_rows":rejected,"quadrants":quadrants,"as_of_utc":iso(now)}
def forecast(raw,init):
    import eccodes as ec
    import numpy as np
    check_grib(raw)
    g=ec.codes_new_from_message(raw)
    try:
        get=lambda k:ec.codes_get(g,k)
        if get("typeOfLevel")!="heightAboveGround" or get("level")!=2 or get("units")!="K" or get("gridType")!="regular_ll":raise ValueError("unexpected field")
        date=lambda d,t:dt.datetime.strptime(str(d)+str(t).zfill(4),"%Y%m%d%H%M").replace(tzinfo=UTC)
        if date(get("dataDate"),get("dataTime"))!=init or date(get("validityDate"),get("validityTime"))!=init+dt.timedelta(hours=6):raise ValueError("timestamp mismatch")
        ni,nj=int(get("Ni")),int(get("Nj"))
        if (ni,nj)!=(1440,721):raise ValueError("unexpected global grid")
        v=np.asarray(ec.codes_get_values(g)); lat=np.asarray(ec.codes_get_array(g,"latitudes"));lon=np.asarray(ec.codes_get_array(g,"longitudes"))%360
        if len(v)!=ni*nj or len(lat)!=len(v) or len(lon)!=len(v) or not np.isfinite(v).all() or v.min()<150 or v.max()>350:raise ValueError("invalid field values")
        if not np.isfinite(lat).all() or not np.isfinite(lon).all() or lat.min()!=-90 or lat.max()!=90:raise ValueError("invalid coordinates")
        yi=np.rint((lat+90)*4).astype(int);xi=np.rint(lon*4).astype(int)%1440
        if np.any(np.abs(lat-(yi/4-90))>1e-5) or np.any(np.abs(lon-xi/4)>1e-5):raise ValueError("coordinate mismatch")
        ids=yi*1440+xi
        if len(np.unique(ids))!=ni*nj:raise ValueError("incomplete grid")
        grid=np.empty(ni*nj);grid[ids]=v;grid=grid.reshape(nj,ni)
        samples=np.round(grid[::20,::20]-273.15,3).tolist()
        return {"kind":"forecast","variable":"air_temperature_2m","native_units":"K","units":"degC","initialization_utc":iso(init),"valid_utc":iso(init+dt.timedelta(hours=6)),"lead_hours":6,"native_grid":[nj,ni],"sample_grid":[37,72],"sample_lat_start":-90,"sample_lon_start":0,"sample_step_degrees":5,"values_c":samples,"native_min_c":round(float(v.min()-273.15),3),"native_max_c":round(float(v.max()-273.15),3)}
    finally:ec.codes_release(g)

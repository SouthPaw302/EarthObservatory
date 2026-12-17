"""Small deterministic reference kernel; standard library only."""
import math

def _number(x):
    return isinstance(x, (int,float)) and not isinstance(x,bool) and math.isfinite(x)

def _weights(weights):
    w=list(weights)
    if not w or any(not _number(x) or x<=0 for x in w):
        raise ValueError("weights must be finite and positive")
    return w

def cell_area_weight(south,north,width):
    if not all(_number(x) for x in (south,north,width)) or not (-90<=south<north<=90 and 0<width<=360):
        raise ValueError("invalid cell bounds")
    return math.radians(width)*(math.sin(math.radians(north))-math.sin(math.radians(south)))

def area_mean(values,weights,min_coverage=.8):
    w=_weights(weights); v=list(values)
    if len(v)!=len(w) or not _number(min_coverage) or not 0<=min_coverage<=1:
        raise ValueError("shape or threshold")
    if any(x is not None and not _number(x) for x in v):
        raise ValueError("non-finite input; normalize missing to None")
    pairs=[(x,a) for x,a in zip(v,w) if x is not None]
    covered=math.fsum(a for _,a in pairs)
    fraction=covered/math.fsum(w)
    return {"mean": math.fsum(x*a for x,a in pairs)/covered if covered and fraction>=min_coverage else None,"coverage":fraction}

def _annual(series,start,end):
    if not isinstance(start,int) or not isinstance(end,int) or start>end:
        raise ValueError("invalid years")
    years=list(range(start,end+1))
    if any(y not in series or not _number(series[y]) for y in years):
        raise ValueError("missing or invalid year")
    return years,[series[y] for y in years]

def rebase(series,start,end):
    _,v=_annual(series,start,end)
    baseline=math.fsum(v)/len(v)
    if any(not _number(x) for x in series.values()):
        raise ValueError("invalid value")
    return {y:x-baseline for y,x in series.items()}

def trend(series,start,end,lag=3):
    years,v=_annual(series,start,end); n=len(v)
    if n<5 or not isinstance(lag,int) or not 0<=lag<n-2:
        raise ValueError("insufficient years or invalid HAC lag")
    xm=math.fsum(years)/n; ym=math.fsum(v)/n
    x=[y-xm for y in years]; sxx=math.fsum(t*t for t in x)
    b=math.fsum(t*(z-ym) for t,z in zip(x,v))/sxx
    u=[t*(z-ym-b*t) for t,z in zip(x,v)]
    meat=math.fsum(z*z for z in u)
    for k in range(1,lag+1):
        meat+=2*(1-k/(lag+1))*math.fsum(u[i]*u[i-k] for i in range(k,n))
    se=10*math.sqrt(max(0,meat)*(n/(n-2)))/sxx
    return {"slope_per_decade":10*b,"hac_se_per_decade":se,"approx_95_ci":[10*b-1.96*se,10*b+1.96*se],"lag":lag,"n":n,"start":start,"end":end}

def forecast_scores(forecast,obs,weights,climatology=None):
    w=_weights(weights); f=list(forecast); o=list(obs)
    if len(f)!=len(o) or len(f)!=len(w) or any(not _number(x) for x in f+o):
        raise ValueError("require paired finite values on common mask")
    total=math.fsum(w); e=[a-b for a,b in zip(f,o)]
    out={"bias":math.fsum(a*b for a,b in zip(w,e))/total,
         "mae":math.fsum(a*abs(b) for a,b in zip(w,e))/total,
         "rmse":math.sqrt(math.fsum(a*b*b for a,b in zip(w,e))/total)}
    if climatology is not None:
        c=list(climatology)
        if len(c)!=len(f) or any(not _number(x) for x in c): raise ValueError("invalid climatology")
        fa=[a-b for a,b in zip(f,c)]; oa=[a-b for a,b in zip(o,c)]
        den=math.sqrt(math.fsum(a*b*b for a,b in zip(w,fa))*math.fsum(a*b*b for a,b in zip(w,oa)))
        out["acc"]=math.fsum(a*b*d for a,b,d in zip(w,fa,oa))/den if den else None
    return out

def crps(members,observation):
    m=list(members)
    if not m or not _number(observation) or any(not _number(x) for x in m): raise ValueError("invalid ensemble")
    n=len(m)
    return math.fsum(abs(x-observation) for x in m)/n-math.fsum(abs(x-y) for x in m for y in m)/(2*n*n)

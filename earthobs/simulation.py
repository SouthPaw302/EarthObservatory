"""Evidence-bound numerical scenarios, not an operational climate forecast.

This narrow baseline computes conservative neighbor diffusion *on an explicitly
provided grid*. It cannot infer winds, forcings, ocean transport or future climate.
Mathematical authority comes from the input and equations, not the renderer.
"""
from __future__ import annotations
import hashlib
import json
import math
import pathlib
from collections.abc import Mapping

SCHEMA="earthobs.scenario.v1"
MAX_CELLS=200_000
MAX_STEPS=128

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def _value(v):
    return type(v) in (int,float) and math.isfinite(v)

def validate_request(req):
    if not isinstance(req,Mapping) or set(req)!={"schema","operation","source_sha256","period","parameters"}:
        raise ValueError("request fields must match versioned contract")
    if req["schema"]!=SCHEMA or req["operation"]!="masked_diffusion_experiment":
        raise ValueError("unsupported schema or solver")
    digest=req["source_sha256"]
    if not isinstance(digest,str) or len(digest)!=64 or any(x not in "0123456789abcdef" for x in digest):
        raise ValueError("invalid source sha256")
    if not isinstance(req["period"],str) or len(req["period"])!=7 or req["period"][4]!="-":
        raise ValueError("period must be YYYY-MM")
    try:
        year,month=map(int,req["period"].split("-"))
    except (ValueError,TypeError):
        raise ValueError("invalid period") from None
    if not 1850<=year<=2200 or not 1<=month<=12:
        raise ValueError("period outside accepted bounds")
    p=req["parameters"]
    if not isinstance(p,Mapping) or set(p)!={"coefficient","steps"}:
        raise ValueError("invalid solver parameter keys")
    if not _value(p["coefficient"]) or not 0<=p["coefficient"]<=0.24:
        raise ValueError("explicit diffusion coefficient must be <= 0.24")
    if type(p["steps"]) is not int or not 1<=p["steps"]<=MAX_STEPS:
        raise ValueError("bounded integer step count required")
    return req

def validate_field(field):
    if not isinstance(field,list) or not field or not isinstance(field[0],list):
        raise ValueError("expected rectangular 2D field")
    rows=len(field);cols=len(field[0])
    if cols<3 or rows<3 or rows*cols>MAX_CELLS or any(not isinstance(row,list) or len(row)!=cols for row in field):
        raise ValueError("grid dimensions exceed limits or are ragged")
    if not any(v is not None for row in field for v in row):
        raise ValueError("empty measurement mask")
    if any(v is not None and (not _value(v) or not -3<=v<=45) for row in field for v in row):
        raise ValueError("invalid SST values")
    return rows,cols

def compute(field,coefficient,steps):
    """No-flux at masked neighbors and poles; periodic longitude.

    Values are exact finite numerical arrays. The source measurements are never
    changed; this is a separate scenario field with a declared toy operator.
    """
    rows,cols=validate_field(field)
    if not _value(coefficient) or not 0<=coefficient<=0.24 or type(steps) is not int or not 1<=steps<=MAX_STEPS:
        raise ValueError("unstable or unbounded numerical parameters")
    data=[row[:] for row in field]
    before=math.fsum(x for row in data for x in row if x is not None)
    for _ in range(steps):
        out=[row[:] for row in data]
        for i in range(rows):
            for j in range(cols):
                value=data[i][j]
                if value is None: continue
                neighbors=[data[i][(j-1)%cols],data[i][(j+1)%cols]]
                neighbors.extend((data[i-1][j] if i>0 else None,data[i+1][j] if i+1<rows else None))
                out[i][j]=value+coefficient*math.fsum(n-value for n in neighbors if n is not None)
        data=out
    after=math.fsum(x for row in data for x in row if x is not None)
    if abs(after-before)>1e-8*max(1,abs(before)):
        raise ArithmeticError("conservation diagnostic failed")
    return {"values_c":data,"valid_cells":sum(v is not None for row in data for v in row),
            "global_unweighted_sum_change_c":after-before,
            "method":"masked four-neighbor numerical diffusion, periodic longitude/no-flux coast and poles",
            "interpretation":"exploratory mathematical scenario, NOT a forecast or measured future temperature"}

def run(request,raw_source,source):
    validate_request(request)
    if not isinstance(raw_source,bytes) or sha(raw_source)!=request["source_sha256"]:
        raise ValueError("source content digest mismatch")
    if not isinstance(source,Mapping) or source.get("kind")!="reconstruction" or source.get("month")!=request["period"] or source.get("units")!="degC":
        raise ValueError("qualified source type, period and units required")
    if source.get("valid_cells")!=10988 or source.get("grid")!=[89,180]:
        raise ValueError("unexpected NOAA ERSST source grid")
    if not isinstance(source.get("values_c"),list):
        raise ValueError("missing original scientific values")
    values=source["values_c"]
    if sum(v is not None for row in values for v in row)!=10988:
        raise ValueError("ocean mask mismatch")
    result=compute(values,request["parameters"]["coefficient"],request["parameters"]["steps"])
    scenario={"schema":"earthobs.scenario-result.v1","classification":"numerical_scenario_not_prediction",
              "request":request,"source":{"name":"NOAA ERSST v5","kind":"reconstruction",
              "month":source["month"],"units":"degC","raw_sha256":sha(raw_source)},
              "result":result,"solver":"earthobs.masked_diffusion.v1"}
    data=canonical(scenario)
    return scenario,{"schema":"earthobs.simulation-receipt.v1","input_sha256":sha(canonical(request)),
                     "source_sha256":sha(raw_source),"output_sha256":sha(data),
                     "solver":"earthobs.masked_diffusion.v1","classification":"scenario_not_observation"}

def verify(scenario,receipt):
    return (receipt.get("schema")=="earthobs.simulation-receipt.v1" and
            receipt.get("input_sha256")==sha(canonical(scenario["request"])) and
            receipt.get("output_sha256")==sha(canonical(scenario)) and
            receipt.get("source_sha256")==scenario["source"]["raw_sha256"] and
            receipt.get("classification")=="scenario_not_observation")

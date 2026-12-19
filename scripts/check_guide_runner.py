"""Qualify an authenticated NeuralMesh worker against one public PO evidence question."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import re
import time
import uuid
from scripts.check_neuralmesh import client_from_env, health, save

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "earthobs.guide-runner-receipt.v1"
QUESTION = ("Which record assesses whether this viewer can show today's rain? "
            "Return just the selected record ID from the supplied evidence, no punctuation.")
EXPECTED = "weather-coverage"
PENDING = {"queued","awaiting-run","result-pending","in_progress","submitted","requested","waiting","pending"}


def knowledge():
    source = (ROOT/"web/guide-evidence.json").read_bytes()
    doc = json.loads(source)
    chosen = [r for r in doc["entries"] if r["id"] in ("weather-coverage","ocean-history","roman-image")]
    if len(chosen) != 3 or doc["schema"] != "earthobs.public-guide.v1":
        raise ValueError("Invalid public records")
    data = json.dumps([{"id":r["id"],"evidence":r["text"]} for r in chosen],sort_keys=True)
    if len(data)>2200:
        raise ValueError("Oversized public context")
    return data,sha256(source).hexdigest()


def runner_id(value):
    if value is None:
        return None
    if not re.fullmatch(r"\d{1,16}",str(value)):
        raise ValueError("Invalid runner identity")
    return str(value)


def run(client,path,*,resume=False,timeout=300,interval=12):
    identity=health(client)
    context,bundle=knowledge()
    common=dict(identity,schema=SCHEMA,bundle_sha256=bundle,expected_evidence=EXPECTED)
    if resume:
        record=json.loads(path.read_bytes())
        if any(record.get(k)!=v for k,v in common.items() if k!="status"):
            raise ValueError("Receipt identity or public context changed")
        uuid.UUID(record["id"])
    else:
        record=dict(common,id=str(uuid.uuid4()),status="reserved")
        save(path,record,create=True)
        response=client.submit(QUESTION,request_id=record["id"],mode="reasoning",context=context,history=[])
        if response.get("id")!=record["id"]:
            raise ValueError("Receipt does not match authorized request")
        record.update(status="submitted",run_id=runner_id(response.get("runId")))
        save(path,record)
    expiry=time.monotonic()+timeout
    while time.monotonic()<expiry:
        response=client.poll(record["id"],run_id=record.get("run_id"))
        actual_run=runner_id(response.get("runId"))
        if response.get("id")!=record["id"] or (actual_run and record.get("run_id") not in (None,actual_run)):
            raise ValueError("Project worker response does not bind request and run")
        if actual_run:record["run_id"]=actual_run
        state=response.get("status")
        if state=="completed":
            answer=response.get("answer") or {}
            origin=answer.get("origin")
            raw=answer.get("output")
            if (response.get("conclusion")!="success" or response.get("error") or
                answer.get("quality")!=[] or not isinstance(raw,str) or raw.strip()!=EXPECTED or
                not record.get("run_id") or not isinstance(origin,str) or not origin or
                "fallback" in origin.lower()):
                record["status"]="rejected";save(path,record)
                raise ValueError("Worker output did not identify the expected evidence")
            record.update(status="verified_evidence_selection",origin=origin,evidence_id=EXPECTED)
            save(path,record)
            return record
        if state not in PENDING:
            raise ValueError("Unknown runner state; do not resubmit")
        record["status"]=state
        save(path,record)
        time.sleep(min(interval,max(0,expiry-time.monotonic())))
    raise TimeoutError("Resume the reserved ID rather than submitting a second job")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt",type=Path,required=True)
    parser.add_argument("--resume",action="store_true")
    args=parser.parse_args()
    result=run(client_from_env(),args.receipt,resume=args.resume)
    print(json.dumps(result,sort_keys=True))

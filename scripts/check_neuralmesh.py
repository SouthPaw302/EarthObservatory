"""Owner-run EarthObservatory qualification for the NeuralMesh project API."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time
import uuid
from urllib.error import HTTPError, URLError

from vendor.neuralmesh.neuralmesh import NeuralMeshClient

PROJECT = "earth-observatory"
SCHEMA = "earthobs.neuralmesh-check.v1"
QUESTION = (
    "Synthetic QA fixture, not observed Earth data. Three hypothetical ocean cells "
    "change by -1, +1, and 0 degrees Celsius. Is the unweighted sum conserved? "
    "Reply with exactly CONSERVED or NOT CONSERVED, without punctuation or any other text."
)


def save(path, value, *, create=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if create:
        # Reserve this ID before the single POST. A rerun must reconcile it.
        with path.open("x", encoding="utf-8") as handle:
            json.dump(value, handle, sort_keys=True)
    else:
        scratch = path.with_suffix(".pending")
        scratch.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
        scratch.replace(path)


def client_from_env():
    token = os.environ.get("NEURALMESH_PROJECT_TOKEN", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", token):
        raise ValueError("EarthObservatory needs its own NEURALMESH_PROJECT_TOKEN")
    return NeuralMeshClient(PROJECT, token)


def health(client):
    result = client.health()
    if (result.get("version") != 1 or result.get("status") != "configured" or result.get("project") != PROJECT or result.get("memory") != "disabled"
            or result.get("ref") != "main" or not re.fullmatch(r"[0-9a-f]{40}", str(result.get("commit", "")))
            or "reasoning" not in result.get("modes", []) or "submit" not in result.get("capabilities", [])):
        raise ValueError("Live NeuralMesh health did not attest scoped stateless main")
    return {"schema":SCHEMA,"project":PROJECT,"status":"authenticated_health",
            "neuralmesh_commit":result["commit"],"ref":"main","memory":"disabled"}


def poll_accepted(client, path, record, timeout, interval=15):
    expiry = time.monotonic() + timeout
    while time.monotonic() < expiry:
        data = client.poll(record["id"], run_id=record.get("run_id"))
        if data.get("id") != record["id"]:
            raise ValueError("Project response does not match the reserved request")
        rid = data.get("runId")
        if rid is not None:
            if not re.fullmatch(r"\d{1,16}", str(rid)) or (record.get("run_id") and str(rid) != record["run_id"]):
                raise ValueError("Unexpected runner identity")
            record["run_id"] = str(rid)
        status = data.get("status")
        if status == "completed":
            answer = data.get("answer") or {}
            output = answer.get("output")
            evidence = answer.get("execution") or {}
            accepted = evidence.get("accepted")
            origin = answer.get("origin")
            if (data.get("conclusion") != "success" or data.get("error") or answer.get("quality") != []
                    or not isinstance(output, str) or output.strip() != "CONSERVED" or not record.get("run_id")
                    or not isinstance(origin, str) or not origin or "fallback" in origin.lower()):
                record["status"] = "rejected"
                save(path,record)
                raise ValueError("Runner receipt or synthetic result did not meet acceptance")
            record.update(status="verified_synthetic_inference", origin=origin,
                          expected_result="CONSERVED", accepted_contributions=accepted if type(accepted) is int else None)
            save(path,record)
            return record
        if status not in {"queued","awaiting-run","result-pending","in_progress","submitted","requested","waiting","pending"}:
            raise ValueError("Unrecognized nonterminal status; reconcile before retrying")
        record["status"] = status
        save(path,record)
        time.sleep(min(interval, max(0, expiry-time.monotonic())))
    raise TimeoutError("Timed out: resume polling the same receipt; do not resubmit")


def run_check(client, path, *, resume=False, timeout=300):
    identity = health(client)
    if resume:
        record=json.loads(path.read_text())
        if (record.get("schema") != SCHEMA or record.get("project") != PROJECT
                or record.get("neuralmesh_commit") != identity["neuralmesh_commit"]
                or record.get("fixture_sha256") != hashlib.sha256(QUESTION.encode()).hexdigest()):
            raise ValueError("Receipt does not belong to this check and runner revision")
        uuid.UUID(record["id"])
    else:
        record = {**identity,"id":str(uuid.uuid4()),"status":"reserved",
                  "fixture_sha256":hashlib.sha256(QUESTION.encode()).hexdigest()}
        save(path,record,create=True)
        data=client.submit(QUESTION, request_id=record["id"], mode="reasoning", context="", history=[])
        if data.get("id") != record["id"]:
            raise ValueError("Dispatch did not acknowledge the reserved ID")
        rid=data.get("runId")
        if rid is not None:
            if not re.fullmatch(r"\d{1,16}", str(rid)):
                raise ValueError("Invalid initial runner identity")
            record["run_id"]=str(rid)
        record["status"]="submitted"
        save(path,record)
    return poll_accepted(client,path,record,timeout)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("health","fixture","resume"))
    p.add_argument("--receipt",type=Path,required=True)
    args=p.parse_args()
    try:
        client=client_from_env()
        if args.operation=="health":
            result=health(client)
            save(args.receipt,result,create=True)
        else:
            result=run_check(client,args.receipt,resume=args.operation=="resume")
    except HTTPError as e:
        if e.code==401:
            raise SystemExit("Project authorization rejected (401). Check the distinct EarthObservatory token.")
        if e.code==503:
            raise SystemExit("NeuralMesh returned 503. Check project access configuration and the deployed runner revision.")
        raise SystemExit(f"NeuralMesh HTTP {e.code}. If a receipt exists, reconcile its ID before another run.")
    except (URLError,TimeoutError,FileExistsError) as e:
        raise SystemExit(f"{type(e).__name__}: reconcile the existing receipt before another submission.")
    except ValueError as e:
        raise SystemExit("Qualification stopped: "+str(e))
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()

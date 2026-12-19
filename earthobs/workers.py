"""Bounded worker envelopes for future authorized distributed execution."""
import json
from .simulation import canonical,sha

def request(scenario,receipt,engine="Godot4"):
    if engine not in ("Godot4","GodRender"):raise ValueError("unsupported renderer")
    from .simulation import verify
    if not verify(scenario,receipt):raise ValueError("unverified scenario")
    return {"schema":"earthobs.worker-request.v1","project":"EarthObservatory",
            "task":"render_verified_scenario","renderer":engine,
            "source_sha256":receipt["source_sha256"],
            "scenario_sha256":receipt["output_sha256"],
            "max_workers":1,"max_outputs":1,
            "execution":"requires_explicit_authorized_dispatch",
            "classification":"numerical_scenario_not_prediction"}

def validate_receipt(envelope,receipt):
    if set(receipt)!={"schema","project","scenario_sha256","status","render_sha256"}:
        return False
    if receipt["schema"]!="earthobs.worker-receipt.v1" or receipt["project"]!="EarthObservatory":
        return False
    if receipt["scenario_sha256"]!=envelope["scenario_sha256"]:
        return False
    if receipt["status"] not in ("failed","completed"):return False
    digest=receipt["render_sha256"]
    return (digest is None and receipt["status"]=="failed") or (
        receipt["status"]=="completed" and isinstance(digest,str) and len(digest)==64 and
        all(x in "0123456789abcdef" for x in digest))

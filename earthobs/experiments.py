"""Project-scoped reproducible scientific experiment library and render summaries.

No claim of physically validated climate projection. Every result originates from
a checksum-matched, strictly admitted NOAA ERSST source and bounded solver.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from .simulation import SCHEMA,canonical,sha,run,verify,validate_request

PARAMETERS=((0.0,8),(0.06,8),(0.12,8))
LIBRARY_SCHEMA="earthobs.experiment-library.v1"
MAX_BYTES=25_000_000

def run_batch(source_bytes,source,parameters=PARAMETERS):
    """No implicit source selection or fabricated inputs."""
    if not isinstance(parameters,(tuple,list)) or not 1<=len(parameters)<=12:
        raise ValueError("bounded sweep must have 1–12 variants")
    entries=[]
    seen=set()
    for coefficient,steps in parameters:
        request={"schema":SCHEMA,"operation":"masked_diffusion_experiment",
                 "source_sha256":sha(source_bytes),"period":source["month"],
                 "parameters":{"coefficient":coefficient,"steps":steps}}
        validate_request(request)
        key=(coefficient,steps)
        if key in seen:raise ValueError("duplicate experiment parameters")
        seen.add(key)
        scenario,receipt=run(request,source_bytes,source)
        if not verify(scenario,receipt):raise ValueError("unverified solver result")
        v=[x for row in scenario["result"]["values_c"] for x in row if x is not None]
        summary={"output_sha256":receipt["output_sha256"],"source_sha256":receipt["source_sha256"],
                 "period":source["month"],"parameters":request["parameters"],
                 "classification":scenario["classification"],"valid_cells":len(v),
                 "min_c":min(v),"max_c":max(v),"mean_c":sum(v)/len(v),
                 "sum_change_c":scenario["result"]["global_unweighted_sum_change_c"],
                 "solver":scenario["solver"]}
        entries.append((scenario,receipt,summary))
    return entries

class ExperimentLibrary:
    """Private local SQLite index. Stores immutable, digest-addressed scenario bytes."""
    def __init__(self,root):
        self.root=Path(root).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        if self.root.is_symlink():raise ValueError("symlinked library forbidden")
        self.objects=self.root/"objects"
        self.objects.mkdir(exist_ok=True)
        self.db=sqlite3.connect(self.root/"index.sqlite3")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("CREATE TABLE IF NOT EXISTS runs (digest TEXT PRIMARY KEY, source TEXT NOT NULL, period TEXT NOT NULL, solver TEXT NOT NULL, metadata BLOB NOT NULL, receipt BLOB NOT NULL)")
        self.db.commit()

    def __enter__(self):return self
    def __exit__(self,*args):self.db.close()

    def add(self,scenario,receipt,summary):
        if not verify(scenario,receipt):raise ValueError("tampered scientific scenario")
        content=canonical(scenario)
        digest=sha(content)
        if len(content)>MAX_BYTES:raise ValueError("scenario exceeds library byte cap")
        if digest!=summary.get("output_sha256"):raise ValueError("summary digest mismatch")
        path=self.objects/(digest+".json")
        if path.is_symlink():raise ValueError("object symlink forbidden")
        if path.exists():
            if sha(path.read_bytes())!=digest:raise ValueError("existing object corrupted")
        else:
            with tempfile.NamedTemporaryFile(mode="wb",dir=self.objects,prefix=".pending-",delete=False) as file:
                file.write(content);filename=file.name
            try:
                os.replace(filename,path)
            finally:
                if os.path.exists(filename):os.unlink(filename)
        self.db.execute("INSERT OR IGNORE INTO runs(digest,source,period,solver,metadata,receipt) VALUES(?,?,?,?,?,?)",
                        (digest,receipt["source_sha256"],scenario["source"]["month"],scenario["solver"],canonical(summary),canonical(receipt)))
        self.db.commit()
        return digest

    def get(self,digest):
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("invalid object digest")
        row=self.db.execute("SELECT metadata,receipt FROM runs WHERE digest=?",(digest,)).fetchone()
        if row is None:raise KeyError("unknown scenario")
        path=self.objects/(digest+".json")
        if path.is_symlink() or not path.is_file():raise ValueError("missing or redirected object")
        content=path.read_bytes()
        if sha(content)!=digest:raise ValueError("scenario bytes corrupted")
        scenario=json.loads(content)
        receipt=json.loads(row[1])
        if not verify(scenario,receipt):raise ValueError("invalid persisted receipt")
        return scenario,receipt,json.loads(row[0])

    def list(self):
        rows=self.db.execute("SELECT metadata FROM runs ORDER BY digest").fetchall()
        return [json.loads(r[0]) for r in rows]

def render_manifest(records):
    """No raw archive fields are exposed to browser; immutable summaries only."""
    if not records:raise ValueError("no admitted experiments")
    return {"schema":LIBRARY_SCHEMA,
            "classification":"numerical_experiment_not_forecast",
            "description":"NOAA ERSST v5 source-backed sensitivity experiments, not predictive ocean physics",
            "entries":records,"render_engine":"Godot4","live_computation":False,
            "offline_godrender":"handoff_only"}

"""Original reference contracts. No network, remote execution or storage side effects."""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import hashlib,json,re
from urllib.parse import urlsplit

_HEX=re.compile(r"[a-f0-9]{64}")
_ID=re.compile(r"[A-Za-z0-9_-]{1,64}")
KINDS=frozenset(("observation","retrieval","reanalysis","forecast","simulation","proxy","reconstruction"))
OPS=frozenset(("decode","aggregate","score","render","audit"))

def digest(raw):
    if not isinstance(raw,bytes): raise ValueError("bytes required")
    return hashlib.sha256(raw).hexdigest()

def _valid_id(s):
    return isinstance(s,str) and _ID.fullmatch(s) is not None

def _hash(s):
    return isinstance(s,str) and _HEX.fullmatch(s) is not None

def _utc(s):
    if not isinstance(s,str): raise ValueError("UTC string required")
    d=datetime.fromisoformat(s.replace("Z","+00:00"))
    if d.tzinfo is None or d.utcoffset()!=timezone.utc.utcoffset(d): raise ValueError("UTC timestamp required")
    return d

def _positive(n):
    return type(n) is int and n>0

def _text(s):
    return isinstance(s,str) and bool(s.strip()) and len(s)<=512

@dataclass(frozen=True)
class SourceReceipt:
    source_id:str
    version:str
    url:str
    retrieved_utc:str
    kind:str
    units:str
    coverage:str
    sha256:str
    size:int
    rights:str
    def __post_init__(self):
        if not _valid_id(self.source_id) or not all(_text(s) for s in (self.version,self.units,self.coverage,self.rights)):
            raise ValueError("required metadata")
        u=urlsplit(self.url)
        if u.scheme!="https" or not u.hostname or u.username or u.password or u.fragment or u.query:
            raise ValueError("credential-free HTTPS source URL required")
        _utc(self.retrieved_utc)
        if self.kind not in KINDS or not _hash(self.sha256) or not _positive(self.size):
            raise ValueError("invalid evidence record")
    def verify(self,raw):
        return isinstance(raw,bytes) and len(raw)==self.size and digest(raw)==self.sha256
    def identity(self):
        return digest(json.dumps(asdict(self),sort_keys=True,separators=(",",":"),ensure_ascii=True).encode())

@dataclass(frozen=True)
class Job:
    task_id:str
    input_sha256:str
    operation:str
    estimated_bytes:int
    def __post_init__(self):
        if not _valid_id(self.task_id) or not _hash(self.input_sha256) or self.operation not in OPS or not _positive(self.estimated_bytes):
            raise ValueError("invalid task")

def admit(jobs,max_workers,max_bytes):
    if not _positive(max_workers) or max_workers>20 or not _positive(max_bytes):
        raise ValueError("invalid resource ceiling")
    tasks=list(jobs)
    if any(not isinstance(j,Job) for j in tasks) or len({j.task_id for j in tasks})!=len(tasks):
        raise ValueError("invalid or duplicate jobs")
    accepted=[]; deferred=[]; used=0
    for j in tasks:
        if len(accepted)<max_workers and used+j.estimated_bytes<=max_bytes:
            accepted.append(j.task_id); used+=j.estimated_bytes
        else: deferred.append(j.task_id)
    return {"admitted":accepted,"deferred":deferred,"estimated_bytes":used,"worker_limit":max_workers,"byte_limit":max_bytes,"execution":"not_dispatched"}

@dataclass(frozen=True)
class RenderReceipt:
    input_sha256:str
    output_sha256:str
    renderer_version:str
    def __post_init__(self):
        if not _hash(self.input_sha256) or not _hash(self.output_sha256) or not _text(self.renderer_version): raise ValueError("invalid render receipt")
    def verify(self,source,output):
        return isinstance(source,bytes) and isinstance(output,bytes) and digest(source)==self.input_sha256 and digest(output)==self.output_sha256

def freshness(retrieved_utc,now_utc,max_age_seconds,failed=False):
    if not _positive(max_age_seconds) or type(failed) is not bool: raise ValueError("invalid freshness policy")
    now=_utc(now_utc)
    if failed: return "failed"
    if retrieved_utc is None: return "missing"
    age=(now-_utc(retrieved_utc)).total_seconds()
    if age<0: raise ValueError("future receipt")
    return "available" if age<=max_age_seconds else "stale"

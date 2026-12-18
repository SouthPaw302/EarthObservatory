"""Durable content-addressed reference archive for bounded scientific inputs."""
from contextlib import contextmanager
from dataclasses import asdict
import json,os,sqlite3
from pathlib import Path
from .contracts import SourceReceipt,digest

CAP=64*1024**2
SCHEMA="""
CREATE TABLE IF NOT EXISTS blobs(sha TEXT PRIMARY KEY, raw BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, source TEXT NOT NULL, version TEXT NOT NULL, sha TEXT NOT NULL REFERENCES blobs(sha), metadata TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS source_versions ON receipts(source,version);
CREATE TABLE IF NOT EXISTS active(source TEXT PRIMARY KEY, receipt TEXT NOT NULL REFERENCES receipts(id));
"""
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True)
class Archive:
    def __init__(self,path,create=True):
        self.path=Path(path)
        if not create and not self.path.is_file(): raise FileNotFoundError(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if self.path.is_symlink(): raise ValueError("symlink database denied")
        fd=os.open(self.path,os.O_CREAT|os.O_RDWR,0o600);os.close(fd)
        self.db=sqlite3.connect(self.path,timeout=30)
        self.db.execute("PRAGMA foreign_keys=ON")
        version=self.db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0,1) or (version==0 and (not create or self.db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone())):
            self.db.close();raise ValueError("unrecognized archive")
        if version==0:
            self.db.executescript(SCHEMA);self.db.execute("PRAGMA user_version=1");self.db.commit()
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
    def __enter__(self):return self
    def __exit__(self,*args):self.db.close()
    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try: yield
        except BaseException:self.db.rollback();raise
        else:self.db.commit()
    def ingest(self,r,raw,activate=False):
        if not isinstance(r,SourceReceipt) or not isinstance(raw,bytes) or len(raw)>CAP or not r.verify(raw):
            raise ValueError("receipt or content mismatch")
        key=r.identity()
        with self.transaction():
            old=self.db.execute("SELECT receipt FROM active WHERE source=?",(r.source_id,)).fetchone()
            if old and old[0]!=key and not activate: raise ValueError("explicit revision activation required")
            self.db.execute("INSERT OR IGNORE INTO blobs VALUES(?,?)",(r.sha256,raw))
            actual=self.db.execute("SELECT raw FROM blobs WHERE sha=?",(r.sha256,)).fetchone()[0]
            if actual!=raw: raise ValueError("stored blob integrity failure")
            self.db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?,?,?,?)",(key,r.source_id,r.version,r.sha256,canonical(asdict(r))))
            self.db.execute("INSERT INTO active VALUES(?,?) ON CONFLICT(source) DO UPDATE SET receipt=excluded.receipt",(r.source_id,key))
        return key
    def read(self,key):
        row=self.db.execute("SELECT r.metadata,b.raw,r.sha,r.source,r.version FROM receipts r JOIN blobs b ON b.sha=r.sha WHERE r.id=?",(key,)).fetchone()
        if row is None:raise KeyError(key)
        r=SourceReceipt(**json.loads(row[0]))
        if r.identity()!=key or not r.verify(row[1]) or (r.sha256,r.source_id,r.version)!=row[2:]:
            raise ValueError("archive integrity failure")
        return r,row[1]
    def active(self,source):
        row=self.db.execute("SELECT receipt FROM active WHERE source=?",(source,)).fetchone()
        if row is None:raise KeyError(source)
        return self.read(row[0])
    def audit(self):
        if self.db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or self.db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("database integrity failure")
        keys=[r[0] for r in self.db.execute("SELECT id FROM receipts ORDER BY id")]
        for k in keys:self.read(k)
        for sha,raw in self.db.execute("SELECT sha,raw FROM blobs"):
            if digest(raw)!=sha:raise ValueError("blob corruption")
        if self.db.execute("SELECT 1 FROM active a JOIN receipts r ON r.id=a.receipt WHERE a.source!=r.source").fetchone():
            raise ValueError("active source mismatch")
        return {"receipts":len(keys),"blobs":self.db.execute("SELECT count(*) FROM blobs").fetchone()[0],"active":dict(self.db.execute("SELECT source,receipt FROM active ORDER BY source"))}
    def backup(self,destination):
        dest=Path(destination)
        self.audit()
        dest.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        try:
            with sqlite3.connect(dest) as conn:self.db.backup(conn)
            with Archive(dest,create=False) as copy:copy.audit()
        except BaseException:
            dest.unlink(missing_ok=True);raise
        return dest

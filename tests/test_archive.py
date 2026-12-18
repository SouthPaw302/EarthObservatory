import tempfile,unittest
from pathlib import Path
from dataclasses import replace
from earthobs.archive import Archive
from earthobs.contracts import SourceReceipt,digest

def receipt(raw,version="v1",source="fixture"):
    return SourceReceipt(source,version,"https://example.org/data","2020-01-01T00:00:00Z","observation","K","synthetic test",digest(raw),len(raw),"fixture only")
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/"science.sqlite"
    def test_reopen_and_idempotence(self):
        r=receipt(b"abc")
        with Archive(self.p) as a:
            k=a.ingest(r,b"abc");self.assertEqual(a.ingest(r,b"abc"),k)
        with Archive(self.p,False) as a:
            self.assertEqual(a.active("fixture"),(r,b"abc"));self.assertEqual(a.audit()["receipts"],1)
    def test_revision_gate(self):
        r=receipt(b"a");s=receipt(b"b","v2")
        with Archive(self.p) as a:
            old=a.ingest(r,b"a")
            with self.assertRaises(ValueError):a.ingest(s,b"b")
            self.assertEqual(a.audit()["receipts"],1)
            a.ingest(s,b"b",True)
            self.assertEqual(a.read(old),(r,b"a"));self.assertEqual(a.active("fixture"),(s,b"b"))
    def test_dedup(self):
        with Archive(self.p) as a:
            a.ingest(receipt(b"a"),b"a");a.ingest(receipt(b"a",source="other"),b"a")
            self.assertEqual(a.audit()["blobs"],1);self.assertEqual(a.audit()["receipts"],2)
    def test_bad_content(self):
        with Archive(self.p) as a:
            with self.assertRaises(ValueError):a.ingest(receipt(b"a"),b"b")
            self.assertEqual(a.audit()["receipts"],0)
    def test_backup(self):
        b=self.p.with_name("backup.sqlite")
        with Archive(self.p) as a:
            a.ingest(receipt(b"a"),b"a");a.backup(b)
            with self.assertRaises(FileExistsError):a.backup(b)
        with Archive(b,False) as a:self.assertEqual(a.active("fixture")[1],b"a")
    def test_corrupt_blob(self):
        with Archive(self.p) as a:
            a.ingest(receipt(b"a"),b"a")
            a.db.execute("UPDATE blobs SET raw=?",(b"b",));a.db.commit()
            with self.assertRaises(ValueError):a.audit()
    def test_missing_db(self):
        with self.assertRaises(FileNotFoundError):Archive(self.p,False)
    def test_wrong_database(self):
        import sqlite3
        with sqlite3.connect(self.p) as c:c.execute("CREATE TABLE unrelated(x)")
        with self.assertRaises(ValueError):Archive(self.p)
if __name__=="__main__":unittest.main()

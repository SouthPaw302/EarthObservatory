import unittest
from dataclasses import replace
from earthobs.contracts import SourceReceipt,Job,RenderReceipt,digest,admit,freshness

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.r=SourceReceipt("fixture","v1","https://example.org/data","2020-01-01T00:00:00Z","observation","K","synthetic fixture",digest(b"abc"),3,"unknown")
    def test_receipt_verifies(self):
        self.assertTrue(self.r.verify(b"abc"))
        self.assertFalse(self.r.verify(b"abd"))
        self.assertFalse(self.r.verify(b"abcd"))
    def test_identity_stable(self):
        self.assertEqual(self.r.identity(),replace(self.r).identity())
        self.assertNotEqual(self.r.identity(),replace(self.r,version="v2").identity())
    def test_reject_bad_hash(self):
        with self.assertRaises(ValueError): replace(self.r,sha256="x")
    def test_reject_credentials(self):
        for url in ("http://example.org","https://user:pass@example.org","https://example.org?secret=key"):
            with self.assertRaises(ValueError): replace(self.r,url=url)
    def test_reject_non_utc(self):
        with self.assertRaises(ValueError): replace(self.r,retrieved_utc="2020-01-01T01:00:00+01:00")
    def test_reject_kind(self):
        with self.assertRaises(ValueError): replace(self.r,kind="AI")
    def test_admission(self):
        js=[Job(str(i),self.r.sha256,"decode",n) for i,n in enumerate((4,20,5,1))]
        self.assertEqual(admit(js,2,9)["admitted"],["0","2"])
        self.assertEqual(admit(js,2,9)["deferred"],["1","3"])
        self.assertEqual(admit(js,2,9)["execution"],"not_dispatched")
    def test_limits(self):
        with self.assertRaises(ValueError): admit([],21,100)
        with self.assertRaises(ValueError): Job("a",self.r.sha256,"shell",2)
    def test_duplicate(self):
        j=Job("a",self.r.sha256,"score",1)
        with self.assertRaises(ValueError): admit([j,j],2,10)
    def test_render_hash(self):
        r=RenderReceipt(digest(b"a"),digest(b"b"),"fixture")
        self.assertTrue(r.verify(b"a",b"b"))
        self.assertFalse(r.verify(b"a",b"c"))
    def test_freshness(self):
        now="2020-01-01T01:00:00Z"
        self.assertEqual(freshness(None,now,3600),"missing")
        self.assertEqual(freshness(self.r.retrieved_utc,now,3600),"available")
        self.assertEqual(freshness(self.r.retrieved_utc,now,3599),"stale")
        self.assertEqual(freshness(None,now,3600,True),"failed")
        with self.assertRaises(ValueError): freshness(now,self.r.retrieved_utc,3600)

if __name__=="__main__": unittest.main()

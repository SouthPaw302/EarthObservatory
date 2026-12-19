import json
from pathlib import Path
import tempfile
import unittest

from scripts.check_neuralmesh import PROJECT, health, run_check


class Fixture:
    def __init__(self):
        self.submits = 0
        self.ack = None
        self.current = {"version":1,"status":"configured","project":PROJECT,"memory":"disabled",
                        "ref":"main","commit":"a"*40,"modes":["reasoning"],"capabilities":["submit","poll"]}
        self.override = {}
        self.drop = False

    def health(self):
        return self.current

    def submit(self, message, *, request_id, mode, context, history):
        assert "Synthetic QA fixture" in message and mode == "reasoning" and not context and not history
        self.submits += 1
        self.ack=request_id
        if self.drop:
            raise TimeoutError("network dropped after submit")
        return {"id":request_id,"status":"submitted","runId":12345}

    def poll(self, request_id, *, run_id):
        assert request_id == self.ack
        if run_id:
            assert run_id == "12345"
        return {"id":request_id,"runId":12345,"status":"completed","conclusion":"success",
                "answer":{"output":"CONSERVED","origin":"mock_runner","quality":[],
                          "execution":{"accepted":8}},**self.override}


class NeuralMeshCheckTests(unittest.TestCase):
    def test_scoped_health_rejects_invalid_deployments(self):
        for key, bad in (("project","other"),("memory","owner"),("commit","short"),("ref","feature"),("status","unverified")):
            f=Fixture()
            f.current[key]=bad
            with self.assertRaises(ValueError):
                health(f)
            self.assertEqual(f.submits,0)

    def test_success_reconciles_run_id_and_rejects_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"run.json"
            f=Fixture()
            result=run_check(f,path)
            self.assertEqual(result["accepted_contributions"],8)
            self.assertEqual(result["run_id"],"12345")
            self.assertEqual(result["status"],"verified_synthetic_inference")
            with self.assertRaises(FileExistsError):
                run_check(f,path)
            self.assertEqual(f.submits,1)

    def test_ambiguous_submission_resumes_original_id(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"run.json"
            f=Fixture()
            f.drop=True
            with self.assertRaises(TimeoutError):
                run_check(f,path)
            self.assertEqual(json.loads(path.read_text())["id"],f.ack)
            self.assertEqual(run_check(f,path,resume=True)["status"],"verified_synthetic_inference")
            self.assertEqual(f.submits,1)

    def test_rejects_fallback_wrong_ids_and_unqualified_results(self):
        for override in ({"id":"wrong"},{"runId":67890},{"conclusion":"failure"},*(dict(answer=answer) for answer in [
            {"output":"CONSERVED","origin":"fallback","quality":[]},
            {"output":"CONSERVED","origin":"mesh","quality":["unsupported"]},
            {"output":"NOT CONSERVED","origin":"mesh","quality":[]}])):
            with self.subTest(override=override), tempfile.TemporaryDirectory() as temp:
                f=Fixture()
                f.override=override
                with self.assertRaises(ValueError):
                    run_check(f,Path(temp)/"test.json")

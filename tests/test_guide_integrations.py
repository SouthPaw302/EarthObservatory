import json
from pathlib import Path
import tempfile
import unittest

from scripts.check_guide_runner import run
from scripts.private_guide import read,match,SCHEMA,PROJECT


class Client:
    def __init__(self, pick="weather-coverage",changed=False):
        self.calls=0
        self.pick=pick
        self.changed=changed

    def health(self):
        return dict(version=1,status="configured",project="earth-observatory",memory="disabled",
                    ref="main",commit="a"*40,modes=["reasoning"],capabilities=["submit"])

    def submit(self,question,*,request_id,mode,context,history):
        self.calls+=1
        self.context=context
        return {"id":request_id,"runId":123}

    def poll(self,request_id,*,run_id):
        return {"id":request_id,"runId":124 if self.changed else 123,"status":"completed","conclusion":"success",
                "answer":{"output":self.pick,"origin":"independent-cortex","quality":[]}}


class TestGuide(unittest.TestCase):
    def test_runner_accepts_only_bounded_public_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json"
            client=Client()
            proof=run(client,path,interval=0)
            self.assertEqual(proof["status"],"verified_evidence_selection")
            self.assertEqual(client.calls,1)
            self.assertIn("weather-coverage",client.context)
            self.assertEqual(json.loads(path.read_text()),proof)
            self.assertEqual(run(client,path,resume=True,interval=0),proof)
            self.assertEqual(client.calls,1)
            self.assertNotIn("context",proof)
            for i, wrong in enumerate((Client("private-result"),Client(changed=True))):
                with self.assertRaises(ValueError):
                    run(wrong,Path(directory)/str(i),interval=0)

    def test_private_search_is_limited_to_one_project(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/"notes.json"
            row=dict(project=PROJECT,title="Asheville",excerpt="Reviewed terrain camera.",source_id="TerrainNotes123")
            doc=dict(schema=SCHEMA,project=PROJECT,records=[row])
            source.write_text(json.dumps(doc))
            self.assertEqual(match("terrain",read(source)),[row])
            doc["records"].append(dict(row,project="OtherProject"))
            source.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                read(source)

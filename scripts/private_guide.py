"""Search an explicitly approved, locally synchronized PO Drive memory export.

No network access, no server endpoint, no calls to a runner, and never an output
under web/. Run on the owner's computer with an isolated project's export.
"""
import argparse
import json
from pathlib import Path
import re

MAX_BYTES = 1_000_000
PROJECT = "earth-observatory"
SCHEMA = "earthobs.private-guide.v1"


def read(path):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("The approved project export exceeds the input budget")
    with path.open("rb") as handle:
        data=handle.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:
        raise ValueError("The export exceeds the input budget")
    doc=json.loads(data)
    if not isinstance(doc,dict) or doc.get("schema")!=SCHEMA or doc.get("project")!=PROJECT:
        raise ValueError("Not a Planetary Overwatch project export")
    rows=doc.get("records")
    if not isinstance(rows,list) or len(rows)>1000:
        raise ValueError("Too many records")
    for row in rows:
        if (not isinstance(row,dict) or row.get("project")!=PROJECT or
            not isinstance(row.get("source_id"),str) or
            not re.fullmatch(r"[A-Za-z0-9_-]{12,128}",row["source_id"]) or
            not isinstance(row.get("title"),str) or not 0<len(row["title"])<=150 or
            not isinstance(row.get("excerpt"),str) or not 0<len(row["excerpt"])<=2000):
            raise ValueError("Mixed-project data or invalid record; not searched")
    return rows


def match(search,rows):
    terms=set(re.findall(r"[a-z0-9]{3,}",search.casefold()))
    scores=[]
    for row in rows:
        corpus=set(re.findall(r"[a-z0-9]{3,}",(row["title"]+" "+row["excerpt"]).casefold()))
        score=len(corpus & terms)
        if score:scores.append((score,row))
    return [row for _,row in sorted(scores,key=lambda pair:-pair[0])[:3]]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-drive-export",type=Path,required=True)
    parser.add_argument("query",help="Shown only in this local command and private terminal")
    a=parser.parse_args()
    if not 1<=len(a.query)<=240:parser.error("Please give a question up to 240 characters")
    print(json.dumps({"project":PROJECT,"visibility":"local-private",
                      "matches":match(a.query,read(a.local_drive_export))},ensure_ascii=True))

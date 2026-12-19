import assert from "node:assert/strict";
import test from "node:test";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {weatherArchive} from "../web/weather-layer.mjs";

const archive= new URL("../web/weather-assets/",import.meta.url);
const data=JSON.parse(readFileSync(new URL("manifest.json",archive)));
test("three ordered, same-source evidence frames have intact, different WebP payloads",()=>{
 const frames=weatherArchive(data);
 assert.equal(frames.length,3);
 assert.equal(frames[0].utc,"2026-12-18T15:00:00Z");
 assert.equal(frames.at(-1).utc,"2026-12-18T15:40:00Z");
 assert.equal(new Set(data.frames.map(x=>x.source_sha256)).size,3);
 assert.equal(new Set(data.frames.map(x=>x.sha256)).size,3);
 for(const x of data.frames){
  const bytes=readFileSync(new URL(x.src,archive));
  assert.equal(bytes.length,x.bytes);
  assert.equal(bytes.subarray(0,4).toString(),"RIFF");
  assert.equal(bytes.subarray(8,12).toString(),"WEBP");
  assert.equal(createHash("sha256").update(bytes).digest("hex"),x.sha256);
  assert.deepEqual(x.dimensions,[544,544]);
 }
});
test("rejects reordered frames and off-origin or mismatched observations",()=>{
 assert.throws(()=>weatherArchive({...data,archive:false}));
 assert.throws(()=>weatherArchive({...data,frames:data.frames.toReversed()}));
 for(const patch of [{src:"../x.webp"},{source_url:"https://example.org"},{utc:"2026-12-18T14:59:00Z"}]){
  assert.throws(()=>weatherArchive({...data,frames:[{...data.frames[0],...patch},...data.frames.slice(1)]}));
 }
});

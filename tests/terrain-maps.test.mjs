import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {validateImage,validateRoads,classify} from "../web/terrain-maps.mjs";

const asset = name => readFileSync(new URL("../web/terrain-maps/"+name,import.meta.url));
const json = name => JSON.parse(asset(name));
test("published aerial crop is full, pinned and paired to the documented bounds", ()=>{
  const meta=validateImage(json("imagery.json"));
  const image=asset(meta.filename);
  assert.equal(meta.acquisition_label,"August 29, 2025");
  assert.equal(createHash("sha256").update(image).digest("hex"),meta.sha256);
  assert.ok(image.length>20000&&image.length<550000);
  assert.equal(image.readUInt16BE(0),0xffd8);
  assert.throws(()=>validateImage({...meta,bbox:[0,0,0,0]}));
  assert.throws(()=>validateImage({...meta,source:"https://invalid.example/"}));
});
test("standalone attributed OSM source contains real, clipped roads and labels", ()=>{
  const r=validateRoads(json("roads.json"));
  assert.equal(r.attribution,"© OpenStreetMap contributors");
  assert.equal(r.license,"ODbL-1.0");
  assert.equal(r.roads.length,191);
  assert(r.roads.some(x=>x.name==="Patton Avenue"));
  assert(r.places.some(x=>x.name==="Asheville Pinball Museum"));
  assert.equal(classify("primary"),3);
  assert.throws(()=>validateRoads({...r,roads:[{class:"primary",name:"bad",segments:[[[0,1],[513,2]]]}]}));
});

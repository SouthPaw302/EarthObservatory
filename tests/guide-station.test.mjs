import assert from "node:assert/strict";
import test from "node:test";
import {qualify} from "../netlify/functions/avl-weather.mjs";
import {exactRank,records} from "../web/guide-core.mjs";
import {readFileSync} from "node:fs";
const obsTime=Date.parse("2026-12-19T04:00:00Z")/1000,now=Date.parse("2026-12-19T05:00:00Z");
const listing=JSON.parse(readFileSync(new URL("../web/guide-evidence.json",import.meta.url)));
test("only accepts a recent Asheville observation; preserves unavailable fields",()=>{
  const row={icaoId:"KAVL",obsTime,temp:0,wspd:7,dewp:null};
  const out=qualify([row],now);
  assert.equal(out.temperature_c,0);assert.equal(out.wind_knots,7);assert.equal(out.dewpoint_c,null);
  assert.throws(()=>qualify([row],Date.parse("2026-12-20")));
  assert.throws(()=>qualify([{...row,icaoId:"KCLT"}],now));
});
test("guide labels missing radar and returns no invented answers",()=>{
  const entries=records(listing);
  assert.equal(exactRank("Do you have radar for today's weather?",entries)[0].id,"weather-coverage");
  assert.deepEqual(exactRank("recipe for focaccia",entries),[]);
});

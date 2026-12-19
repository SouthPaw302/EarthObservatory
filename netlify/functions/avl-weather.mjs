// Fixed public source. No user inputs, tokens, filesystem access or open proxy.
const source="https://aviationweather.gov/api/data/metar?ids=KAVL&format=json";
const MAX_BYTES=60_000;
export function qualify(rows,now=Date.now()){
  if(!Array.isArray(rows)||!rows.length||rows.length>12||
     rows.some(row=>row?.icaoId!=="KAVL"||!Number.isSafeInteger(row.obsTime)))throw Error("Invalid station or observation time");
  const p=rows.reduce((a,b)=>a.obsTime>b.obsTime?a:b);
  const time=p.obsTime*1000;
  if(time>now+300000||now-time>4*3600000)throw Error("Observation is not recent");
  const value=(n,lo,hi)=>Number.isFinite(n)&&n>=lo&&n<=hi?n:null;
  const result={schema:"earthobs.station-observation.v1",station:"KAVL",observed_utc:new Date(time).toISOString(),
    temperature_c:value(p.temp,-60,60),wind_knots:value(p.wspd,0,140),dewpoint_c:value(p.dewp,-80,60),
    source,interpretation:"Airport METAR only, not conditions on the terrain tile and not a forecast"};
  if([result.temperature_c,result.wind_knots,result.dewpoint_c].every(x=>x===null))throw Error("No qualified observations");
  return result;
}
export default async function handler(request){
  const headers={"content-type":"application/json; charset=utf-8","x-content-type-options":"nosniff"};
  if(request.method!=="GET")return new Response("{}",{status:405,headers:{...headers,"allow":"GET"}});
  try{
    const r=await fetch(source,{headers:{"accept":"application/json","user-agent":"PlanetaryOverwatch (https://planetaryoverwatch.netlify.app)"},redirect:"error",signal:AbortSignal.timeout(7500)});
    if(!r.ok||!r.body||Number(r.headers.get("content-length"))>MAX_BYTES)throw Error("No usable observation");
    const reader=r.body.getReader();
    const parts=[];let size=0;
    try{
      while(true){
        const {value,done}=await reader.read();
        if(done)break;
        size+=value.byteLength;
        if(size>MAX_BYTES)throw Error("Oversized observation");
        parts.push(value);
      }
    }finally{await reader.cancel().catch(()=>{});}
    const out=qualify(JSON.parse(Buffer.concat(parts).toString("utf8")));
    return new Response(JSON.stringify(out),{headers:{...headers,"cache-control":"public, max-age=120","netlify-cdn-cache-control":"public, s-maxage=240"}});
  }catch{return new Response(JSON.stringify({status:"unavailable"}),{status:503,headers:{...headers,"cache-control":"no-store"}});}
}

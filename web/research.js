"use strict";
(() => {
const id=x=>document.getElementById(x);
const set=(el,text)=>{el.textContent=String(text)};
const item=(tag,text,parent)=>{const el=document.createElement(tag);if(text!=null)el.textContent=String(text);parent.appendChild(el);return el;};
const fmt=x=>Number(x).toFixed(4);
function parseNumbers(value,label,optional=false) {
  if(optional && !value.trim()) return null;
  const terms=value.split(/[\s,;]+/).filter(Boolean);
  if(!terms.length || terms.length>10000) throw Error(label+": enter 1–10000 finite values");
  return terms.map(v=>{if(!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(v))throw Error(label+": invalid number");const n=Number(v);if(!Number.isFinite(n))throw Error(label+": nonfinite number");return n;});
}
function calculate(){
  const out=id("calc-result");
  try{
    const f=parseNumbers(id("forecast-values").value,"Forecast");
    const o=parseNumbers(id("observed-values").value,"Observations");
    const ws=parseNumbers(id("weight-values").value,"Weights",true)||Array(f.length).fill(1);
    if(f.length!==o.length||f.length!==ws.length)throw Error("Forecast, observations and weights must have identical lengths");
    if(ws.some(w=>w<=0))throw Error("Weights must be positive");
    const total=ws.reduce((sum,w)=>sum+w,0);
    if(!(total>0)||!Number.isFinite(total))throw Error("Invalid total weight");
    let bias=0,mae=0,sq=0;
    for(let i=0;i<f.length;i++){const e=f[i]-o[i],w=ws[i]/total;bias+=e*w;mae+=Math.abs(e)*w;sq+=e*e*w;}
    if(![bias,mae,sq].every(Number.isFinite))throw Error("Arithmetic overflow");
    set(out,"User-provided paired data (not scientifically verified)\nPairs: "+f.length+"\nBias: "+fmt(bias)+"\nMAE: "+fmt(mae)+"\nRMSE: "+fmt(Math.sqrt(sq))+"\nNo model-skill claim implied.");
  }catch(e){set(out,"Cannot calculate: "+e.message)}
}
id("calculate-scores").addEventListener("click",calculate);
fetch("/research.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Research manifest unavailable");return r.json()}).then(data=>{
  if(data.version!==1||!data.models||!data.evidence||!data.research_gates)throw Error("Unexpected research manifest");
  set(id("research-status"),"Qualified bounded sample · "+data.evidence.common_cycle_utc+" initialization · "+data.evidence.valid_utc+" valid · "+data.stations_in_sample+" station reports. No live service.");
  const cards=id("model-cards");
  for(const key of ["gfs","ifs"]){
    const m=data.models[key];if(!m)continue;
    const article=item("article",null,cards);item("small",m.origin+" · "+m.kind,article);item("h3",m.name,article);
    const dl=item("dl",null,article);
    for(const [k,v] of [["Variable",m.variable+" ("+m.units+")"],["Grid",m.grid.join(" × ")],["Range",m.min_c+" to "+m.max_c+" °C"],["Valid",m.valid_utc],["Source digest",m.source_sha256.slice(0,16)+"…"],["Scope",m.availability]]){item("dt",k,dl);item("dd",v,dl);}
  }
  const pilot=id("hadcrut-pilot");
  if(data.hadcrut_pilot && Array.isArray(data.hadcrut_pilot.rows)){
    pilot.replaceChildren();
    item("p","HadCRUT5 analysis vs non-infilled annual global summaries. They share source observations; this is neither an independent reconstruction nor causal attribution.",pilot);
    for(const row of data.hadcrut_pilot.rows){
      const a=item("article",null,pilot);item("b",row.period,a);
      item("p","Analysis trend: "+row.analysis.slope_c_per_decade+" °C/decade; non-infilled: "+row.noninfilled.slope_c_per_decade+" °C/decade. Difference: "+row.analysis_minus_noninfilled_c_per_decade+" °C/decade.",a);
      item("small","HAC lag 3, conditional regression intervals only; not total observational uncertainty.",a);
    }
    const evidence=item("a","Read qualified pilot evidence",pilot);evidence.href=data.hadcrut_pilot.evidence_url;evidence.rel="noopener noreferrer";evidence.target="_blank";
  }
  const registry=id("studies");
  for(const st of data.studies||[]){const entry=item("article",null,registry);const a=item("a",st.id+" · "+st.study,entry);if(/^https:\/\//.test(st.url)){a.href=st.url;a.rel="noopener noreferrer";a.target="_blank";}item("p",st.replication,entry);item("small","Current status: "+st.status,entry);}
  const gates=id("research-gates");
  for(const [n,value] of Object.entries(data.research_gates)){const e=item("article",null,gates);item("b","Step "+n,e);item("span",value,e);}
}).catch(e=>{set(id("research-status"),"Research data unavailable: "+e.message+" — no substitute data shown.")});
})();
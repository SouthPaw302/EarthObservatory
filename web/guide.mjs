import {records,exactRank} from "./guide-core.mjs";
const get=id=>document.getElementById(id);
const status=get("guide-status"),out=get("guide-results"),question=get("guide-question"),model=get("guide-local"),submit=get("guide-submit");
let entries=[], active=0, worker, timer;
function output(id,rows,backend){
  if(id!==active)return;
  clearTimeout(timer);
  out.replaceChildren();
  submit.disabled=false;
  status.textContent=rows.length?backend+" · answers from cited PO records, not live inference about conditions.":"No matching evidence in this guide. Try a topic from the examples.";
  for(const row of rows){
    const section=document.createElement("article"), heading=document.createElement("h3");
    const detail=document.createElement("p"), link=document.createElement("a");
    heading.textContent=row.title; detail.textContent=row.text;
    link.textContent="View evidence";link.href=row.source;
    if(!link.href.startsWith(location.origin+"/")){link.target="_blank";link.rel="noopener";}
    section.append(heading,detail,link);out.append(section);
  }
}
function fallback(id,q){
  output(id,exactRank(q,entries),"Text search (local model unavailable)");
}
fetch("/guide-evidence.json").then(res=>{if(!res.ok)throw Error();return res.json();}).then(doc=>{
  entries=records(doc);submit.disabled=false;
  status.textContent="Ready. Questions stay on this device.";
}).catch(()=>{status.textContent="Public guide records unavailable.";});
get("guide-form").addEventListener("submit",e=>{
  e.preventDefault();
  const q=question.value.trim(),id=++active;
  if(!q||q.length>240||!entries.length)return;
  if(!model.checked){output(id,exactRank(q,entries),"Text search");return;}
  submit.disabled=true;status.textContent="Loading or running MiniLM on this device…";
  try{
    worker??=new Worker("/guide-worker.mjs",{type:"module"});
    worker.onmessage=({data})=>{
      if(data?.id!==id||id!==active)return;
      if(data.unavailable){fallback(id,q);return;}
      if(data.backend!=="MiniLM"||!Array.isArray(data.ids)){fallback(id,q);return;}
      output(id,data.ids.map(k=>entries.find(row=>row.id===k)).filter(Boolean),"MiniLM on this device");
    };
    worker.onerror=()=>{worker?.terminate();worker=null;fallback(id,q);};
    timer=setTimeout(()=>{worker?.terminate();worker=null;fallback(id,q);},95000);
    worker.postMessage({id,question:q,entries});
  }catch{fallback(id,q);}
});

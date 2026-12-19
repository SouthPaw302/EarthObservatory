"use strict";
(() => {
  const byId=id=>document.getElementById(id);
  const digest=s=>typeof s==="string"&&/^[0-9a-f]{64}$/.test(s);
  const signature=[137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82];
  const maxBytes=1024*1024;
  function comparison(entry) {
    const c=entry?.comparison;
    if(entry?.classification!=="numerical_scenario_not_prediction"||!digest(entry.source_sha256)||
       !digest(entry.output_sha256)||!/^\d{4}-(0[1-9]|1[0-2])$/.test(entry.period)||!digest(c?.reference_sha256)||
       !Number.isFinite(c.rms_delta_c)||!Number.isFinite(c.max_abs_delta_c)||
       c.rms_delta_c<0||c.rms_delta_c>c.max_abs_delta_c||!Number.isInteger(c.paired_cells)||
       c.paired_cells<1||c.paired_cells!==entry.valid_cells)return null;
    return c;
  }
  function showComparison(entry,{focus=true}={}) {
    const c=comparison(entry);
    if(!c)return;
    const chart=byId("experiment-chart"), list=byId("chart-values");
    byId("chart-source").textContent="NOAA ERSST v5 · "+entry.period+" · "+c.paired_cells.toLocaleString()+" paired ocean cells · not a forecast";
    byId("chart-identity").textContent="Result "+entry.output_sha256+" · NOAA source "+entry.source_sha256;
    chart.dataset.scenarioId=entry.output_sha256;
    list.replaceChildren();
    for(const [label,value] of [["RMS change",c.rms_delta_c],["Maximum absolute change",c.max_abs_delta_c]]){
      const term=document.createElement("dt"), row=document.createElement("dd"), meter=document.createElement("meter");
      term.textContent=label;
      meter.min=0;meter.max=c.max_abs_delta_c||1;meter.value=value;meter.setAttribute("aria-label",label+" scale");
      row.append(meter,document.createTextNode(" "+value.toFixed(3)+" °C"));
      list.append(term,row);
    }
    chart.hidden=false;
    if(focus)chart.focus();
  }
  window.EarthObsShared=Object.freeze({comparison,showComparison});
  const input=byId("visual-png"),clear=byId("visual-clear"),status=byId("visual-status");
  let available=false,serial=0,timer;
  function message(text){status.textContent=text;}
  function send(detail,waiting){
    clearTimeout(timer);
    message(waiting);
    const id=++serial;
    timer=setTimeout(()=>{if(id===serial)message("Godot did not confirm the visual reference.");},7000);
    window.dispatchEvent(new CustomEvent("earthobs:studio-visual-request",{detail:{...detail,id}}));
  }
  window.addEventListener("earthobs:studio-engine",e=>{
    available=e.detail===true;
    serial++;
    clearTimeout(timer);
    input.value="";
    input.disabled=clear.disabled=!available;
    message(available?"No visual reference selected.":"Waiting for Godot.");
  });
  window.addEventListener("earthobs:studio-visual-result",e=>{
    if(e.detail?.id!==serial)return;
    clearTimeout(timer);
    const state=e.detail.status;
    message(state==="shown"?"Showing local illustration in Godot. Scientific layers are unchanged.":
      state==="cleared"?"Visual reference cleared.":"Godot declined the visual reference.");
  });
  input.addEventListener("change",async()=>{
    const file=input.files[0], ticket=++serial;
    clearTimeout(timer);
    input.value="";
    if(!file||!available)return;
    try{
      if(file.size<33||file.size>maxBytes)throw Error();
      const bytes=new Uint8Array(await file.arrayBuffer());
      if(ticket!==serial||!available)return;
      if(!signature.every((value,i)=>bytes[i]===value))throw Error();
      const info=new DataView(bytes.buffer), w=info.getUint32(16), h=info.getUint32(20);
      if(!w||!h||w>1024||h>1024)throw Error();
      const chunks=[];
      for(let i=0;i<bytes.length;i+=0x4000)chunks.push(String.fromCharCode(...bytes.subarray(i,i+0x4000)));
      send({png:btoa(chunks.join(""))},"Sending local illustration to Godot…");
    }catch{if(ticket===serial)message("Choose a valid PNG up to 1 MiB and 1024 × 1024 pixels.");}
  });
  clear.addEventListener("click",()=>{if(available)send({clear:true},"Clearing the visual reference…");});
})();

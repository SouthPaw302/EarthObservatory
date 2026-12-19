"use strict";
(() => {
  const status=document.getElementById("experiment-library-status");
  const grid=document.getElementById("experiment-library-grid");
  let requestedId=null;
  const digest=d=>typeof d==="string"&&/^[0-9a-f]{64}$/.test(d);
  const add=(parent,tag,value)=>{const el=document.createElement(tag);el.textContent=String(value);parent.appendChild(el);return el;};
  const exportRecord=(entry)=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(entry,null,2)+"\n"],{type:"application/json"}));
    const anchor=document.createElement("a");anchor.href=url;anchor.download="experiment-"+entry.output_sha256+".json";
    anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  fetch("/experiments.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("No qualified scientific experiment bundle");return r.json();}).then(bundle=>{
    if(bundle.schema!=="earthobs.experiment-library.v1"||bundle.classification!=="numerical_experiment_not_forecast"||!Array.isArray(bundle.entries)||bundle.entries.length>12)throw Error("Unsupported simulation manifest");
    if(!bundle.entries.length)throw Error("No source-backed results");
    const valid=bundle.entries.every(e=>e.classification==="numerical_scenario_not_prediction"&&digest(e.output_sha256)&&digest(e.source_sha256)&&
      Number.isFinite(e.parameters?.coefficient)&&Number.isInteger(e.parameters?.steps)&&Number.isFinite(e.min_c)&&Number.isFinite(e.max_c));
    if(!valid||new Set(bundle.entries.map(e=>e.output_sha256)).size!==bundle.entries.length)throw Error("Unverified experiment identity");
    status.textContent=bundle.entries.length+" qualified numerical experiments · real NOAA inputs · not forecasts";
    for(const entry of bundle.entries){
      const card=add(grid,"article","");add(card,"small","NOAA ERSST v5 · "+entry.period);add(card,"h3","Sensitivity "+entry.parameters.coefficient);
      add(card,"p",entry.parameters.steps+" numerical steps; "+entry.valid_cells+" admitted ocean cells");
      add(card,"p","Temperature range (calculated): "+entry.min_c.toFixed(2)+"–"+entry.max_c.toFixed(2)+" °C");
      const c=entry.comparison;
      if(c && digest(c.reference_sha256) && Number.isFinite(c.rms_delta_c) && Number.isFinite(c.max_abs_delta_c))
        add(card,"p","Versus zero diffusion: "+c.rms_delta_c.toFixed(3)+" °C RMS change; "+c.max_abs_delta_c.toFixed(3)+" °C maximum.");
      add(card,"small","Output SHA-256: "+entry.output_sha256.slice(0,20)+"…");
      const actions=add(card,"div",""); actions.className="experiment-actions";
      const open=add(actions,"button","Show on globe"); open.type="button";open.dataset.scenarioId=entry.output_sha256;
      open.addEventListener("click",()=>{
        const viewer=document.getElementById("scenario-status");
        requestedId=entry.output_sha256;
        card.querySelector("[role=status]").textContent="Request sent to the globe.";
        window.dispatchEvent(new CustomEvent("earthobs:show-experiment",{detail:entry.output_sha256}));
        viewer.scrollIntoView({block:"nearest"});
      });
      if(window.EarthObsShared?.comparison(entry)){
        const chart=add(actions,"button","View diagnostics");chart.type="button";
        chart.addEventListener("click",()=>window.EarthObsShared.showComparison(entry));
      }
      const save=add(actions,"button","Download result summary");save.type="button"; save.addEventListener("click",()=>exportRecord(entry));
      add(card,"small","").setAttribute("role","status");
    }
    window.addEventListener("earthobs:experiment-selection",e=>{
      const control=grid.querySelector('[data-scenario-id="'+e.detail.id+'"]');
      if(!control)return;
      control.closest("article").querySelector("[role=status]").textContent=e.detail.message;
      // A matching Godot receipt, not a chart button or timeout, binds this view.
      const openChart=document.getElementById("experiment-chart");
      if(e.detail.confirmed===true && (e.detail.id===requestedId || !openChart.hidden)){
        requestedId=null;
        const record=bundle.entries.find(entry=>entry.output_sha256===e.detail.id);
        if(record)window.EarthObsShared?.showComparison(record,{focus:false});
      } else if(!e.detail.confirmed && e.detail.id===requestedId)requestedId=null;
    });
  }).catch(e=>{grid.replaceChildren();status.textContent="Experiment results unavailable: "+e.message+". The viewer does not fabricate replacements.";});
})();

"use strict";
(() => {
  const status=document.getElementById("experiment-library-status");
  const grid=document.getElementById("experiment-library-grid");
  const add=(parent,tag,value)=>{const el=document.createElement(tag);el.textContent=String(value);parent.appendChild(el);return el;};
  fetch("/experiments.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("No qualified scientific experiment bundle");return r.json();}).then(bundle=>{
    if(bundle.schema!=="earthobs.experiment-library.v1"||bundle.classification!=="numerical_experiment_not_forecast"||!Array.isArray(bundle.entries)||bundle.entries.length>12)throw Error("Unsupported simulation manifest");
    if(!bundle.entries.length)throw Error("No source-backed results");
    status.textContent=bundle.entries.length+" qualified numerical experiments · real NOAA inputs · not forecasts";
    for(const entry of bundle.entries){
      if(entry.classification!=="numerical_scenario_not_prediction"||!/^[0-9a-f]{64}$/.test(entry.output_sha256)||!/^[0-9a-f]{64}$/.test(entry.source_sha256))throw Error("Unverified experiment identity");
      const card=add(grid,"article","");add(card,"small","NOAA ERSST v5 · "+entry.period);add(card,"h3","Sensitivity "+entry.parameters.coefficient);
      add(card,"p",entry.parameters.steps+" numerical steps; "+entry.valid_cells+" admitted ocean cells");
      add(card,"p","Temperature range (calculated): "+Number(entry.min_c).toFixed(2)+"–"+Number(entry.max_c).toFixed(2)+" °C");
      add(card,"small","Output SHA-256: "+entry.output_sha256.slice(0,20)+"…");
    }
  }).catch(e=>{grid.replaceChildren();status.textContent="Experiment results unavailable: "+e.message+". The viewer does not fabricate replacements.";});
})();
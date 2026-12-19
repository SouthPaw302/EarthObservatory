"use strict";
(() => {
  const byId=id=>document.getElementById(id);
  const form=byId("live-experiment"), fields=byId("live-experiment-options");
  const month=byId("live-month"), status=byId("live-status"), views=byId("live-views");
  let pending=null, timer=null, result=null;
  const send=(name,detail)=>window.dispatchEvent(new CustomEvent("earthobs:studio-"+name,{detail}));
  const message=text=>{status.textContent=text;};
  const unlock=()=>{clearTimeout(timer);timer=null;pending=null;fields.disabled=!month.options.length;};
  const switchView=baseline=>{
    if(!result)return;
    byId("live-baseline").setAttribute("aria-pressed",String(baseline));
    byId("live-result").setAttribute("aria-pressed",String(!baseline));
    send("view",{id:result.id,baseline,month:result.source.month});
  };
  window.addEventListener("earthobs:studio-months",e=>{
    month.replaceChildren(...e.detail.map(value=>new Option(value,value)));
    if(month.options.length)month.selectedIndex=month.options.length-1;
    result=null;views.hidden=true;unlock();
    message(month.options.length?"Choose a month and run a numerical experiment.":"No verified NOAA frame is loaded.");
  });
  form.addEventListener("submit",e=>{
    e.preventDefault();
    if(pending||fields.disabled||!form.reportValidity())return;
    const values={id:crypto.randomUUID(),month:month.value,
      coefficient:byId("live-coefficient").valueAsNumber,steps:byId("live-steps").valueAsNumber};
    pending=values; result=null; views.hidden=true; fields.disabled=true;
    message("Running the experiment in your browser…");
    timer=setTimeout(()=>{unlock();message("Godot did not return a result. Retry the renderer if this continues.");},30000);
    send("request",values);
  });
  window.addEventListener("earthobs:studio-error",e=>{
    if(e.detail?.id!==pending?.id||!pending)return;
    unlock();message(e.detail.message);
  });
  window.addEventListener("earthobs:studio-result",e=>{
    const r=e.detail;
    if(!pending||r?.id!==pending.id)return;
    const d=r.diagnostics;
    const valid=r.schema==="earthobs.browser-experiment.v1"&&r.classification==="numerical_scenario_not_prediction"&&
      r.source?.month===pending.month&&r.parameters?.coefficient===pending.coefficient&&r.parameters?.steps===pending.steps&&
      /^[a-f0-9]{64}$/.test(r.source.sha256)&&/^[a-f0-9]{64}$/.test(r.field_sha256)&&
      [d?.rms_delta_c,d?.max_abs_delta_c].every(Number.isFinite)&&Number.isInteger(d?.valid_cells);
    unlock();
    if(!valid){message("The returned result did not match this request.");return;}
    result=r;views.hidden=false;
    message("Experiment complete · "+r.source.month+" · "+d.valid_cells.toLocaleString()+" cells · "+
      d.rms_delta_c.toFixed(3)+" °C RMS change vs NOAA · "+d.max_abs_delta_c.toFixed(3)+" °C maximum.");
    switchView(false);
  });
  byId("live-baseline").addEventListener("click",()=>switchView(true));
  byId("live-result").addEventListener("click",()=>switchView(false));
  byId("live-save").addEventListener("click",()=>{
    if(!result)return;
    const {id,...recipe}=result;
    const object=URL.createObjectURL(new Blob([JSON.stringify(recipe,null,2)+"\n"],{type:"application/json"}));
    const link=document.createElement("a");link.href=object;link.download="earthobs-"+result.field_sha256.slice(0,16)+".json";link.click();
    setTimeout(()=>URL.revokeObjectURL(object),1000);
  });
})();

"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const frame = byId("godot-frame");
  const fallback = byId("scene-fallback");
  let ready = false, watchdog;
  let scenarios = [];
  const digest=id=>typeof id==="string"&&/^[0-9a-f]{64}$/.test(id);
  const report=(id,message,confirmed=false)=>{if(digest(id))window.dispatchEvent(new CustomEvent("earthobs:experiment-selection",{detail:{id,message,confirmed}}));};
  let periods = [], playTimer = null, destination = "earth";
  const studio = (name,detail)=>window.dispatchEvent(new CustomEvent("earthobs:studio-"+name,{detail}));
  const pausePlayback=()=>{if(playTimer){clearInterval(playTimer);playTimer=null;byId("play").textContent="Play";}};
  const controls = [...document.querySelectorAll("[data-cmd]")];
  const setReady = (state, detail) => {
    ready = state;
    byId("engine-state").textContent = detail;
    byId("side-state").textContent = detail;
    byId("renderer-value").textContent = state ? "Godot 4 running" : "Not available";
    fallback.hidden = state;
    controls.forEach(button => button.disabled = !state || destination==="roman");
    studio("engine",state);
  };
  const send = (name, value) => {
    if (!ready || !frame.contentWindow) return;
    frame.contentWindow.postMessage({source:"planetary-overwatch", name, value}, window.location.origin);
  };
  frame.addEventListener("load", () => {
    // An HTML load is not proof of a running Godot engine; wait for handshake.
    clearTimeout(watchdog);
    watchdog = setTimeout(() => { if (!ready) setReady(false, "Godot did not start"); }, 12000);
  });
  frame.addEventListener("error", () => setReady(false, "Browser export missing"));
  window.addEventListener("message", e => {
    if (e.origin !== window.location.origin || e.source !== frame.contentWindow) return;
    const m=e.data;
    if (!m || m.source !== "earthobservatory-godot") return;
    if (m.name === "ready") {
      clearTimeout(watchdog);
      setReady(true, "Godot 4 connected");
      send("layer", byId("layer").value);
      send("grid", byId("grid").checked);
      send("atmosphere", byId("atmosphere").checked);
    }
    if (m.name === "experiment_options") {
      const opts=Array.isArray(m.value)?m.value:[];
      scenarios=opts;
      const select=byId("experiment-preset");select.replaceChildren();
      opts.forEach((p,i)=>{const option=document.createElement("option");option.value=String(i);option.textContent="Coefficient "+Number(p.coefficient).toFixed(2)+" · "+Number(p.steps)+" iterations";select.appendChild(option);});
      select.disabled=!opts.length;
      if(opts.length) byId("scenario-status").textContent=opts.length+" source-backed preset(s) ready (not forecast)";
    }
    if (m.name === "experiment_selected" && digest(m.value)) {
      const choice=scenarios.findIndex(item=>item.id===m.value);
      if(choice<0)return;
      byId("experiment-preset").value=String(choice);
      byId("scenario-status").textContent="Godot loaded experiment "+m.value.slice(0,12)+" · not a forecast";
      report(m.value,"Now shown on the globe.",true);
    }
    if (m.name === "periods") {
      periods = Array.isArray(m.value) ? m.value.filter(v => /^\d{4}-\d{2}$/.test(v)) : [];
      studio("months",periods);
      studio("navigator-months",periods);
      byId("timeline").disabled = periods.length < 2;
      byId("play").disabled = periods.length < 2;
      byId("timeline").max = Math.max(periods.length-1,0);
      byId("timeline").value = "0";
      byId("period").textContent = periods.length ? periods[0] + " · verified monthly SST reconstruction" : "No verified SST sequence";
    }
    if (m.name === "navigator_available") studio("navigator-available",m.value);
    if (m.name === "navigator_arrival" && m.value?.status==="shown") {
      destination=m.value.destination;
      if(destination==="terrain"){
        byId("coordinates").textContent="35.595° N, 82.555° W";
        byId("zoom-level").textContent="Local terrain";
      }
      controls.forEach(button=>button.disabled=!ready||destination==="roman");
    }
    if (["navigator_arrival","navigator_place","navigator_sample"].includes(m.name)) studio(m.name.replaceAll("_","-"),m.value);
    if (m.name === "visual_reference") studio("visual-result",m.value);
    if (m.name === "live_experiment_result") {
      studio("result",m.value);
    }
    if (m.name === "live_experiment_error") studio("error",m.value);
    if (m.name === "period") byId("period").textContent = String(m.value) + " · NOAA ERSST v5";
    if (m.name === "camera" && destination !== "terrain") { const p=m; byId("coordinates").textContent=Number(p.lat).toFixed(1)+"° "+(p.lat>=0?"N":"S")+", "+Math.abs(Number(p.lon)).toFixed(1)+"°"+(p.lon>=0?"E":"W"); byId("zoom-level").textContent=Number(p.distance).toFixed(2)+" Earth radii"; }
    if (m.name === "datasets") {
      const option=byId("layer").querySelector("option[value=scenario]");
      if(option) option.disabled = !m.scenario;
      byId("scenario-status").textContent = m.scenario ? "Source-backed experiment loaded (not forecast)" : "No qualified scenario loaded";
      byId("terrain-value").textContent = m.terrain ? "NOAA elevation loaded" : "Not loaded";
      byId("ocean-value").textContent = m.sst ? "NOAA reconstruction loaded" : "Not loaded";
    }
  });
  setReady(false,"Waiting for Godot runtime");
  fallback.hidden=true;
  controls.forEach(button => {
    button.disabled=true;
    button.addEventListener("click", () => send("camera",button.dataset.cmd));
  });
  const help={
    terrain:"Elevation-based terrain and coastline derived from NOAA ETOPO1, if the verified scientific bundle is available.",
    sst:"Sea-surface temperature reconstruction from NOAA ERSST v5, not a current ocean measurement.",
    grid:"A coordinate reference grid; not a weather or climate measurement.",
    scenario:"Source-backed mathematical diffusion experiment. This is NOT measured temperature, physical ocean forecasting or a climate prediction."
  };
  byId("layer").addEventListener("change", e => {byId("layer-help").textContent=help[e.target.value];send("layer",e.target.value);});
  for (const name of ["grid","atmosphere"]) byId(name).addEventListener("change",e=>send(name,e.target.checked));
  byId("timeline").addEventListener("input", e => {
    const index=Number(e.target.value);
    if (periods[index]) { send("layer","sst"); byId("layer").value="sst"; send("period",index); }
  });
  byId("play").addEventListener("click", () => {
    if (playTimer) { clearInterval(playTimer); playTimer=null; byId("play").textContent="Play"; return; }
    if (periods.length < 2 || !ready) return;
    byId("play").textContent="Pause";
    playTimer=setInterval(() => {
      const slider=byId("timeline");
      slider.value=(Number(slider.value)+1)%periods.length;
      slider.dispatchEvent(new Event("input"));
    },900);
  });
  const returnToEarth=()=>{if(destination!=="earth")send("navigator",{destination:"earth",reduced:true});};
  for(const [event,command] of [["destination","navigator"],["place","navigator_place"],["sample","navigator_sample"],["star","navigator_star"]]){
    window.addEventListener("earthobs:navigate-"+event,e=>{pausePlayback();send(command,e.detail);});
  }
  window.addEventListener("earthobs:navigate-month",e=>{
    const index=periods.indexOf(e.detail);
    if(index<0||!ready)return;
    returnToEarth();pausePlayback();
    byId("timeline").value=String(index);
    byId("timeline").dispatchEvent(new Event("input"));
  });
  window.addEventListener("earthobs:show-experiment",e=>{
    if(!digest(e.detail))return;
    const index=scenarios.findIndex(option=>option.id===e.detail);
    if(!ready || index<0){report(e.detail,"This result is not bundled in the running Godot viewer.");return;}
    if(playTimer){clearInterval(playTimer);playTimer=null;byId("play").textContent="Play";}
    returnToEarth();
    byId("experiment-preset").value=String(index);
    byId("experiment-preset").dispatchEvent(new Event("change"));
  });
  byId("experiment-preset").addEventListener("change",e=>{send("experiment",Number(e.target.value));byId("layer").value="scenario";byId("layer-help").textContent=help.scenario;});
  window.addEventListener("earthobs:studio-visual-request",e=>send("visual_reference",e.detail));
  window.addEventListener("earthobs:studio-request",e=>{
    pausePlayback();
    returnToEarth();
    send("live_experiment",e.detail);
  });
  window.addEventListener("earthobs:studio-view",e=>{
    pausePlayback();
    const {id,baseline,month}=e.detail;
    const selected=baseline?"sst":"scenario";
    if(!baseline)byId("layer").querySelector("option[value=scenario]").disabled=false;
    byId("layer").value=selected;
    byId("layer-help").textContent=help[selected];
    const index=periods.indexOf(month);
    if(index>=0)byId("timeline").value=String(index);
    byId("period").textContent=month+(baseline?" · NOAA ERSST v5":" · local numerical experiment");
    byId("scenario-status").textContent=baseline?"Showing original NOAA reconstruction":"Showing the local experiment · not a forecast";
    send("live_experiment_view",{id,baseline});
  });
  byId("retry").addEventListener("click", () => {
    if (playTimer) {clearInterval(playTimer);playTimer=null;byId("play").textContent="Play";}
    scenarios=[]; byId("experiment-preset").disabled=true;
    studio("months",[]);
    studio("navigator-months",[]);
    destination="earth";
    ready=false; fallback.hidden=true; setReady(false,"Retrying Godot browser export");
    fallback.hidden=true; frame.src="/simulation/index.html?retry="+Date.now();
  });
  fetch("/layers.json", {cache:"no-store"}).then(r=> { if(!r.ok) throw Error("No source manifest"); return r.json(); }).then(manifest=> { const layers=manifest.scientific_layers || {}; const ocean=layers.sst || {}; const terrain=layers.terrain || {}; byId("terrain-value").textContent=terrain.available?"Source bundle verified":"Not bundled"; byId("ocean-value").textContent=ocean.available?"Source bundle verified":"Not bundled"; if(ocean.available && Array.isArray(ocean.periods)) byId("period").textContent="Verified SST periods: "+ocean.periods.length; }).catch(()=> { byId("period").textContent="No verified timeline manifest"; });
  // Playback is enabled only by a real Godot handshake with source-qualified months.
})();
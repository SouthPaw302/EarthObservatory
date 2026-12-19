"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const frame = byId("godot-frame");
  const fallback = byId("scene-fallback");
  let ready = false, watchdog;
  const controls = [...document.querySelectorAll("[data-cmd]")];
  const setReady = (state, detail) => {
    ready = state;
    byId("engine-state").textContent = detail;
    byId("side-state").textContent = detail;
    byId("renderer-value").textContent = state ? "Godot 4 running" : "Not available";
    fallback.hidden = state;
    controls.forEach(button => button.disabled = !state);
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
    if (m.name === "camera") { const p=m; byId("coordinates").textContent=Number(p.lat).toFixed(1)+"° "+(p.lat>=0?"N":"S")+", "+Math.abs(Number(p.lon)).toFixed(1)+"°"+(p.lon>=0?"E":"W"); byId("zoom-level").textContent=Number(p.distance).toFixed(2)+" Earth radii"; }
    if (m.name === "datasets") {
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
    grid:"A coordinate reference grid; not a weather or climate measurement."
  };
  byId("layer").addEventListener("change", e => {byId("layer-help").textContent=help[e.target.value];send("layer",e.target.value);});
  for (const name of ["grid","atmosphere"]) byId(name).addEventListener("change",e=>send(name,e.target.checked));
  byId("retry").addEventListener("click", () => {
    ready=false; fallback.hidden=true; setReady(false,"Retrying Godot browser export");
    fallback.hidden=true; frame.src="/simulation/index.html?retry="+Date.now();
  });
  fetch("/layers.json", {cache:"no-store"}).then(r=> { if(!r.ok) throw Error("No source manifest"); return r.json(); }).then(manifest=> { const layers=manifest.scientific_layers || {}; const ocean=layers.sst || {}; const terrain=layers.terrain || {}; byId("terrain-value").textContent=terrain.available?"Source bundle verified":"Not bundled"; byId("ocean-value").textContent=ocean.available?"Source bundle verified":"Not bundled"; if(ocean.available && /^\\d{4}-\\d{2}$/.test(String(ocean.period))) byId("period").textContent="Available SST month: "+ocean.period+" (single frame)"; }).catch(()=> { byId("period").textContent="No verified timeline manifest"; });
  // The time series UI is deliberately disabled until dated verified frames are distributed.
})();
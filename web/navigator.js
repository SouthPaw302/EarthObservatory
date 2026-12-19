"use strict";
(() => {
  const $=id=>document.getElementById(id), listen=(name,fn)=>window.addEventListener("earthobs:studio-"+name,e=>fn(e.detail));
  const send=(name,detail)=>window.dispatchEvent(new CustomEvent("earthobs:navigate-"+name,{detail}));
  const motion=()=>matchMedia("(prefers-reduced-motion: reduce)").matches;
  const controls=[...document.querySelectorAll("[data-destination]")];
  const samples=[...document.querySelectorAll("[data-sample]")];
  const trip=$("trip-month"), science=$("science-lab"), status=$("navigator-status");
  const text=value=>{status.textContent=value;};
  const evidence=value=>{
    $("navigator-evidence-values").textContent=value;
    $("scene-source-copy").textContent=value;
  };
  const sceneSources={
    earth:["NOAA elevation source","https://www.ncei.noaa.gov/products/etopo-global-relief-model"],
    terrain:["NASA elevation source","https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003"],
    gaia:["ESA Gaia data release","https://gea.esac.esa.int/archive/documentation/GDR3/"],
    roman:["NASA Roman observation","https://science.nasa.gov/asset/roman/fornax-a/"]
  };
  const places={florida:[27.5,-81.5],andes:[-16.1,-69.5],japan:[36.2,138.3]};
  let available={},ready=false,dest="earth",pending=null,timer;
  function updateButtons(){
    for(const b of controls){
      const name=b.dataset.destination;
      b.disabled=!!pending||(name!=="earth"&&(!ready||available[name]!==true));
      b.setAttribute("aria-pressed",String(dest===name));
    }
    for(const id of ["place","fly","trip-lat","trip-lon","fly-coordinates"]){$(id).disabled=!ready||!!pending;}
    trip.disabled=!ready||trip.options.length<2;
  }
  function renderDest(){
    $("terrain-trip").hidden=dest!=="terrain";
    $("earth-trip").hidden=dest!=="earth";$("earth-tools").hidden=dest!=="earth";
    $("gaia-trip").hidden=dest!=="gaia";$("roman-trip").hidden=dest!=="roman";$("roman-image").hidden=dest!=="roman";
    $("scene-title").textContent={earth:"◉ EARTH VIEW",terrain:"△ ASHEVILLE TERRAIN",gaia:"✦ NEARBY STARS",roman:"◇ ROMAN SKY DIRECTION"}[dest];
    $("scene").dataset.destination=dest;
    const currentLink=$("scene-source-link");
    [currentLink.textContent,currentLink.href]=sceneSources[dest];
    const extras=$("scene-extras");
    extras.hidden=dest!=="terrain";
    if(extras.hidden){extras.open=false;extras.querySelector("video").pause();}

    updateButtons();
  }
  function openScience(focus=false){
    science.open=true;
    if(focus){science.scrollIntoView({block:"start",behavior:motion()?"instant":"smooth"});science.querySelector("summary").focus({preventScroll:true});}
  }
  $("open-science").addEventListener("click",()=>openScience(true));
  function anchor(){
    const node=$(location.hash.slice(1));
    if(!node||(!science.contains(node)&&node!==science))return;
    openScience();
    requestAnimationFrame(()=>node.scrollIntoView());
  }
  window.addEventListener("hashchange",anchor);anchor();
  listen("engine",value=>{
    ready=value===true;
    if(!ready){clearTimeout(timer);pending=null;available={};dest="earth";renderDest();text("The 3D viewer has not connected. You can still open the Science Lab.");}
    else text("Earth ready. Pick a place, date, or another destination.");
    updateButtons();
  });
  listen("navigator-available",value=>{
    available=value||{};
    const list=Array.isArray(available.star_ids)?available.star_ids:[];
    $("gaia-star").replaceChildren(...list.filter(id=>typeof id==="string"&&/^\d{1,22}$/.test(id)).map(id=>new Option("Gaia DR3 "+id,id)));
    updateButtons();
  });
  listen("navigator-months",months=>{
    trip.replaceChildren(new Option("Choose an available month",""));
    for(const month of months){trip.add(new Option(month,month));}
    updateButtons();
  });
  listen("navigator-arrival",result=>{
    if(!["earth","terrain","gaia","roman"].includes(result?.destination))return;
    if(pending&&pending!==result.destination)return;
    clearTimeout(timer);pending=null;
    if(result.status!=="shown"){text("That destination is not available in this build.");updateButtons();return;}
    dest=result.destination;renderDest();
    if(dest==="earth"){
      text("Back at Earth. Choose a location or an available ocean month.");
      evidence("Earth elevation and reconstructed ocean temperatures are separate NOAA layers. Unknown months are not displayed as measurements.");
    }else if(dest==="terrain"){
      text("Descending to a NASA elevation tile near Asheville, North Carolina.");
      const t=result.tile;
      evidence(t ? "NASA SRTMGL1.003 · "+t.distinct_source_pixels+" distinct source pixels · "+t.height_range_m.join("–")+" m above the EGM96 geoid. Terrain relief shown at 3×. Colors and camera motion are illustrative, not satellite imagery or historical weather." : "Terrain metadata unavailable.");
    }else if(dest==="gaia"){
      if(!Number.isFinite(result.distance_pc))return;
      text(result.count+" real Gaia stars from the restored catalogue. Drag to orbit or select a different distance estimate.");
      evidence("Gaia DR3 "+result.source_id+" · positions at epoch 2016 (ICRS). Measured parallax "+result.parallax.toFixed(3)+" ± "+result.sigma.toFixed(3)+" mas. Distance estimates use inverse parallax; radial motion and covariance are not inferred.");
      $("gaia-star").value=result.source_id;
      showSample(result);
    }else{
      text("Pointing to Fornax A · RA "+result.ra.toFixed(4)+"°, Dec "+result.dec.toFixed(4)+"°.");
      evidence("Roman WFI commissioning observation: 10 November 2026, proposal 1060; filters F062, F146, F158, F213. No 3D galaxy depth inferred from this image.");
      const photo=$("roman-photo");
      if(!photo.src)photo.src="https://assets.science.nasa.gov/dynamicimage/assets/science/missions/rst/releases/2026/12/STScI-01M90ZZTSTZEH4SZN6SVCJZVN4.jpg?fit=clip&h=2000&w=2000";
    }
  });
  function showSample(result){
    if(dest!=="gaia"||!Number.isFinite(result?.distance_pc)||![-1,0,1].includes(result.sample))return;
    for(const button of samples)button.setAttribute("aria-pressed",String(Number(button.dataset.sample)===result.sample));
    $("gaia-distance").textContent=result.distance_pc.toFixed(2)+" parsecs · Gaia DR3 "+result.source_id;
  }
  listen("navigator-sample",showSample);
  listen("navigator-place",()=>text("Flying to your chosen coordinates. The globe shows the available terrain model, not a historical scene."));
  for(const b of controls)b.addEventListener("click",()=>{
    if(!ready||pending||b.dataset.destination===dest)return;
    pending=b.dataset.destination;updateButtons();text("Changing destination…");
    timer=setTimeout(()=>{pending=null;updateButtons();text("The viewer did not confirm that destination.");},3500);
    send("destination",{destination:pending,reduced:motion()});
  });
  $("gaia-star").addEventListener("change",e=>send("star",{id:e.target.value,reduced:motion()}));
  for(const b of samples)b.addEventListener("click",()=>send("sample",Number(b.dataset.sample)));
  $("place-form").addEventListener("submit",e=>{
    e.preventDefault();const [lat,lon]=places[$("place").value];
    $("trip-lat").value=lat;$("trip-lon").value=lon;send("place",{lat,lon,reduced:motion()});
  });
  $("coordinates-form").addEventListener("submit",e=>{
    e.preventDefault();if(!e.target.reportValidity())return;
    send("place",{lat:$("trip-lat").valueAsNumber,lon:$("trip-lon").valueAsNumber,reduced:motion()});
  });
  trip.addEventListener("change",()=>{if(trip.value){send("month",trip.value);text("Showing the "+trip.value+" NOAA ocean reconstruction.");}});
  renderDest();
})();

const TILE = [-82.56, 35.59, -82.55, 35.60];
const SIZE = 512;
const ROOT = "/terrain-maps/";
const SVG = "http://www.w3.org/2000/svg";
const IMAGE_SOURCE = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/nc_m_3508228_ne_17_030_20250829";
const snap = x => Math.max(0, Math.min(SIZE, x));
const match = value => Array.isArray(value) && value.length === 4 && value.every((x,i) => x === TILE[i]);
const point = value => Array.isArray(value) && value.length === 2 && value.every(n => Number.isFinite(n) && n >= 0 && n <= SIZE);
const el = (parent,tag,value,cls) => {
  const node=document.createElement(tag);
  if(value)node.textContent=value;
  if(cls)node.className=cls;
  parent.appendChild(node);
  return node;
};
function svg(parent, tag, attrs, text) {
  const node=document.createElementNS(SVG,tag);
  for(const [k,v] of Object.entries(attrs))node.setAttribute(k,String(v));
  if(text)node.textContent=text;
  parent.appendChild(node);
  return node;
}
export function classify(kind) {
  if (/^(motorway|trunk|primary)/.test(kind))return 3;
  if (/^(secondary|tertiary)/.test(kind))return 2;
  if (/^(footway|pedestrian|steps|path|cycleway)/.test(kind))return 0;
  return 1;
}
export function validateRoads(doc) {
  const text=s=>typeof s==="string" && s.length<=60;
  if(doc?.schema !== "earthobs.asheville-road-overlay.v1" || !match(doc.bbox) || doc.crs !== "EPSG:4326" ||
     doc.size !== SIZE || doc.license !== "ODbL-1.0" || !Array.isArray(doc.roads)||doc.roads.length>1800||
     !Array.isArray(doc.places)||doc.places.length>100 ||
     !doc.roads.every(r=>r&&typeof r.class==="string"&&r.class.length<=30&&text(r.name)&&Array.isArray(r.segments)&&
       r.segments.length<=1800&&r.segments.every(seg=>Array.isArray(seg)&&seg.length===2&&seg.every(point))) ||
     !doc.places.every(p=>p&&text(p.name)&&point(p.point)))throw Error("Street overlay metadata did not match the terrain crop.");
  return doc;
}
export function validateImage(doc) {
  if(doc?.schema !== "earthobs.asheville-naip.v1" || !match(doc.bbox) || doc.crs !== "EPSG:4326" ||
     doc.width !== SIZE || doc.height !== SIZE || doc.filename !== "asheville.jpg" || !/^[a-f0-9]{64}$/.test(doc.sha256) ||
     doc.source !== IMAGE_SOURCE || typeof doc.acquisition_label !== "string" || doc.acquisition_label.length>120)throw Error("Aerial metadata did not match the terrain crop.");
  return doc;
}
function extent(doc) {
  const out=[];
  for(const road of doc.roads){
    if(!road.name||classify(road.class)<2)continue;
    const best=road.segments.reduce((a,b)=>span(a)>=span(b)?a:b,[]);
    if(span(best)<11) continue;
    const [a,b]=best;
    out.push({name:road.name,x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,rank:classify(road.class),length:span(best),place:false});
  }
  for(const {name,point:[x,y]} of doc.places) if(name) out.push({name,x,y,rank:4,length:0,place:true});
  out.sort((a,b)=>b.rank-a.rank||b.length-a.length);
  const accepted=[];
  const labels=new Set();
  for(const x of out){
    if(accepted.length>=13)break;
    const half=Math.min(108,x.name.length*2.8+5);
    const cx=Math.max(half+9,Math.min(SIZE-half-9,x.x));
    const cy=Math.max(14,Math.min(SIZE-10,x.y));
    const box=[cx-half,cy-11,cx+half,cy+5];
    if(!labels.has(x.name)&&!accepted.some(y=>box[0]<y.box[2]+5&&box[2]>y.box[0]-5&&box[1]<y.box[3]+3&&box[3]>y.box[1]-3)){
      accepted.push({...x,x:cx,y:cy,box});
      labels.add(x.name);
    }
  }
  return accepted;
}
function span(points) {
  return points.length===2?Math.hypot(points[0][0]-points[1][0],points[0][1]-points[1][1]):0;
}
async function fetchJSON(name) {
  const response=await fetch(ROOT+name,{signal:AbortSignal.timeout(9000)});
  if(!response.ok)throw Error("Map layer unavailable.");
  return response.json();
}
function href(parent,name,url){
  const link=el(parent,"a",name);
  link.href=url;
  return link;
}
export function mountTerrainMap(root) {
  if(!root || root.dataset.terrainMapsMounted==="true")return;
  root.dataset.terrainMapsMounted="true";
  root.classList.add("tm-section");
  const title=el(root,"h2","Aerial map and streets");
  title.id="asheville-map-title";
  root.setAttribute("aria-labelledby",title.id);
  el(root,"p","Explore the same Asheville footprint from above. This 2D map is separate from the interactive 3D terrain flight.");
  const controls=el(root,"div",null,"tm-controls");
  const aerialBtn=el(controls,"button","Aerial photograph");
  const roadBtn=el(controls,"button","Roads & places");
  for(const button of [aerialBtn,roadBtn]){
    button.type="button";
    button.disabled=true;
    button.setAttribute("aria-pressed","false");
  }
  const map=el(root,"figure",null,"tm-figure");
  const frame=el(map,"div",null,"tm-frame");
  const photo=el(frame,"img");
  photo.alt="North-up USDA NAIP aerial photograph of the Asheville terrain footprint.";
  photo.width=SIZE;photo.height=SIZE;photo.hidden=true;
  const overlay=svg(frame,"svg",{viewBox:"0 0 512 512",role:"img","aria-label":"North-up OpenStreetMap roads and selected place labels."});
  overlay.classList.add("tm-overlay");
  overlay.hidden=true;
  overlay.style.display="none";
  const caption=el(map,"figcaption");
  el(caption,"span","North up · 0.01° × 0.01° · Same WGS84 bounds as the terrain");
  if(!document.querySelector("link[data-terrain-styles]")){
    const css=el(document.head,"link");css.rel="stylesheet";css.href="/terrain-maps.css";css.dataset.terrainStyles="true";
  }
  const status=el(root,"p","Checking available map layers.","tm-status");
  status.setAttribute("role","status");
  const attribution=el(root,"p",null,"tm-credits");
  href(attribution,"USDA NAIP","https://naip-usdaonline.hub.arcgis.com/");
  attribution.append(" · ");
  href(attribution,"© OpenStreetMap contributors","https://www.openstreetmap.org/copyright");
  attribution.append(" · ");
  href(attribution,"Download street extract (ODbL)",ROOT+"roads.json");
  const details=el(root,"details",null,"tm-details");
  el(details,"summary","Map evidence");
  el(details,"p","Extent: 82.56°–82.55° W, 35.59°–35.60° N. Street data and aerial imagery are from different acquisition periods and may disagree. They are not weather observations or a navigation service.");
  const source=el(details,"p");
  const roadsSource=el(details,"p");
  href(roadsSource,"Street database license (ODbL 1.0)","https://opendatacommons.org/licenses/odbl/1-0/");
  const states={aerial:"loading",roads:"loading"};
  function visible(button,node,show){
    button.setAttribute("aria-pressed",String(show));node.hidden=!show;
    if(node===overlay)node.style.display=show?"block":"none";
  }
  for(const [button,node] of [[aerialBtn,photo],[roadBtn,overlay]]){
    button.addEventListener("click",()=>visible(button,node,button.getAttribute("aria-pressed")!=="true"));
  }
  function progress(){
    if(states.aerial==="loading"||states.roads==="loading")return;
    status.textContent=states.aerial==="ready"&&states.roads==="ready"?"Aerial photograph and streets are ready. Toggle either layer to compare.":
      states.roads==="ready"?"Aerial photograph unavailable. Street overlay remains available.":
      states.aerial==="ready"?"Street overlay unavailable. The aerial photograph remains available.":
      "Neither map layer is available. The 3D terrain flight is unaffected.";
  }
  // Delay network and decode until the optional panel is near the viewport.
  function load(){
    fetchJSON("imagery.json").then(validateImage).then(async doc=>{
      const response=await fetch(ROOT+doc.filename,{signal:AbortSignal.timeout(10000)});
      if(!response.ok)throw Error();
      const bytes=await response.arrayBuffer();
      if(bytes.byteLength>550000||bytes.byteLength<1000)throw Error();
      const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)), b=>b.toString(16).padStart(2,"0")).join("");
      if(digest!==doc.sha256)throw Error();
      photo.src=URL.createObjectURL(new Blob([bytes],{type:"image/jpeg"}));
      await photo.decode();
      URL.revokeObjectURL(photo.src);
      if(photo.naturalWidth!==SIZE||photo.naturalHeight!==SIZE)throw Error();
      source.textContent="Aerial imagery: "+doc.acquisition_label+" · USDA NAIP · 0.30 m native ground sample, resampled to this tile. ";
      href(source,"Source tile metadata",doc.source);
      states.aerial="ready";aerialBtn.disabled=false;visible(aerialBtn,photo,true);
    }).catch(()=>{states.aerial="missing";}).finally(progress);
    fetchJSON("roads.json").then(validateRoads).then(doc=>{
      for(const r of [...doc.roads].sort((a,b)=>classify(a.class)-classify(b.class))){
        const path=r.segments.map(([a,b])=>"M"+a.map(snap).join(" ")+" L"+b.map(snap).join(" ")).join(" ");
        svg(overlay,"path",{d:path,class:"tm-road tm-road-"+classify(r.class)});
      }
      for(const l of extent(doc)){
        if(l.place)svg(overlay,"circle",{cx:l.x,cy:l.y+6,r:2.5,class:"tm-place-dot"});
        svg(overlay,"text",{x:l.x,y:l.y,class:"tm-label"+(l.place?" tm-place":"")},l.name);
      }
      svg(overlay,"title",{}, "OpenStreetMap streets and selected public places (snapshot "+String(doc.retrieved_utc).slice(0,10)+").");
      roadsSource.prepend("Street snapshot: "+String(doc.retrieved_utc).slice(0,10)+" · ");
      states.roads="ready";roadBtn.disabled=false;visible(roadBtn,overlay,true);
    }).catch(()=>{states.roads="missing";}).finally(progress);
  }
  if("IntersectionObserver" in window){
    const observe=new IntersectionObserver(entries=>{
      if(entries.some(e=>e.isIntersecting)){observe.disconnect();load();}
    },{rootMargin:"130px"});
    observe.observe(root);
  }else{load();}
}
if(typeof document!=="undefined") mountTerrainMap(document.getElementById("terrain-maps"));

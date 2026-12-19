/* Fixed Americas hemisphere: calibrated imagery is not a forecast or radar. */
const ROOT = "/weather-assets/";
export function weatherArchive(doc) {
  if (doc?.schema !== "earthobs.weather-archive.v1" || doc.archive !== true ||
      doc.layer !== "GOES-East_ABI_GeoColor" || !Array.isArray(doc.frames) ||
      doc.frames.length < 2 || doc.frames.length > 12) throw new Error("No qualified weather archive");
  let previous = 0;
  const names = new Set();
  const frames = doc.frames.map(f => {
    const time = Date.parse(f.utc);
    let src;
    try { src = new URL(f.source_url); } catch { throw new Error("Invalid observation source"); }
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(f.utc) ||
        !Number.isFinite(time) || time <= previous || !/^goes-\d{1,2}-[a-f0-9]{12}\.webp$/.test(f.src) ||
        names.has(f.src) || !/^[a-f0-9]{64}$/.test(f.sha256) || !/^[a-f0-9]{64}$/.test(f.source_sha256) ||
        src.origin !== "https://gibs.earthdata.nasa.gov" || src.pathname !== "/wms/epsg4326/best/wms.cgi" ||
        src.searchParams.get("TIME") !== f.utc || src.searchParams.get("LAYERS") !== "GOES-East_ABI_GeoColor") {
      throw new Error("Unqualified weather frame");
    }
    names.add(f.src);
    previous = time;
    return {utc:f.utc, src:ROOT+f.src, reference:src.href};
  });
  return frames;
}

export function mountWeather(root) {
  root.innerHTML = `<div class="weather-head"><p class="eyebrow">SATELLITE ARCHIVE</p>
<h2>Clouds over the Americas</h2><p>Watch three actual NOAA satellite images. This is a dated sample, not live weather or a forecast.</p></div>
<figure class="weather-figure"><img class="weather-image" alt="" width="544" height="544" hidden>
<figcaption class="weather-status" role="status">Loading the satellite archive…</figcaption></figure>
<div class="weather-controls" aria-label="Satellite playback">
<button type="button" class="weather-play" disabled>Play</button>
<label class="weather-scrubber">Observation time <input class="weather-time" type="range" min="0" max="0" value="0" step="1" disabled></label></div>
<p class="weather-credit">NOAA/NESDIS/STAR GOES-East ABI GeoColor via <a href="https://www.earthdata.nasa.gov/data/tools/worldview">NASA Earthdata</a>.
Daylight color and nighttime infrared composite, reprojected to a fixed Americas globe. Dark areas may be outside available coverage. <a class="weather-source" hidden>Source frame ↗</a></p>`;
  const image = root.querySelector(".weather-image");
  const status = root.querySelector(".weather-status");
  const scrub = root.querySelector(".weather-time");
  const play = root.querySelector(".weather-play");
  const source = root.querySelector(".weather-source");
  let frames = [], index = 0, timer = 0, frameTicket = 0, loading = false;

  function pause() {clearInterval(timer); timer = 0; play.textContent = "Play";}
  function label(frame) { return frame.utc.replace("T"," ").replace(":00Z"," UTC"); }
  function show(i) {
    if (!Number.isInteger(i) || !frames[i]) return;
    const frame = frames[i], stamp = label(frame), ticket = ++frameTicket;
    const next = new Image();
    index = i; loading = true; scrub.value = String(i); scrub.setAttribute("aria-valuetext",stamp);
    image.hidden = true;
    source.hidden = true;
    status.textContent = "Loading observation for " + stamp + "…";
    function unavailable() {
      if (ticket !== frameTicket) return;
      clearTimeout(deadline);
      loading=false; pause(); status.textContent="Observation unavailable for " + stamp + ". No substitute was used.";
    }
    const deadline = setTimeout(unavailable,8000);
    next.onload = () => {
      if(ticket !== frameTicket || !loading) return;
      clearTimeout(deadline); loading = false; image.src = next.src;
      image.alt = "GOES-East GeoColor satellite view of the Americas, " + stamp;
      image.hidden = false; source.href = frame.reference; source.hidden = false;
      status.textContent = stamp + " · " + (i+1) + " of " + frames.length;
    };
    next.onerror = unavailable;
    next.src = frame.src;
  }

  play.addEventListener("click",()=>{
    if(timer){pause();return;}
    if(frames.length<2)return;
    play.textContent="Pause";
    timer=setInterval(()=>{if(!loading)show((index+1)%frames.length);},1200);
  });
  scrub.addEventListener("input",()=>{pause();show(Number(scrub.value));});
  document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
  const visibility = new IntersectionObserver(entries => { if(!entries[0]?.isIntersecting)pause(); });
  visibility.observe(root);
  root.addEventListener("earthobs:pause-weather",pause);

  fetch(ROOT+"manifest.json",{signal:AbortSignal.timeout(10000)})
    .then(r=>{if(!r.ok)throw new Error("unavailable");return r.json();})
    .then(doc=>{frames=weatherArchive(doc); scrub.max=String(frames.length-1); scrub.disabled=false; play.disabled=false; show(0);})
    .catch(()=>{status.textContent="Satellite archive unavailable. No simulated imagery was substituted.";});
}

const root = typeof document !== "undefined" ? document.getElementById("weather-view") : null;
if(root)mountWeather(root);

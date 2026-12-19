"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const browse=$("view-explore"),weather=$("view-weather");
  const exploreView=$("explore-view"),weatherView=$("weather-view");
  function select(mode){
    const w=mode==="weather";
    exploreView.hidden=w;weatherView.hidden=!w;
    browse.setAttribute("aria-pressed",String(!w));weather.setAttribute("aria-pressed",String(w));
    if(!w)weatherView.dispatchEvent(new Event("earthobs:pause-weather"));
  }
  browse.addEventListener("click",()=>select("explore"));
  weather.addEventListener("click",()=>select("weather"));
  for(const a of document.querySelectorAll("[data-open-weather]"))a.addEventListener("click",()=>select("weather"));
  function getHash(){
    if(location.hash==="#weather-view")select("weather");
    else if(location.hash==="#navigator")select("explore");
  }
  // Science Lab's explicit “Show on globe” and “Run on globe” actions reveal
  // their own view rather than changing a renderer the user cannot see.
  window.addEventListener("earthobs:show-experiment",()=>select("explore"));
  $("live-experiment").addEventListener("submit",()=>select("explore"));
  window.addEventListener("hashchange",getHash);getHash();
})();

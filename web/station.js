"use strict";
(() => {
  const byId=id=>document.getElementById(id);
  const button=byId("station-refresh"),status=byId("station-status"),values=byId("station-values");
  button.addEventListener("click",async()=>{
    button.disabled=true;values.replaceChildren();status.textContent="Checking the airport station…";
    try{
      const response=await fetch("/.netlify/functions/avl-weather",{signal:AbortSignal.timeout(11000)});
      if(!response.ok)throw Error();
      const reading=await response.json();
      const stamp=Date.parse(reading.observed_utc);
      if(reading.schema!=="earthobs.station-observation.v1"||reading.station!=="KAVL"||
         !Number.isFinite(stamp)||stamp>Date.now()+300000||Date.now()-stamp>4*3600000)throw Error();
      for(const [name,value,unit] of [["Temperature",reading.temperature_c,"°C"],["Wind speed",reading.wind_knots,"kt"],["Dew point",reading.dewpoint_c,"°C"]]){
        const li=document.createElement("li");
        li.textContent=name+": "+(Number.isFinite(value)?value.toFixed(1)+" "+unit:"not reported");
        values.append(li);
      }
      status.textContent="Observed "+new Date(stamp).toISOString().replace("T"," ").slice(0,16)+" UTC · KAVL airport, not the terrain tile.";
    }catch{status.textContent="No recent station observation available. No estimate was substituted.";}
    finally{button.disabled=false;}
  });
})();

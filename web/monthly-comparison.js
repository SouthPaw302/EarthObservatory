"use strict";
(() => {
  const byId=id=>document.getElementById(id);
  const status=byId("monthly-status"), select=byId("monthly-strength"), results=byId("monthly-results"),
    downloadJson=byId("monthly-json"), downloadCsv=byId("monthly-csv");
  const dataset="NOAA ERSST v5", doi="10.7289/V5T72FNM";
  const classification="numerical_response_not_forecast_or_observed_change";
  const digest=value=>typeof value==="string"&&/^[a-f0-9]{64}$/.test(value);
  const stats=m=>m&&[m.mean_c,m.rms_c,m.max_abs_c].every(Number.isFinite)&&
    m.rms_c>=0&&Math.abs(m.mean_c)<=m.rms_c+1e-12&&m.rms_c<=m.max_abs_c+1e-12&&m.max_abs_c<=96;
  const validRun=(r,month)=>stats(r)&&r.month===month&&r.solver==="earthobs.masked_diffusion.v1"&&
    [r.source_sha256,r.baseline_sha256,r.output_sha256].every(digest)&&r.baseline_sha256!==r.output_sha256;
  const validCase=(c,i)=>c?.parameters?.coefficient===[0.06,0.12][i]&&c.parameters.steps===8&&
    Array.isArray(c.grid)&&c.grid.length===2&&c.grid[0]===89&&c.grid[1]===180&&c.paired_cells===10988&&
    Array.isArray(c.runs)&&c.runs.length===2&&validRun(c.runs[0],"2025-01")&&validRun(c.runs[1],"2025-02")&&
    c.runs[0].source_sha256!==c.runs[1].source_sha256&&stats(c.february_minus_january);
  let content, cases=[];
  const add=(parent,tag,value)=>{
    const element=document.createElement(tag);
    element.textContent=value;
    parent.append(element);
    return element;
  };
  const choice=()=>cases.find(c=>String(c.parameters.coefficient)===select.value);
  const format=value=>(Math.abs(value)<0.0005?0:value).toFixed(3)+" °C";
  function render(){
    const c=choice();
    results.replaceChildren();
    if(!c)return;
    for(const [title,metrics] of [
      ["January 2025",c.runs[0]],["February 2025",c.runs[1]],["February minus January response",c.february_minus_january],
    ]){
      const card=add(results,"article","");
      add(card,"h4",title);
      const dl=add(card,"dl","");
      for(const [label,value] of [["Mean",metrics.mean_c],["RMS",metrics.rms_c],["Maximum absolute",metrics.max_abs_c]]){
        add(dl,"dt",label);add(dl,"dd",format(value));
      }
      if(metrics.output_sha256){
        const details=add(card,"details","");add(details,"summary","Provenance");
        for(const [label,d] of [["Source",metrics.source_sha256],["Baseline",metrics.baseline_sha256],["Result",metrics.output_sha256]]){
          const line=add(details,"p",label+": ");add(line,"code",d);
        }
      }
    }
    status.textContent=c.paired_cells.toLocaleString()+" matched ocean cells · "+c.parameters.steps+
      " iterations · each month compared with its own zero-diffusion run.";
  }
  function save(name,type,body){
    const object=URL.createObjectURL(new Blob([body],{type}));
    const link=document.createElement("a");
    link.href=object;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(object),1000);
  }
  select.addEventListener("change",render);
  downloadJson.addEventListener("click",()=>{
    if(content)save("earthobservatory-noaa-monthly-comparison.json","application/json",content);
  });
  downloadCsv.addEventListener("click",()=>{
    const c=choice();if(!c)return;
    const [a,b]=c.runs;
    const head=["dataset","doi","classification","comparison_kind","period","coefficient","steps","paired_cells",
      "mean_c","rms_c","max_abs_c","solver","source_sha256","baseline_sha256","output_sha256"];
    const rows=[
      ["against_own_zero_diffusion",a.month,a],
      ["against_own_zero_diffusion",b.month,b],
      ["february_minus_january_response",b.month+" minus "+a.month,c.february_minus_january],
    ].map(([kind,period,r])=>[dataset,doi,classification,kind,period,c.parameters.coefficient,c.parameters.steps,
      c.paired_cells,r.mean_c,r.rms_c,r.max_abs_c,a.solver,r.source_sha256,r.baseline_sha256,r.output_sha256]);
    save("earthobservatory-noaa-monthly-"+c.parameters.coefficient+".csv","text/csv;charset=utf-8",
      [head,...rows].map(row=>row.join(",")).join("\r\n")+"\r\n");
  });
  fetch("/monthly-comparison.json",{cache:"no-store"}).then(async r=>{
    if(!r.ok)throw Error("missing comparison");
    const raw=await r.text();
    if(raw.length>16384)throw Error("manifest too large");
    const m=JSON.parse(raw);
    if(m.schema!=="earthobs.monthly-response-comparison.v1"||m.classification!==classification||
       m.dataset!==dataset||m.dataset_doi!==doi||m.units!=="degC"||!Array.isArray(m.comparisons)||
       m.comparisons.length!==2||!m.comparisons.every(validCase))throw Error("invalid comparison");
    if(m.comparisons[0].runs.some((r,i)=>["source_sha256","baseline_sha256"].some(key=>r[key]!==m.comparisons[1].runs[i][key])))
      throw Error("inconsistent source or baseline");
    cases=m.comparisons;
    for(const c of cases){
      const value=String(c.parameters.coefficient);select.add(new Option(value,value));
    }
    select.value="0.12";
    render();
    content=raw;
    select.disabled=downloadJson.disabled=downloadCsv.disabled=false;
  }).catch(()=>{
    status.textContent="Verified month comparison unavailable. No substitute data are displayed.";
  });
})();

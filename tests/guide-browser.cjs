const assert=require("node:assert/strict");
const {chromium}=require("playwright");
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage({viewport:{width:420,height:860}});
  const outbound=[];
  page.on("request",r=>outbound.push(r.url()));
  await page.route("**/simulation/index.html",r=>r.abort());
  const base=process.env.EARTHOBS_TEST_URL||"http://127.0.0.1:8765";
  const endpoint="**/.netlify/functions/avl-weather";
  await page.route(endpoint,r=>r.fulfill({json:{schema:"earthobs.station-observation.v1",station:"KAVL",
    temperature_c:0,wind_knots:7,dewpoint_c:null,observed_utc:new Date(Date.now()-30000).toISOString()}}));
  await page.goto(base);
  const guide=page.locator("#field-guide");
  const ask=async text=>{await guide.getByLabel("Question").fill(text);await guide.getByRole("button",{name:"Find answer"}).click();};
  await ask("Do you show live weather radar?");
  await guide.getByRole("heading",{name:"Live weather coverage"}).waitFor();
  assert.match(await guide.locator("#guide-results").innerText(),/no live radar or global weather feed/);
  await ask("pizza in Istanbul");
  await guide.getByText("No matching evidence",{exact:false}).waitFor();
  await guide.getByLabel("Use on-device MiniLM",{exact:false}).check();
  await ask("How do scientists infer how far away a star is?");
  await guide.getByText("MiniLM on this device",{exact:false}).waitFor({timeout:110000});
  await guide.getByRole("heading",{name:"Gaia stars and distance alternatives"}).waitFor();
  assert.ok(outbound.some(url=>url.includes("/onnx/model_quantized.onnx")));
  assert.ok(outbound.every(url=>new URL(url).origin===new URL(base).origin),"Question or model request escaped site");
  await page.getByRole("button",{name:"Check station weather"}).click();
  await page.getByText("Temperature: 0.0 °C").waitFor();
  await page.getByText("Dew point: not reported").waitFor();
  await page.unroute(endpoint);
  await page.route(endpoint,r=>r.fulfill({status:503,json:{status:"unavailable"}}));
  await page.getByRole("button",{name:"Check station weather"}).click();
  await page.getByText("No recent station observation available.",{exact:false}).waitFor();
  assert.equal(await page.locator("#station-values li").count(),0);
  console.log("PASS: real on-device MiniLM, cited records, no arbitrary generation or outbound questions");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

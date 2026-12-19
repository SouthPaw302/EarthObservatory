const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require("playwright");

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EARTHOBS_CHROMIUM||undefined});
  try{
    const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true,acceptDownloads:true});
    await page.route("**/simulation/index.html",r=>r.abort());
    const url=process.env.EARTHOBS_TEST_URL||"http://127.0.0.1:8765";
    await page.goto(url);
    await page.getByRole("button",{name:"Open Science Lab"}).tap();
    const scope=page.locator("#monthly-comparison");
    await scope.getByText(/10,988 matched ocean cells/).waitFor();
    await scope.getByText("February minus January response",{exact:true}).waitFor();
    assert.match(await scope.innerText(),/0\.112 °C/);
    assert.equal(await scope.locator("#monthly-strength").inputValue(),"0.12");
    await scope.getByLabel("Diffusion strength").selectOption("0.06");
    assert.match(await scope.innerText(),/0\.082 °C/);
    assert.equal(await scope.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
    const csvPromise=page.waitForEvent("download");
    await scope.getByRole("button",{name:"Download selected comparison CSV"}).tap();
    const csv=fs.readFileSync(await (await csvPromise).path(),"utf8");
    assert.equal(csv.trim().split(/\r?\n/).length,4);
    assert.match(csv,/2025-02 minus 2025-01,0\.06,8,10988,/);
    const jsonPromise=page.waitForEvent("download");
    await scope.getByRole("button",{name:"Download full comparison JSON"}).tap();
    const raw=fs.readFileSync(await (await jsonPromise).path(),"utf8");
    const official=await page.request.get(new URL("/monthly-comparison.json",url).href);
    assert.equal(raw,await official.text());
    const report=JSON.parse(raw);
    const jan=await (await page.request.get(new URL("/experiments.json",url).href)).json();
    for (const c of report.comparisons){
      const preset=jan.entries.find(e=>e.parameters.coefficient===c.parameters.coefficient);
      assert.equal(c.runs[0].output_sha256,preset.output_sha256);
      assert.equal(c.runs[0].baseline_sha256,preset.comparison.reference_sha256);
      assert.equal(c.runs[0].source_sha256,preset.source_sha256);
    }
    assert.match(await page.locator("#engine-state").innerText(),/waiting|unavailable|not connected/i);
    await page.route("**/monthly-comparison.json",r=>r.fulfill({json:{...report,classification:"forecast"}}));
    await page.reload();
    await page.getByRole("button",{name:"Open Science Lab"}).tap();
    await scope.getByText(/Verified month comparison unavailable/).waitFor();
    assert.equal(await scope.locator("article").count(),0);
    assert.equal(await scope.getByRole("button",{name:"Download full comparison JSON"}).isDisabled(),true);
    console.log("PASS: mobile browser without Godot, matched January identity, parameter switch, byte-exact JSON, CSV and invalid-report rejection");
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

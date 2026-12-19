// Real exported Godot in Chromium, not a mocked postMessage sender.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EARTHOBS_CHROMIUM || undefined,args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
  try{
    const page=await browser.newPage({viewport:{width:420,height:900},hasTouch:true,isMobile:true,acceptDownloads:true});
    const response=await page.goto(process.env.EARTHOBS_TEST_URL || "http://127.0.0.1:8765");
    assert.equal(response.status(),200);
    const cards=page.locator("#experiment-library-grid article");
    await page.getByText("3 qualified numerical experiments", {exact:false}).waitFor({timeout:60000});
    assert.equal(await cards.count(),3);
    await page.locator("#engine-state").filter({hasText:"Godot 4 connected"}).waitFor({state:"visible",timeout:90000});
    const button=cards.filter({hasText:"Sensitivity 0.12"}).getByRole("button",{name:"Show on globe"});
    const id=await button.getAttribute("data-scenario-id");
    assert.match(id,/^[0-9a-f]{64}$/);
    await button.tap();
    await page.getByText("Godot loaded experiment "+id.slice(0,12),{exact:false}).waitFor({timeout:12000});
    assert.equal(await page.locator("#layer").inputValue(),"scenario");
    await page.getByText("Now shown on the globe.",{exact:true}).waitFor();
    const downloadPromise=page.waitForEvent("download");
    await cards.filter({hasText:"Sensitivity 0.12"}).getByRole("button",{name:"Download result summary"}).tap();
    const download=await downloadPromise;
    assert.equal(download.suggestedFilename(),"experiment-"+id+".json");
    const zoom=page.locator("#zoom-level");
    const before=await zoom.innerText();
    await page.locator("[data-cmd=zoom_in]").tap();
    await page.waitForFunction(initial=>document.getElementById("zoom-level").textContent!==initial,before);
    await page.locator("#live-month").selectOption("2025-01");
    await page.locator("#live-coefficient").fill("0.14");
    await page.locator("#live-steps").fill("11");
    await page.getByRole("button",{name:"Run on globe"}).tap();
    await page.locator("#live-status").filter({hasText:"Experiment complete"}).waitFor({timeout:25000});
    assert.equal(await page.locator("#layer").inputValue(),"scenario");
    await page.getByRole("button",{name:"Original NOAA",exact:true}).tap();
    assert.equal(await page.locator("#layer").inputValue(),"sst");
    await page.getByRole("button",{name:"Experiment result",exact:true}).tap();
    assert.equal(await page.locator("#layer").inputValue(),"scenario");
    const recipeDownload=page.waitForEvent("download");
    await page.getByRole("button",{name:"Download run recipe"}).tap();
    const recipeFile=await recipeDownload;
    const path=process.env.EARTHOBS_RECIPE_OUT || await recipeFile.path();
    if(process.env.EARTHOBS_RECIPE_OUT)await recipeFile.saveAs(path);
    const recipe=JSON.parse(require("node:fs").readFileSync(path,"utf8"));
    assert.equal(recipe.source.month,"2025-01");
    assert.equal(recipe.parameters.coefficient,0.14);
    assert.equal(recipe.parameters.steps,11);
    assert.equal(recipe.diagnostics.valid_cells,10988);
    assert.ok(recipe.diagnostics.rms_delta_c>0);
    assert.match(recipe.field_sha256,/^[0-9a-f]{64}$/);
    await page.locator("#play").tap();
    await page.waitForFunction(()=>document.getElementById("layer").value==="sst");
    await page.locator("#play").tap();
    const info=await page.request.get(new URL("/build-info.json",page.url()).href);
    assert.match((await info.json()).revision,/^[0-9a-f]{40}$/);
    console.log("PASS: mobile-sized browser, real Godot handshake, exact preset, zoom, custom result, NOAA comparison, recipe download and playback");
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});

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
    const info=await page.request.get(new URL("/build-info.json",page.url()).href);
    assert.match((await info.json()).revision,/^[0-9a-f]{40}$/);
    console.log("PASS: mobile-sized browser, real Godot handshake, exact preset, receipt download and camera zoom");
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});

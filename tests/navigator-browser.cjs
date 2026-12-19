const assert=require("node:assert/strict");
const {chromium}=require("playwright");

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EARTHOBS_CHROMIUM||undefined,
    args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
  try{
    const page=await browser.newPage({viewport:{width:410,height:860},hasTouch:true,isMobile:true,reducedMotion:"reduce"});
    const url=process.env.EARTHOBS_TEST_URL||"http://127.0.0.1:8765";
    // Exercise the expected official external observation request, with a small
    // controlled image for the browser layout assertion. The Netlify smoke
    // separately checks that the actual NASA image decodes and is visible.
    const nasa="https://assets.science.nasa.gov/dynamicimage/assets/science/missions/rst/releases/2026/12/STScI-01M90ZZTSTZEH4SZN6SVCJZVN4.jpg";
    await page.route(nasa+"?**",r=>r.fulfill({contentType:"image/png",
      body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII=","base64")}));
    await page.goto(url);
    await page.locator("#engine-state").filter({hasText:"Godot 4 connected"}).waitFor({timeout:90000});
    assert.equal(await page.locator("#science-lab").getAttribute("open"),null);
    assert.equal(await page.locator("#research-workspace").isVisible(),false);
    assert.equal(await page.locator("#navigator").evaluate(el=>el.scrollWidth<=el.clientWidth),true);
    await page.getByRole("button",{name:"Fly there",exact:true}).tap();
    await page.locator("#navigator-status").filter({hasText:"Flying to your chosen coordinates"}).waitFor();
    await page.getByLabel("Ocean data month").selectOption("2025-02");
    await page.locator("#period").filter({hasText:"2025-02"}).waitFor({state:"attached"});
    const earthFrame=await page.frameLocator("#godot-frame").locator("canvas").screenshot();
    await page.getByRole("button",{name:/Asheville terrain/}).tap();
    await page.locator("#navigator-status").filter({hasText:"Asheville, North Carolina"}).waitFor();
    assert.equal(await page.locator("#terrain-trip").isVisible(),true);
    const mountainFrame=await page.frameLocator("#godot-frame").locator("canvas").screenshot();
    assert.notDeepEqual(mountainFrame,earthFrame,"The terrain tile did not replace the globe view");
    await page.getByRole("button",{name:/Nearby stars/}).tap();
    await page.locator("#navigator-status").filter({hasText:"real Gaia stars"}).waitFor();
    const gaiaFrame=await page.frameLocator("#godot-frame").locator("canvas").screenshot();
    assert.notDeepEqual(gaiaFrame,earthFrame,"Earth and Gaia canvases rendered the same frame");
    const distance=page.locator("#gaia-distance");
    const base=await distance.innerText();
    assert.match(base,/parsecs · Gaia DR3 \d+/);
    const id=base.split("Gaia DR3 ")[1];
    await page.getByRole("button",{name:"Farther estimate"}).tap();
    await page.waitForFunction(original=>document.getElementById("gaia-distance").textContent!==original,base);
    const far=parseFloat(await distance.innerText());
    assert.ok(far>parseFloat(base));
    await page.getByRole("button",{name:"Nearer estimate"}).tap();
    await page.waitForFunction(expected=>parseFloat(document.getElementById("gaia-distance").textContent)<expected,parseFloat(base));
    assert.match(await distance.innerText(),new RegExp(id+"$"));
    const star=page.getByLabel("Select a measured star");
    const next=await star.locator("option").evaluateAll((items,original)=>items.find(item=>item.value!==original).value,id);
    await star.selectOption(next);
    await page.waitForFunction(expected=>document.getElementById("gaia-distance").textContent.endsWith(expected),next);
    await page.getByRole("button",{name:"Open Science Lab"}).tap();
    await page.locator("#navigator-evidence-values").filter({hasText:/positions at epoch 2016/}).waitFor();
    assert.equal(await page.locator("#research-workspace").isVisible(),true);
    await page.getByRole("button",{name:/Fornax A/}).tap();
    await page.locator("#navigator-status").filter({hasText:"RA 50.6737°"}).waitFor();
    await page.waitForFunction(()=>document.querySelector("#roman-photo").naturalWidth>0);
    await page.getByRole("button",{name:/^Earth(?:\s+Planet\s*&\s*oceans)?$/}).tap();
    await page.locator("#navigator-status").filter({hasText:"Back at Earth"}).waitFor();
    assert.equal(await page.locator("#roman-image").isVisible(),false);
    console.log("PASS: real Godot Earth/Gaia canvases, measured-source alternatives, coordinate-linked Roman observation and isolated Science Lab");
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

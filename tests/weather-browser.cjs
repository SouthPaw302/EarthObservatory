const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async()=>{
  const browser = await chromium.launch({headless:true,executablePath:process.env.EARTHOBS_CHROMIUM||undefined,
      args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
  try{
    const page=await browser.newPage({viewport:{width:412,height:860},hasTouch:true,isMobile:true,
      reducedMotion:"reduce"});
    const base=process.env.EARTHOBS_TEST_URL||"http://127.0.0.1:8765";
    await page.goto(base);
    const panel=page.locator("#weather-view");
    if(!await panel.isVisible()){
      // A combined app may present weather as a destination; a standalone mount is already visible.
      await page.getByRole("button",{name:/^weather\b/i}).first().tap();
    }
    const status=panel.getByRole("status");
    await status.filter({hasText:"15:00 UTC"}).waitFor();
    const img=panel.getByRole("img");
    assert.equal(await img.evaluate(i=>i.naturalWidth),544);
    await panel.getByRole("button",{name:"Play",exact:true}).tap();
    await status.filter({hasText:"15:20 UTC"}).waitFor();
    await panel.getByRole("button",{name:"Pause",exact:true}).tap();
    const slider=panel.getByRole("slider");
    await slider.press("End");
    await status.filter({hasText:"15:40 UTC"}).waitFor();
    assert.match(await slider.getAttribute("aria-valuetext"),/15:40 UTC$/);
    await page.close();
    const missing=await browser.newPage();
    await missing.route("**/weather-assets/goes-1-*.webp",r=>r.abort());
    await missing.goto(base);
    await missing.getByRole("button",{name:"Weather playback",exact:true}).click();
    await missing.locator(".weather-status").filter({hasText:"Observation unavailable for 2026-12-18 15:00 UTC"}).waitFor();
    assert.equal(await missing.locator(".weather-image").isVisible(),false);
    console.log("PASS : verified GOES frames, touch playback and pause, keyboard time, missing frame without substitute");
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

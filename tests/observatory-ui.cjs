const assert=require("node:assert/strict");
const {chromium}=require("playwright");
(async()=>{
 const browser=await chromium.launch({headless:true,args:["--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 try{
  for(const width of [360,1280]){
   const p=await browser.newPage({viewport:{width,height:900},hasTouch:width===360,reducedMotion:"reduce"});
   const url=process.env.EARTHOBS_TEST_URL||"http://127.0.0.1:8765";
   await p.goto(url);
   await p.locator("#engine-state").filter({hasText:"Godot 4 connected"}).waitFor({timeout:90000});
   const compare=await p.evaluate(()=>({page:document.documentElement.scrollWidth,viewport:innerWidth,
      scene:document.getElementById("scene").getBoundingClientRect().top+scrollY,
      height:innerHeight,
      guide:document.getElementById("field-guide").getBoundingClientRect().top+scrollY,
      action:document.getElementById("view-weather").getBoundingClientRect().height
   }));
   assert.ok(compare.page<=compare.viewport+1,"Viewport overflow");
   assert.ok(compare.scene<compare.guide,"Globe must precede the guide");
   assert.ok(compare.scene<compare.height*0.5,"Globe starts below the first half of the entry viewport: "+JSON.stringify(compare));
   assert.ok(compare.action>=44,"Weather action too small");
   assert.equal(await p.locator("#science-lab").getAttribute("open"),null,"Science Lab should be optional");
   await p.locator("#view-weather").press("Space");
   assert.equal(await p.locator("#view-weather").getAttribute("aria-pressed"),"true");
   assert.equal(await p.locator("#weather-view").isVisible(),true);
   assert.equal(await p.locator("#explore-view").isVisible(),false);
   const dated=p.locator(".weather-status");
   await dated.filter({hasText:"15:00 UTC"}).waitFor();
   assert.ok(await p.locator(".weather-image").evaluate(img=>img.naturalWidth>0));
   await p.locator(".weather-play").press("Enter");
   await dated.filter({hasText:"15:20 UTC"}).waitFor();
   await p.locator("#view-explore").press("Enter");
   assert.equal(await p.locator("#explore-view").isVisible(),true);
   assert.equal(await p.locator("#weather-view").isVisible(),false);
   assert.equal(await p.locator(".weather-play").textContent(),"Play");
   await p.locator('[data-destination="terrain"]').click();
   await p.locator("#navigator-status").filter({hasText:"Descending to"}).waitFor();
   await p.locator("#scene-source summary").press("Enter");
   await p.locator("#scene-source-copy").filter({hasText:"NASA SRTM"}).waitFor();
   await p.locator("#scene-extras > summary").press("Enter");
   const map=p.locator("#terrain-maps");
   const roads=map.getByRole("button",{name:"Roads & places"});
   await roads.scrollIntoViewIfNeeded();
   await map.getByRole("status").filter({hasText:"Aerial photograph and streets are ready"}).waitFor({timeout:18000});
   const mapPhoto=map.locator('img');
   assert.ok(await mapPhoto.evaluate(e=>!e.hidden&&e.naturalWidth===512));
   await roads.press("Space");
   assert.equal(await roads.getAttribute("aria-pressed"),"false");
   assert.equal(await map.locator("svg").isVisible(),false);
   await roads.press("Space");
   assert.equal(await map.locator("svg").isVisible(),true);
   const film=p.locator("#scene-extras video");
   assert.equal(await film.isVisible(),true);
   assert.equal(await film.evaluate(e=>e.paused&&!e.autoplay),true);
   assert.equal(await film.locator("track").getAttribute("kind"),"captions");
   const media=await p.request.get(new URL("/media/asheville-preview.mp4",url).href);
   assert.equal(media.status(),200);
   assert.match(media.headers()["content-type"],/^video\/mp4/);
   await p.close();
  }
  console.log("PASS: PO scene-first 360/1280 px, keyboard mode switching, visible source evidence and opt-in captioned film");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

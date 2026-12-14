/* python test_element_behaviour.py /tmp/panel-behaviour.html, then pass that path here. */
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {pathToFileURL}=require('node:url');
const a=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch();
 try {
  const p=await browser.newPage({viewport:{width:1440,height:700},reducedMotion:'reduce'});p.setDefaultTimeout(3500);
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(pathToFileURL(process.argv[2]).href);
  const item=id=>p.locator(`[data-layer="${id}"]`), near=(x,y)=>a.ok(Math.abs(x-y)<1.5,`${x} vs ${y}`);
  for(const [id,child,axes] of [['horizontal','far-right','auto,hidden'],['vertical','far-down','hidden,auto'],['both','diagonal','auto,auto'],['clipped','outside-clip','hidden,hidden']]){
   const result=await item(id).evaluate((e,c)=>{const s=getComputedStyle(e);return [s.overflowX+','+s.overflowY,e.scrollWidth>e.clientWidth,e.scrollHeight>e.clientHeight,e.querySelector('[data-layer="'+c+'"]')!==null];},child);
   a.equal(result[0],axes);a.equal(result[3],true);
   if(axes.startsWith('auto')){a.equal(result[1],true);a.ok(await item(id).evaluate(e=>{e.scrollLeft=900;return e.scrollLeft;})>0);}
   if(axes.endsWith('auto')){a.equal(result[2],true);a.ok(await item(id).evaluate(e=>{e.scrollTop=900;return e.scrollTop;})>0);}
  }
  await p.waitForTimeout(70);near((await item('nested-sticky').boundingBox()).y,(await item('vertical').boundingBox()).y);
  await p.evaluate(()=>scrollTo(0,450));await p.waitForTimeout(120);
  near((await item('fixed').boundingBox()).y,30);near((await item('sticky').boundingBox()).y,12);const bottom=await item('bottom').boundingBox();near(bottom.y+bottom.height,690);
  await p.evaluate(()=>scrollTo(0,0));await p.setViewportSize({width:900,height:700});await p.waitForTimeout(100);
  const center=await item('center').boundingBox(), right=await item('right').boundingBox(), fixed=await item('fixed').boundingBox();
  near(center.x+center.width/2,450);near(center.width,160);near(900-right.x-right.width,50);near(fixed.width,110);near(fixed.height,40);
  const fill=await item('fills').boundingBox(), parent=await item('parent').boundingBox();near(fill.width,parent.width);near(fill.height,parent.height);
  a.ok((await item('hug').boundingBox()).width<100);
  a.equal(await item('loading').getAttribute('aria-busy'),'true');a.equal(await item('error').getAttribute('aria-invalid'),'true');a.equal(await item('component').isDisabled(),true);
  await item('enable').click();a.equal(await item('component').isEnabled(),true);a.equal(await item('component').getAttribute('data-component-state'),'success');
  await item('component').focus();a.equal(await item('component').evaluate(e=>getComputedStyle(e).outlineStyle),'solid');
  await item('component').click();a.ok(await p.evaluate(()=>scrollY)>400);
  a.deepEqual(errors,[]);console.log('Chromium: states, disabled/re-enable, focus, fixed/sticky and all overflow modes, plus resize sizing and constraints verified.');
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

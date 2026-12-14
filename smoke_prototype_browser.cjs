/* Generate sample with python test_prototype_actions.py /tmp/panel-full-proto.html.
   Run with Node and Playwright, passing the HTML fixture path. */
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {pathToFileURL}=require('node:url');
const a=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch();
 try {
  const p=await browser.newPage({viewport:{width:1440,height:690}});p.setDefaultTimeout(4000);
  await p.route('https://example.com/**',r=>r.abort());
  await p.addInitScript(()=>Object.defineProperty(Navigator.prototype,'getGamepads',{value:()=>[{buttons:[{pressed:!!window.testGamepadDown}]}]}));
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  const f=p.frameLocator('iframe'), item=id=>f.locator(`[data-layer="${id}"]`);
  const load=async()=>{await p.goto(pathToFileURL(process.argv[2]).href);await item('open').waitFor();await p.waitForTimeout(75);};
  const frameTitle=async title=>{await p.waitForFunction(t=>document.querySelector('iframe').title===t,title);};
  await load();
  await item('open').click();await item('close').waitFor();await item('close').click();await item('close').waitFor({state:'hidden'});
  await item('momentary').hover();await item('close').waitFor();await p.mouse.move(1000,350);await item('close').waitFor({state:'hidden'});
  const press=await item('press').boundingBox();await p.mouse.move(press.x+20,press.y+20);await p.mouse.down();await item('close').waitFor();await p.mouse.up();await item('close').waitFor({state:'hidden'});
  await item('toggle-on').click();await item('toggle-off').waitFor();await item('toggle-on').waitFor({state:'hidden'});await item('toggle-off').click();await item('toggle-on').waitFor();
  await item('conditional').click();await frameTitle('Third');await item('Fallback destination').click();await frameTitle('Home');
  await item('set').click();await item('conditional').click();await frameTitle('Second');await item('back').waitFor();await frameTitle('Third');await item('Fallback destination').click();await frameTitle('Second');await item('back').click();await frameTitle('Home');
  async function atAnchor(){await item('goal').evaluate(e=>new Promise((ok,no)=>{const timer=setInterval(()=>{if(Math.abs(e.getBoundingClientRect().top)<2){clearInterval(timer);ok();}},20);setTimeout(()=>{clearInterval(timer);no(Error('anchor not reached'));},3000);}));}
  await item('shortcut').focus();await p.keyboard.press('Control+k');await atAnchor();
  await load();const drag=await item('drag').boundingBox();await p.mouse.move(drag.x+20,drag.y+20);await p.mouse.down();await p.mouse.move(drag.x+55,drag.y+20,{steps:5});await p.mouse.up();await atAnchor();
  await load();await item('video').locator('video').dispatchEvent('ended');await atAnchor();
  await load();await p.evaluate(()=>window.testGamepadDown=true);await atAnchor();
  await load();await item('smart-jump').click();await frameTitle('Second');
  await item('shared').waitFor();await item('shared').evaluate(el=>new Promise((ok,no)=>{const timer=setInterval(()=>{if(el.getAnimations().some(a=>a.effect.getKeyframes()[0].transform&&a.effect.getKeyframes()[0].transform!=='none')){clearInterval(timer);ok();}},20);setTimeout(()=>{clearInterval(timer);no(Error('Smart Animate did not match layer'));},1200);}));
  a.deepEqual(errors,[]);console.log('Chromium: overlays, hover/press reversal, state changes, variables, conditional branches, delay, Back, keyboard, simulated gamepad, drag and video-end event verified.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

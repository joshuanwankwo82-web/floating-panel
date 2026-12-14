/* python test_wireframe_handoff.py /tmp/panel-wire.html; pass its path here. */
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {pathToFileURL}=require('node:url');const a=require('node:assert/strict');
(async()=>{const b=await chromium.launch();try {
 const p=await b.newPage({viewport:{width:1440,height:740},reducedMotion:'reduce'});p.setDefaultTimeout(4500);
 const errors=[];p.on('pageerror',e=>errors.push(e.message));await p.route('https://example.com/**',r=>r.abort());
 await p.goto(pathToFileURL(process.argv[2]).href);
 const f=p.frameLocator('iframe'),item=id=>f.locator(`[data-layer="${id}"]`);
 await item('Navbar').waitFor();
 a.equal(await item('Current').getAttribute('aria-current'),'page');a.equal(await item('Prev').isDisabled(),true);
 const skip=f.getByRole('link',{name:'Skip to main content'});await skip.focus();await p.keyboard.press('Enter');
 a.equal(await item('Main content').evaluate(el=>el===el.ownerDocument.activeElement),true);
 await item('Navbar').evaluate(el=>el.ownerDocument.defaultView.scrollTo(0,85));
 await item('Navbar').evaluate(el=>new Promise((ok,no)=>{const t=setInterval(()=>{if(el.classList.contains('wire-shadow')){clearInterval(t);ok();}},20);setTimeout(()=>{clearInterval(t);no(Error('Missing scroll-triggered shadow'));},1000);}));
 await item('Open drawer').click();await f.getByRole('dialog',{name:'Drawer'}).waitFor();
 a.equal(await item('Drawer').evaluate(e=>e.ownerDocument.body.style.overflow),'hidden');
 await p.keyboard.press('Tab');a.equal(await item('Close drawer').evaluate(e=>e.ownerDocument.activeElement===e),true);
 await p.keyboard.press('Escape');await item('Drawer').waitFor({state:'hidden'});
 await item('Open drawer').click();await f.locator('.wire-backdrop').click({position:{x:600,y:130}});await item('Drawer').waitFor({state:'hidden'});
 await item('Notify').click();await f.getByText('Saved to the prototype').waitFor();await f.getByRole('button',{name:'Dismiss notification'}).click();await f.getByText('Saved to the prototype').waitFor({state:'hidden'});
 await item('Notify').click();await f.getByText('Saved to the prototype').waitFor();await f.getByText('Saved to the prototype').waitFor({state:'hidden'});
 const col=()=>item('Card grid').evaluate(e=>getComputedStyle(e).gridTemplateColumns.split(' ').length);
 for(const [w,n] of [[1440,4],[768,2],[375,1]]){await p.setViewportSize({width:w,height:740});await p.waitForTimeout(75);a.equal(await col(),n);}
 await p.setViewportSize({width:1440,height:740});
 const email=f.getByRole('textbox',{name:'Email',exact:true}), phone=f.getByRole('textbox',{name:'Phone',exact:true});
 await email.fill('bad');await phone.focus();await f.getByText('Enter a valid email.').waitFor();
 await email.fill('sample@example.org');await phone.fill('5551234567');a.equal(await phone.inputValue(),'(555) 123-4567');
 await item('Submit').click();a.equal(await item('Submit').isDisabled(),true);await f.getByRole('alert').getByText('Network error. Please try again.').waitFor();
 a.equal(await item('Submit').isEnabled(),true);
 await f.getByText('Fallback image').waitFor();await f.getByText('No records').waitFor();await f.getByRole('button',{name:'Reset'}).click();await f.getByText('No records').waitFor({state:'hidden'});
 const shipping=f.locator('.wire-accordion-btn',{hasText:'Shipping'}), returns=f.locator('.wire-accordion-btn',{hasText:'Returns'});
 a.equal(await shipping.getAttribute('aria-expanded'),'true');await returns.click();a.equal(await shipping.getAttribute('aria-expanded'),'false');
 await f.getByRole('tab',{name:'Summary'}).focus();await p.keyboard.press('ArrowRight');a.equal(await f.getByRole('tab',{name:'History'}).getAttribute('aria-selected'),'true');
 await item('Confirm').click();await f.getByRole('heading',{name:'Thank you'}).waitFor();a.equal(await p.locator('iframe').getAttribute('title'),'Confirmation');
 a.deepEqual(errors,[]);console.log('Chromium: keyboard skip/focus, nav scroll state, drawer dismissal and scroll lock, toasts, breakpoints, input mask/validation, simulated failure and redirect, content fallback, accordion and tabs verified.');
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});

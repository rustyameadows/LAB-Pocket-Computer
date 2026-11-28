const {chromium}=require(process.env.PLAYWRIGHT_CORE || 'playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const [gallery,out]=process.argv.slice(2);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN||undefined});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:900},reducedMotion:'reduce'});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route(/^https?:/,r=>r.abort());
  await page.goto(pathToFileURL(path.resolve(gallery)).href);
  await page.evaluate(()=>studyPreview.ready);
  for(const [pattern,base] of [['stars',60],['weave',69]]){
   for(const panel of ['34','40']){
    await page.locator('#pattern').selectOption(pattern);
    await page.locator('#panel').selectOption(panel);
    assert.deepEqual(await page.locator('.count').allTextContents(),[0,12,24].map(n=>(base+n)+' front LEDs'));
    for(const mount of ['trim','bare']){
     await page.locator('#mount').selectOption(mount);
     for(const view of ['full','keys']){
      await page.locator('#view').selectOption(view);
      for(const effect of ['wave','stars','ripple','map']){
       await page.locator('[data-effect="'+effect+'"]').click();
       assert.equal(await page.locator('[data-effect="'+effect+'"]').getAttribute('aria-pressed'),'true');
      }
     }
    }
   }
  }
  for(const [pattern,name] of [['stars','Star field'],['weave','Woven grid']]){
   await page.evaluate(o=>studyPreview.capture(o),{size:'40',pattern,phase:0,effect:'map',label:name+' · 4.0″   /   Mint marks the additions to R1'});
   const box=await page.locator('main').boundingBox();
   await page.screenshot({path:path.join(out,'LAB-S31-'+pattern+'-spacing-r3.png'),clip:{x:0,y:0,width:box.width,height:Math.ceil(box.height)}});
  }
  assert.deepEqual(errors,[]);
  console.log('Verified both mount states, panel sizes, patterns, crop modes, four effects and each front LED count.');
 } finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

const {chromium}=require(process.env.PLAYWRIGHT_CORE || 'playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const [gallery,out]=process.argv.slice(2);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN||undefined});
 try{
  const page=await browser.newPage({viewport:{width:1680,height:1280},reducedMotion:'reduce'});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route(/^https?:/,r=>r.abort());
  await page.goto(pathToFileURL(path.resolve(gallery)).href);
  await page.evaluate(()=>studyPreview.ready);
  const visible=page.locator('article:visible');
  assert.equal(await visible.count(),8);
  assert.deepEqual(await page.locator('.count').allTextContents(),
    [60,96,120,156,156,192,240,300].map(n=>n+' front LEDs'));
  await page.locator('#pair').click();assert.equal(await visible.count(),2);
  const ids=await page.locator('#left option').evaluateAll(ops=>ops.map(o=>o.value));
  for(const id of ids){
   await page.locator('#left').selectOption(id);
   assert.notEqual(await page.locator('#right').inputValue(),id);
   assert.equal(await visible.count(),2);
  }
  for(const size of ['34','40']){
   await page.locator('#panel').selectOption(size);
   for(const mount of ['trim','bare']){
    await page.locator('#mount').selectOption(mount);
    for(const view of ['keys','full']){
     await page.locator('#view').selectOption(view);
     for(const effect of ['wave','stars','ripple','off','map']){
      await page.locator('[data-effect="'+effect+'"]').click();
      assert.equal(await page.locator('[data-effect="'+effect+'"]').getAttribute('aria-pressed'),'true');
     }
    }
   }
  }
  await page.locator('[data-effect=wave]').click();
  await page.locator('#play').click();
  await page.waitForFunction(()=>Number(document.querySelector('#phase').value)>60);
  await page.locator('#play').click();
  assert.equal(await page.locator('#play').innerText(),'Play');
  async function shot(opts,file){
   await page.evaluate(o=>studyPreview.capture(o),opts);
   const box=await page.locator('main').boundingBox();
   await page.screenshot({path:path.join(out,file),clip:{x:0,y:0,width:box.width,height:Math.ceil(box.height)}});
  }
  for(const [size,inches] of [['34','3.4'],['40','4.0']]){
   await shot({size,effect:'map',phase:0,label:inches+'″ panel · 20 key indicators included in each count'},
     'LAB-S31-'+size+'-light-compositions-r4.png');
  }
  await page.setViewportSize({width:1150,height:900});
  await shot({size:'40',pair:['cloud','woven'],effect:'map',phase:0,label:'4.0″ panel · 156 front LEDs in each layout'},
    'LAB-S31-156-light-pair-r4.png');
  assert.deepEqual(errors,[]);console.log('Verified counts, A/B choices, mounts, sizes, camera views, five lighting modes and playback; exported both boards and the equal-count pair.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

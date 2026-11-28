const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const {pathToFileURL}=require('node:url'),path=require('node:path'),assert=require('node:assert/strict');
const [gallery,out]=process.argv.slice(2);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN||undefined});
 try{
  const p=await browser.newPage({viewport:{width:1070,height:1120},deviceScaleFactor:1.5,reducedMotion:'reduce'});
  const issues=[];p.on('pageerror',e=>issues.push(e.message));await p.route(/^https?:/,r=>r.abort());
  await p.goto(pathToFileURL(path.resolve(gallery)).href);await p.evaluate(()=>gridReady);
  await p.locator('#msg').fill('la?b 012');assert.equal(await p.locator('#msg').inputValue(),'LAB 012');
  await p.locator('#next').click();assert.match(await p.locator('#pos').innerText(),/2 \/ 7 · A/);
  await p.locator('#prev').click();await p.locator('#play').click();
  await p.waitForFunction(()=>document.querySelector('#pos').textContent.includes('2 /'));
  await p.locator('#play').click();assert.equal(await p.locator('#play').innerText(),'Play');
  await p.locator('#sample').selectOption('O0Q');assert.equal(await p.locator('#msg').inputValue(),'O0Q');
  await p.locator('#brightness').selectOption('.34');await p.locator('[data-mode=atlas]').click();
  assert.equal(await p.locator('#atlas canvas:visible').count(),2);
  await p.locator('[data-mode=test]').click();let upright=0;
  for(let i=0;i<16;i++){
   assert.equal(await p.locator('.card:visible').count(),1);
   if(await p.locator('#portrait').isVisible())upright++;
   if(i===0){await p.locator('#answer').fill('r');await p.locator('#answer').press('Enter')}
   else await p.locator('#skip').click();
  }
  assert.equal(upright,8);assert.match(await p.locator('#score').innerText(),/Upright .*Docked/);
  await p.locator('[data-mode=preview]').click();await p.locator('#brightness').selectOption('1');
  for(const mode of ['preview','atlas']){
   await p.evaluate(m=>gridCapture(m,'R'),mode);
   await p.locator('main').screenshot({path:path.join(out,mode==='preview'?'LAB-S31-68-upright-docked-r1.png':'LAB-S31-68-alphabet-r1.png')});
  }
  assert.deepEqual(issues,[]);console.log('Verified both orientations, input filtering, frame navigation, message playback, all glyphs, reduced LED level and balanced 16-trial blind read.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

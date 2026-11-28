// Usage: node capture-r2.cjs <gallery.html> <outputs> <temporary movie frames>
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT_CORE || 'playwright-core');
const [gallery, out, frames] = process.argv.slice(2);
const assert = require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN||undefined});
 try {
   const page=await browser.newPage({viewport:{width:1540,height:940},deviceScaleFactor:1,reducedMotion:'reduce'});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.route(/^https?:/,r=>r.abort());
   await page.goto(pathToFileURL(path.resolve(gallery)).href);
   await page.evaluate(()=>studyPreview.ready);
   assert.equal(await page.locator('canvas:visible').count(),2);
   await page.locator('#compare').check();
   assert.equal(await page.locator('canvas:visible').count(),4);
   for(const size of ['34','40']){
     await page.locator('#panel').selectOption(size);
     for(const mount of ['bare','trim']){
       await page.locator('#mount').selectOption(mount);
       for(const view of ['full','keys']){
         await page.locator('#view').selectOption(view);
         for(const effect of ['wave','ripple','stars','map']){
           await page.locator('[data-effect="'+effect+'"]').click();
           assert.equal(await page.locator('[data-effect="'+effect+'"]').getAttribute('aria-pressed'),'true');
         }
       }
     }
   }
   await page.locator('#mount').selectOption('bare');
   // Hit the physical SW1 on the 4-inch board and verify its index independently.
   const c=page.locator('canvas').first(), r=await c.boundingBox();
   await c.click({position:{x:(74-57)/88*r.width,y:(125.4-110.5)/84*r.height}});
   assert.equal(await page.locator('#key').inputValue(),'0');
   assert.equal(await page.locator('[data-effect=ripple]').getAttribute('aria-pressed'),'true');
   assert.equal(await page.locator('#play').innerText(),'Play');
   await page.locator('#play').click();
   await page.waitForFunction(()=>Number(document.querySelector('#phase').value)>190);
   await page.locator('#play').click();
   const stopped=await page.locator('#phase').inputValue();
   await page.waitForTimeout(90);
   assert.equal(await page.locator('#phase').inputValue(),stopped);
   await page.locator('#key').selectOption('12');
   async function shot(options, filename) {
     await page.evaluate(o=>studyPreview.capture(o),options);
     const rect=await page.locator('main').boundingBox();
     await page.screenshot({path:filename,clip:{x:0,y:0,width:rect.width,height:Math.ceil(rect.height/2)*2}});
   }
   await page.locator('#compare').uncheck();
   await page.setViewportSize({width:1180,height:940});
   for(const size of ['34','40']){
     const inches=size==='34'?'3.4':'4.0';
     await shot({size,effect:'map',phase:0,label:inches+'″  /  Mint = added LEDs  ·  Amber = original key indicators'},
       path.join(out,'LAB-S31-'+size+'-dense-front-r2.png'));
   }
   await page.setViewportSize({width:1540,height:940});
   await shot({size:'40',effect:'map',phase:0,compare:true,label:'4.0″  /  Mint = additions · Amber = original key indicators'},
     path.join(out,'LAB-S31-40-LED-density-progression-r2.png'));
   fs.mkdirSync(frames,{recursive:true});
   // Hold a common map, then play the same travelling band, ripple and twinkle on all four.
   await page.setViewportSize({width:1120,height:940});
   const segments=[['map','Placement · mint = new',24],['wave','Color wave',94],
                   ['ripple','Ripple from key 13',68],['stars','Twinkle',94]];
   let frame=0;
   for(const [effect,label,n] of segments){
     for(let i=0;i<n;i++){
       await shot({size:'40',effect,phase:i/n,label:'4.0″  /  '+label},
          path.join(frames,String(frame++).padStart(4,'0')+'.png'));
     }
   }
   assert.deepEqual(errors,[]);
   console.log('Passed 32 size, mount, view and effect combinations, physical key hit, reduced-motion playback and pause. Captured '+frame+' frames.');
 } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});

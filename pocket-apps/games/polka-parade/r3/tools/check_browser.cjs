/* Run with PLAYWRIGHT_PATH and CHROME_PATH pointing at a local browser runtime. */
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const root = path.resolve(__dirname,'..');
const url = pathToFileURL(path.join(root,'dist','LAB-Pocket-Polka-Parade-r3.html')).href;
const plans = JSON.parse(fs.readFileSync(path.join(root,'cache','solutions.json')));
async function expectMode(page,mode) {
  await page.waitForFunction(m=>state.mode===m,mode,{timeout:3500});
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox']});
 try{
  const errors=[],network=[];
  for(const mobile of [false,true]){
   const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:940,height:840},isMobile:mobile,hasTouch:mobile});
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
   await page.goto(url);await page.waitForFunction(()=>ready,null,{timeout:6000});
   if(!mobile){
    await page.keyboard.press('Enter');await expectMode(page,'ready');
    await page.keyboard.press('ArrowRight');await expectMode(page,'play');
    await page.waitForFunction(()=>state.gathered===1);
    await page.keyboard.press('Space');await expectMode(page,'pause');
    const phase=await page.evaluate(()=>state.phase);
    await page.waitForTimeout(130);assert.equal(await page.evaluate(()=>state.phase),phase);
    await page.getByRole('button',{name:'Resume'}).click();await expectMode(page,'play');
    const result=await page.evaluate(routes=>{
      init();step(['a']);
      for(const [n,route] of routes.entries()){
        for(const direction of route){
          step([KEYS[direction]]);
          for(let i=1;i<PACES[n];i++)step([]);
        }
        if(n<2){if(state.mode!=='home')throw Error('Missing home');step(['a'])}
      }
      return [state.mode,state.score];
    },plans);
    assert.deepEqual(result,['finish',15]);
   }else{
    const bounds=await page.locator('canvas').boundingBox();
    const x=bounds.x+bounds.width/2,y=bounds.y+bounds.height/2;
    await page.touchscreen.tap(x,y);await expectMode(page,'ready');
    const cdp=await page.context().newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});
    await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x+60,y}]});
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
    await expectMode(page,'play');
    await page.getByRole('button',{name:'Down',exact:true}).tap();
    await page.waitForFunction(()=>state.direction===1,null,{timeout:2600});
    await page.getByRole('button',{name:'Pause',exact:true}).tap();await expectMode(page,'pause');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   }
   assert(await page.evaluate(()=>{
       init();step(['a']);step([]);step(['right']);
       const lit=new Set();
       for(let tick=0;tick<65;tick++){step([]);
         for(let i=0;i<12;i++){
           const color=rails[i].style.getPropertyValue('--ink');
           if(color!==state[REAR_NAMES[i]])return false;
           if(color==='#ff1010')lit.add(i);
         }
       }
       return document.querySelectorAll('.keylights i').length===32 && lit.size===12;
     }));
     await page.close();
  }
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);console.log('All gardens, keyboard, touch swipe, D-pad, pause and offline play passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1;});

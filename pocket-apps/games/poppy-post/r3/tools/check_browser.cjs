/* Run with PLAYWRIGHT_PATH and CHROME_PATH pointing at the local test runtime. */
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '..');
const url = pathToFileURL(path.join(root, 'dist', 'LAB-Pocket-Poppy-Post-r3.html')).href;
const solutions = JSON.parse(fs.readFileSync(path.join(root, 'cache', 'solutions.json')));
async function waitMode(page, mode) {
  await page.waitForFunction(m => state.mode === m, mode, { timeout: 3500 });
}
async function key(page, name) {
  await page.keyboard.press(name);
}
async function tapAt(page, x, y) {
  const box = await page.locator('canvas').boundingBox();
  await page.touchscreen.tap(box.x + box.width * x / 720, box.y + box.height * y / 720);
}
(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROME_PATH, headless: true, args:['--no-sandbox']});
  try {
    const errors = [], remote = [];
    for (const touch of [false, true]) {
      const page = await browser.newPage({ viewport: touch ? {width:390,height:844} : {width:940,height:810},hasTouch:touch,isMobile:touch});
      page.on('pageerror', err => errors.push(err.message));
      page.on('request', req => { if (/^https?:/.test(req.url())) remote.push(req.url()); });
      await page.goto(url);
      await page.waitForFunction(() => ready, null, {timeout:7000});
      if (touch) {
        await tapAt(page,360,642); await waitMode(page,'guide');
        await tapAt(page,360,645); await waitMode(page,'play');
        const neighbor = await page.evaluate(() => XY[0][state.at+1]);
        await tapAt(page,...neighbor);
        await page.waitForFunction(() => state.letters === 1 && state.flight === 0);
        await page.getByRole('button',{name:'Undo',exact:true}).tap();
        await page.waitForFunction(() => state.moves === 0);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
      } else {
        await key(page,'Enter'); await waitMode(page,'guide');
        await key(page,'z'); await waitMode(page,'play');
        await key(page,'ArrowRight');
        await page.waitForFunction(() => state.letters === 1 && state.flight === 0);
        await key(page,'x'); await page.waitForFunction(() => state.moves === 0);
        await key(page,'Escape'); await waitMode(page,'pause');
        await page.getByRole('button',{name:'Restart route'}).click(); await waitMode(page,'play');
        const final = await page.evaluate(allRoutes => {
          for (const route of allRoutes) {
            for (const action of route) {
              step([action]); for (let i=0;i<8;i++) step([]);
            }
            if (state.mode !== 'delivered' || state.moves !== route.length) throw Error('Undelivered route '+state.route);
            step(['a']);
          }
          return [state.mode,state.score,state.perfect];
        },solutions);
        assert.deepEqual(final,['finished',17,6]);
      }
      assert(await page.evaluate(()=>{
       init();step(['a']);step([]);step(['a']);step([]);step(['right']);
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
    assert.deepEqual(errors,[]); assert.deepEqual(remote,[]);
    console.log('Six routes, desktop controls, real touchscreen events and offline assets verified.');
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e);process.exitCode=1; });

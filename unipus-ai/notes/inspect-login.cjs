const {chromium}=require('../live/node_modules/playwright');
const fs=require('node:fs');
const path=require('node:path');
(async()=>{
 const out=path.resolve(__dirname,'../live');
 const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 await page.goto('https://uai.unipus.cn/',{waitUntil:'networkidle',timeout:60000});
 const intro=page.getByText('立即体验',{exact:true});
 if(await intro.isVisible()) await intro.click();
 await page.getByText('登 录',{exact:true}).click({timeout:15000});
 await page.waitForTimeout(2500);
 await page.screenshot({path:path.join(out,'login-initial.png')});
 console.log('URL',page.url());
 console.log((await page.locator('body').innerText()).slice(0,10000));
 console.log('FRAMES',page.frames().map(f=>f.url()));
 await browser.close();
})().catch(e=>{console.error(e);process.exitCode=1});

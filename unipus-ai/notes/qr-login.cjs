const {chromium}=require('../live/node_modules/playwright');
const fs=require('node:fs');
const path=require('node:path');
(async()=>{
 const out=path.resolve(__dirname,'../live');
 const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
 const context=await browser.newContext({viewport:{width:1440,height:1000}});
 const page=await context.newPage();
 await page.goto('https://uai.unipus.cn/portal/sso/login',{waitUntil:'networkidle',timeout:60000});
 await page.mouse.click(1275,338);
 await page.waitForTimeout(1800);
 console.log((await page.locator('body').innerText()).slice(0,1800));
 await page.screenshot({path:path.join(out,'qr-login-page.png')});
 await page.screenshot({path:path.join(out,'qr-login.png'),clip:{x:890,y:175,width:450,height:650}});
 console.log('QR_READY');
 let checks=0;
 const timer=setInterval(async()=>{
  try{
   if(!page.url().includes('/sso/login')){
    clearInterval(timer);
    await context.storageState({path:path.join(out,'session-state.json')});
    fs.chmodSync(path.join(out,'session-state.json'),0o600);
    console.log('LOGIN_SUCCESS',page.url());
    await page.screenshot({path:path.join(out,'authenticated-page.png')});
    await browser.close();
   }else if(++checks>=120){clearInterval(timer);console.log('LOGIN_WAIT_ENDED');await browser.close();}
  }catch(e){clearInterval(timer);console.error(e.message);await browser.close();process.exitCode=1;}
 },5000);
})().catch(e=>{console.error(e);process.exitCode=1});

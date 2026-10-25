import {chromium} from 'playwright-core';
import fs from 'node:fs/promises';
const cache='/home/skysight/.cache/ms-playwright';
const version=(await fs.readdir(cache)).find(x=>x.startsWith('chromium_headless_shell-'));
await fs.mkdir('private',{recursive:true,mode:0o700});
await fs.chmod('private',0o700);
await fs.mkdir('artifacts',{recursive:true});
const browser=await chromium.launch({executablePath:`${cache}/${version}/chrome-headless-shell-linux64/chrome-headless-shell`,headless:true,args:['--no-sandbox']});
const context=await browser.newContext({viewport:{width:1360,height:1000}});
const page=await context.newPage();
page.on('response',async response=>{
 if(!response.url().includes('/logonByQRCode/poll.do'))return;
 try{const data=await response.json();const result=data.result;console.log('QR_POLL',JSON.stringify({code:data.code,result:typeof result==='object'&&result!==null?Object.fromEntries(Object.entries(result).filter(([k,v])=>/status|state|expire/i.test(k)&&['number','boolean'].includes(typeof v))):typeof result==='number'?result:undefined}));}catch{}
});
try {
 await page.goto('https://www.icourse163.org/',{waitUntil:'domcontentloaded',timeout:60000});
 await page.getByText('登录 | 注册',{exact:true}).click({timeout:20000});
 await page.getByText('手机扫码，安全登录',{exact:false}).click({timeout:20000});
 await page.waitForTimeout(2200);
 await page.locator('img.ux-login-set-scan-code_img_qrcode').screenshot({path:'artifacts/mooc-qr-fresh.png'});
 console.log('QR_READY artifacts/mooc-qr-fresh.png');
 const deadline=Date.now()+15*60*1000;
 while(Date.now()<deadline){
  const cookies=await context.cookies('https://www.icourse163.org/');
  if(cookies.some(c=>c.name==='STUDY_INFO')){
   await context.storageState({path:'private/session.json'});
   await fs.chmod('private/session.json',0o600);
   console.log('LOGIN_OK session saved locally; no credentials printed');
   break;
  }
  await page.waitForTimeout(2000);
 }
 const state=await fs.stat('private/session.json').catch(()=>null);
 if(!state){console.log('LOGIN_TIMEOUT rerun for a fresh QR');process.exitCode=2;}
}finally{await browser.close();}

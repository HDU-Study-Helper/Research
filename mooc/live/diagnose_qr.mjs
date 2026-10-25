import {chromium} from 'playwright-core';
import fs from 'node:fs/promises';
const cache='/home/skysight/.cache/ms-playwright';
const version=(await fs.readdir(cache)).find(x=>x.startsWith('chromium_headless_shell-'));
const browser=await chromium.launch({executablePath:`${cache}/${version}/chrome-headless-shell-linux64/chrome-headless-shell`,headless:true,args:['--no-sandbox']});
const context=await browser.newContext({viewport:{width:1360,height:1000}});
const page=await context.newPage();
const events=[];
page.on('response',async r=>{
 const u=new URL(r.url());
 if(!/qr|scan|login/i.test(u.pathname))return;
 const e={path:u.origin+u.pathname,status:r.status(),serverDate:r.headers()['date']};
 if(/json/.test(r.headers()['content-type']||''))try{const j=await r.json();e.keys=Object.keys(j);e.code=j.code;e.statusValue=typeof j.status==='string'||typeof j.status==='number'?j.status:undefined;e.message=j.message||j.msg;e.resultShape=j.result&&typeof j.result==='object'?Object.fromEntries(Object.entries(j.result).map(([k,v])=>[k,typeof v==='number'||typeof v==='boolean'?v:typeof v])):typeof j.result;e.cache={age:r.headers()['age'],cacheControl:r.headers()['cache-control'],via:!!r.headers()['via']};e.localTime=new Date().toISOString();}catch{}
 events.push(e);console.log(JSON.stringify(e));
});
try{
 await page.goto('https://www.icourse163.org/',{waitUntil:'domcontentloaded',timeout:60000});
 await page.getByText('登录 | 注册',{exact:true}).click();
 await page.getByText('手机扫码，安全登录',{exact:false}).click();
 await page.waitForTimeout(1500);
 console.log('visible QR elements',await page.locator('img,canvas').evaluateAll(es=>es.filter(e=>{const r=e.getBoundingClientRect();return r.width>100&&r.width<250&&r.height>100&&r.top>100&&r.top<700}).map(e=>({tag:e.tagName,cls:e.className,w:e.width,h:e.height,src:e.tagName==='IMG'?e.getAttribute('src')?.split('?')[0]?.slice(0,120):undefined}))));
 await page.waitForTimeout(12000);
 console.log('dialog tail', (await page.locator('body').innerText()).slice(-650));
 await fs.writeFile('artifacts/qr-diagnostics.json',JSON.stringify(events,null,2));
}finally{await browser.close();}

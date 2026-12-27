const {chromium}=require('playwright'), assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,headless:true,args:['--disable-background-networking']});
 try{
 const p=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});
 const errors=[],posted=[],external=[];
 p.on('pageerror',e=>errors.push(String(e)));
 let aps=[{},{ssid:'Maker Studio',rssi:-68,lock:1},{ssid:'书房 Wi-Fi',rssi:-40,lock:1},{ssid:'Guest',rssi:-85,lock:0},{ssid:'Home_2.4G',rssi:-58,lock:1},{ssid:'Maker Studio',rssi:-70,lock:1}],bad=false,reject=false;
 await p.route('**/*',async r=>{
   let req=r.request(),u=new URL(req.url());
   if(u.hostname!=='device.test'){external.push(u.hostname);return r.abort()}
   if(u.pathname==='/config.json')return bad?r.fulfill({status:503,body:'offline'}):r.fulfill({json:{aps,name:'demo-3a6c'}});
   if(u.pathname==='/wifisave'){
    posted.push([req.method(),u.search,Object.fromEntries(new URLSearchParams(req.postData())),req.headers()['x-setup']]);
    if(reject==='offline')return r.abort('connectionreset');
    if(reject==='missing')return r.fulfill({status:400,body:'Invalid request'});
    if(reject==='portal')return r.fulfill({status:200,body:'<html>Portal</html>'});
    return r.fulfill({status:reject?400:200,body:reject?'Invalid settings':'Saved. Connecting...'});
   }
   return r.fulfill({path:path.join(__dirname,process.env.PORTAL_HTML || 'local/portal.html'),contentType:'text/html; charset=utf-8'});
 });
 const shot=name=>p.screenshot({path:path.join(__dirname,name+'.png'),fullPage:true});
 const visible=s=>p.locator(s).first().waitFor({state:'visible',timeout:3000});
 const open=()=>p.goto('http://device.test/generate_204');
 await open(); await visible('#nets button');assert.equal(await p.locator('#nets button').count(),4);assert(await p.isDisabled('#connect'));
 assert.equal(await p.textContent('#nets button:first-child span'),'书房 Wi-Fi');
 await p.locator('#nets button').first().click();await p.fill('#psk','abc12345'); await p.locator('#psk').blur();
 if(process.env.PORTAL_HTML)assert.match(await p.textContent('#hotspot'),/-3A6C$/);
 await shot('WiFi');
 await p.screenshot({path:path.join(__dirname,'Preview.png'),scale:'css',fullPage:true});
 await p.click('#eye');assert.equal(await p.getAttribute('#psk','type'),'text');
 await p.click('#refresh');await p.locator('#refresh:enabled').waitFor();assert.equal(await p.inputValue('#psk'),'abc12345');
 await p.fill('#psk','short');await p.click('#connect');assert.equal(posted.length,0);assert(await p.textContent('#error'));
 await p.fill('#psk','word+&=/ ?%');await p.click('#connect');await visible('#done');
 assert.deepEqual(posted.pop(),['POST','',{ssid:'书房 Wi-Fi',psk:'word+&=/ ?%'},'1']);assert.equal(await p.inputValue('#psk'),'');await shot('Saved');
 await p.click('#again');await p.getByText('Guest',{exact:true}).click();assert(await p.isHidden('#password'));await p.click('#connect');await visible('#done');assert.equal(posted.pop()[2].psk,'');
 aps=[];await open();await p.getByText(/暂未发现/).waitFor({timeout:3000});await p.click('#manual');await p.fill('#ssid','过长的无线网络名称测试超长版');await p.click('#connect');assert.match(await p.textContent('#error'),/32/);
 await p.fill('#ssid','  隐藏 & + "  ');reject=true;await p.click('#connect');await visible('#error');assert(await p.isEnabled('#connect'));assert.equal(posted.pop()[2].ssid,'  隐藏 & + "  ');
 assert.match(await p.textContent('#error'),/格式/);
 for (const [caseName,pattern] of [['missing',/完整的配网信息/],['portal',/HTTP 200/],['offline',/连接中断/]]){
  reject=caseName;await p.click('#connect');await p.locator('#error').filter({hasText:pattern}).waitFor({timeout:3000});
  assert(await p.isHidden('#done'));assert(await p.isEnabled('#connect'));assert.equal(posted.pop()[1],'');
 }
 reject=false;await p.click('#connect');await visible('#done');bad=true;await open();await p.getByText(/读取失败/).waitFor({timeout:3000});assert(await p.isEnabled('#manual'));
 bad=false;aps=[{},{ssid:'<img src=bad>',lock:0,rssi:-39},{ssid:'12345678901234567890123456789012',lock:1,rssi:-43}];await open();await visible('#nets button');assert.equal(await p.locator('img').count(),0);
 for(let width of [320,360,375,412,768]){
  await p.setViewportSize({width,height:width<370?632:820});assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }
 assert.deepEqual(errors,[]);assert.deepEqual(external,[]);console.log('PASS: selection, sorting, duplicates, open/hidden/long/special SSIDs, validation, POST, retry, offline, responsive widths');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});


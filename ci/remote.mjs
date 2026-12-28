import {chromium} from 'playwright-core';
import {execFileSync,spawnSync} from 'node:child_process';
import {createServer} from 'node:tls';
import {connect} from 'node:net';
import {mkdtempSync,readFileSync,mkdirSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const root=mkdtempSync(join(tmpdir(),'br-'));
const chrome={executablePath:process.env.CHROME_PATH||(process.platform==='win32'?'C:/Program Files/Google/Chrome/Application/chrome.exe':'/usr/bin/google-chrome-stable'),args:['--disable-dev-shm-usage','--no-sandbox']};
const python=process.env.TEST_PYTHON||'python';
const origin='https://127.0.0.1:18443';
const cert=join(root,'cert.pem'),key=join(root,'key.pem');
execFileSync('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-keyout',key,'-out',cert],{stdio:'ignore'});
const proxy=createServer({cert:readFileSync(cert),key:readFileSync(key)},s=>{
 const p=connect(16080,'127.0.0.1');s.on('error',()=>p.destroy());p.on('error',()=>s.destroy());s.pipe(p).pipe(s);
}).listen(18443,'127.0.0.1');
const browser=await chromium.launch(chrome), owner=await browser.newContext({ignoreHTTPSErrors:true});
const sessions=[];
try {
 const managed=process.env.TEST_MANAGED_CHROME==='1';
 for(const port of managed?[9222,9223]:[19222,19223]) {
  const context=managed?(await chromium.connectOverCDP(`http://127.0.0.1:${port}`)).contexts()[0]:await chromium.launchPersistentContext(join(root,'chrome'+port),{...chrome,args:[...chrome.args,`--remote-debugging-port=${port}`]});
  const url=`http://127.0.0.1:${port}`;
  const home=join(root,'home'+port);mkdirSync(home);
  const env={...process.env,BH_HOME:home,BH_RUNTIME_DIR_SHARED:'1',BH_TMP_DIR_SHARED:'1',BH_RUNTIME_DIR:home,BH_TMP_DIR:home,BU_CDP_URL:url,BU_NAME:'test'+port,BH_PERSIST_TARGETS:'1',BH_VERIFIED_WS:(await (await fetch(url+'/json/version')).json()).webSocketDebuggerUrl};
  function run(input) {
   if(input.includes('resume_tab'))env.BU_NAME='resume'+port;
   const result=spawnSync(python,['-m','browsered.run'],{env,input,encoding:'utf8',timeout:30000});
   if(result.status!==0) throw Error(result.stderr||String(result.error));
   return result.stdout.trim().split('\n').at(-1);
  }
  env.BH_REMOTE_ACCESS='{}';
  assert.equal(run(`try: remote_handoff()
except RuntimeError as e: print('disabled' in str(e))`),'True');
  env.BH_REMOTE_ACCESS=JSON.stringify({public_url:origin,port:16080});
  const share=JSON.parse(run(`import json
js("document.body.innerHTML='<input style=position:fixed;inset:0;width:100%;height:100%>'")
print(json.dumps(remote_handoff()))`));
  if(share.error)throw Error(share.error);
  const win=await owner.newPage();win.setDefaultTimeout(7500);
  const session={context,win,run,share,port,env};sessions.push(session);
  win.on('websocket',ws=>ws.on('close',()=>session.closed=true));
  assert.equal((await win.goto(share.url)).status(),200);
  assert.equal((await owner.request.get(share.url+'/')).status(),403);
  const wrong=share.otp==='000000'?'111111':'000000';
  assert.equal((await owner.request.post(share.url,{headers:{Origin:origin},form:{otp:wrong}})).status(),401);
  await win.fill('input',share.otp);await win.press('input','Enter');
  await win.waitForFunction(()=>document.querySelector('#screen')?.naturalWidth>0);
  assert.equal((await owner.request.get(share.url)).status(),410);
  console.log(port,'disabled, OTP, replay, stream PASS');
 }
 for(const {win,port,run,share} of sessions){
  await win.bringToFront();
  await win.locator('#screen').click();await win.keyboard.type('Test'+port,{delay:50});
  await Promise.any(sessions.find(s=>s.port===port).context.pages().map(p=>p.waitForFunction(
    expected=>document.querySelector('input')?.value===expected,'Test'+port,{timeout:4000})));
  const value=run(`print(revoke_remote('${share.handoff_id}'))
resume_tab('${share.handoff_id}')
print(js("document.querySelector('input').value"))`);
  assert.equal(value,'Test'+port);await new Promise(r=>setTimeout(r,350));
  assert.ok(sessions.find(s=>s.port===port).closed);
  if(port===sessions[0].port)assert.equal(sessions[1].closed,undefined);
  console.log(port,'click, input, revoke, socket closed, resume PASS');
 }
} finally {
 for(const s of sessions){
  if(!s.closed)try{s.run(`print(revoke_remote('${s.share.handoff_id}'))`)}catch{}
  for(const name of ['test','resume'])spawnSync(python,['-m','browsered.run','--reload'],{env:{...s.env,BU_NAME:name+s.port},timeout:6000});
  if(process.env.TEST_MANAGED_CHROME!=='1')await s.context.close();
  else await s.context.browser().close();
 }
 await browser.close();proxy.close();try{rmSync(root,{recursive:true,force:true,maxRetries:5})}catch(e){console.warn('cleanup',e.code)}
}

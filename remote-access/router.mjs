// One loopback listener per OS account and port. No public registration API.
import {createServer as httpServer,request} from 'node:http';
import {spawn} from 'node:child_process';
import {readFileSync,writeFileSync,rmSync,existsSync,readdirSync,mkdirSync,renameSync} from 'node:fs';
import {join} from 'node:path';
import {homedir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {setTimeout as delay} from 'node:timers/promises';
import {randomBytes} from 'node:crypto';
import {connect} from 'node:net';
const self=fileURLToPath(import.meta.url);
const root=port=>join(homedir(),'.browsered-routes',String(port));
const host='127.0.0.1';

export async function register(cfg,port) {
  const dir=root(cfg.port), name=cfg.path.split('/').pop();
  mkdirSync(dir,{recursive:true,mode:0o700});
  const file=join(dir,name), nonce=randomBytes(24).toString('hex');
  const remove=()=>{rmSync(file,{force:true});rmSync(file+'.ack',{force:true})};
  process.on('exit',remove);
  writeFileSync(file+'.tmp',JSON.stringify({port,nonce,pid:process.pid,until:cfg.until}),{flag:'wx',mode:0o600});
  renameSync(file+'.tmp',file);
  for(let i=0;i<80;i++) {
    if(existsSync(file+'.ack') && readFileSync(file+'.ack','utf8')===nonce) return;
    if(i===2 || i===30) spawn(process.execPath,[self,String(cfg.port)],{stdio:'ignore',detached:true,windowsHide:true}).unref();
    await delay(50);
  }
  throw Error('Cannot register viewer listener');
}

function serve(port) {
  const dir=root(port), routes=new Map();
  function scan() {
    routes.clear();
    for(const id of readdirSync(dir)) {
      if(!/^[\w-]{43}$/.test(id)) continue;
      const file=join(dir,id);
      try {
        const route=JSON.parse(readFileSync(file,'utf8'));
        let live=route.until>Date.now();
        try {process.kill(route.pid,0)} catch {live=false}
        if(!live) {rmSync(file,{force:true});rmSync(file+'.ack',{force:true});continue}
        routes.set(id,route.port);
        if(!existsSync(file+'.ack')) writeFileSync(file+'.ack',route.nonce,{mode:0o600});
      } catch { /* worker just stopped */ }
    }
    if(!routes.size) process.exit(0);
  }
  // Forward a single HTTP transaction per connection. Never reuse a connection
  // across paths; upgrade traffic remains pinned to the selected gate.
  const server=httpServer();
  function forward(req,socket,head) {
    const id=/^\/access\/([\w-]{43})(?:\/|$)/.exec(req.url)?.[1];
    const dest=routes.get(id);
    if(!dest) return socket.end('HTTP/1.1 404 Not Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n');
    const peer=connect(dest,host);
    peer.on('error',()=>socket.destroy());socket.on('error',()=>peer.destroy());
    socket.on('close',()=>peer.destroy());peer.on('close',()=>socket.destroy());
    const headers=['host','origin','cookie','sec-websocket-key','sec-websocket-version','sec-websocket-extensions'];
    peer.write(`GET ${req.url} HTTP/1.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n`);
    for(const key of headers) if(req.headers[key]) peer.write(`${key}: ${req.headers[key]}\r\n`);
    peer.write('\r\n');peer.write(head);socket.pipe(peer).pipe(socket);
  }
  server.on('upgrade',forward);
  server.on('request',(req,res)=>{
    const id=/^\/access\/([\w-]{43})(?:\/|$)/.exec(req.url)?.[1];
    const dest=routes.get(id);
    if(!dest){res.writeHead(404);res.end();return}
    const headers={};
    for(const key of ['host','cookie','origin','content-type']) if(req.headers[key]) headers[key]=req.headers[key];
    const peer=request({host,port:dest,path:req.url,method:req.method,headers,agent:false},reply=>{
      res.writeHead(reply.statusCode,reply.headers);reply.pipe(res);
    });
    peer.on('error',()=>res.destroy());res.on('close',()=>peer.destroy());req.pipe(peer);
  });
  server.on('error',()=>process.exit(1));
  server.listen(port,host,()=>{scan();setInterval(scan,100)});
}
if(process.argv[1]===self) serve(Number(process.argv[2]));

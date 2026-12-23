import {spawn} from 'node:child_process'; import fs from 'node:fs';
export async function launch(exe,args,dir){fs.mkdirSync(dir,{recursive:true});try{fs.unlinkSync(dir+'/DevToolsActivePort')}catch{}
 const p=spawn(exe,['--user-data-dir='+dir,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check',...args],{stdio:'ignore'});
 let port;for(let i=0;i<150&&!port;i++){await new Promise(r=>setTimeout(r,100));try{port=fs.readFileSync(dir+'/DevToolsActivePort','utf8').split('\n')[0]}catch{}}
 let t;for(let i=0;i<50&&!t;i++){try{t=(await(await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x=>x.type==='page')}catch{};if(!t)await new Promise(r=>setTimeout(r,100))}
 const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0;const m=new Map(),h=[];
 ws.onmessage=e=>{const d=JSON.parse(e.data);if(d.id){const q=m.get(d.id);m.delete(d.id);d.error?q[1](new Error(JSON.stringify(d.error))):q[0](d.result)}else h.forEach(f=>f(d))};
 const send=(method,params={})=>new Promise((a,b)=>{m.set(++id,[a,b]);ws.send(JSON.stringify({id,method,params}))});
 const ev=async x=>{const r=await send('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value};
 return {send,ev,on:f=>h.push(f),close:async()=>{try{await Promise.race([send('Browser.close'),new Promise(r=>setTimeout(r,1200))])}catch{};p.kill()}}}

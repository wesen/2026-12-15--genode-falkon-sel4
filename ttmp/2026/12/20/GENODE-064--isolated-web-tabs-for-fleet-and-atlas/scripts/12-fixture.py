#!/usr/bin/env python3
"""Two loopback origins exposed to the disposable guest through QEMU user networking."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import re

# No external assets, account data, service APIs or secrets.
PAGE="""<!doctype html><meta charset=utf-8><title>Private tab checks</title>
<style>
body{font:16px sans-serif;color:#264a42;background:#f5f6f0;margin:52px}
small{letter-spacing:.17em;color:#667a72}h1{font-size:34px;font-weight:400}
section{display:grid;grid-template-columns:1fr 1fr;gap:12px}
p{display:flex;justify-content:space-between;background:white;padding:22px;margin:0}
b{color:#237154}b.bad{color:#b0473c}
#size{margin-top:24px;display:block;font-variant-numeric:tabular-nums}
/* Two 320px cards, a 12px gap and both 52px page margins. */
@media(width < 756px){section{grid-template-columns:1fr}body{margin:24px}p{padding:12px}h1{font-size:24px}}
</style>
<small>SCULPT / CONTENT</small>
<h1 id=heading>Private tab</h1><section id=results></section><small id=size></small>
<script>
(async()=>{
 const mode=location.pathname.slice(1)
 const seed=mode==='seed'
 const want=mode!=='empty'
 document.querySelector('#heading').textContent={seed:'Set and read',read:'Same tab · read again',empty:'Fresh tab · no data'}[mode]
 const fields={}
 const check=async(key,what,fn)=>{
   let pass=false
   try{pass=!!await fn()}catch{}
   fields[key]=pass
   const p=document.createElement('p')
   p.textContent=what
   const b=document.createElement('b')
   b.textContent=pass?'Pass':'Fail'
   if(!pass)b.className='bad'
   p.append(b);document.querySelector('#results').append(p)
 }
 await check('isolated','No desktop binding',()=>!('genode' in window))
 await check('js_cookie','Script cookie',()=>{
   if(seed)document.cookie='tab_marker=yes; Path=/; SameSite=Lax'
   return document.cookie.includes('tab_marker=yes')===want&&!document.cookie.includes('server_marker')
 })
 await check('http_cookie','HTTP-only cookie',async()=>await (await fetch('/check')).text()===(want?'present':'absent'))
 for(const [key,name] of [['localStorage','Local storage'],['sessionStorage','Session storage']]){
    await check(key,name,()=>{
      const storage=window[key]
      if(seed)storage.setItem('marker','yes')
      return storage.getItem('marker')===(want?'yes':null)
    })
 }
 await check('idb','IndexedDB',()=>new Promise((resolve,reject)=>{
   const open=indexedDB.open('sculpt-probe',1)
   open.onerror=reject
   open.onupgradeneeded=()=>open.result.createObjectStore('objects')
   open.onsuccess=()=>{
     const db=open.result
     const tx=db.transaction('objects',seed?'readwrite':'readonly')
     const objects=tx.objectStore('objects')
     if(seed)objects.put('yes','marker')
     const get=objects.get('marker')
     tx.oncomplete=()=>{db.close();resolve(get.result===(want?'yes':undefined))}
     tx.onabort=reject
   }
 }))
 const other=location.protocol+'//'+location.hostname+':@OTHER@/'
 await check('allow','CORS · allow',async()=>await (await fetch(other+'allow')).text()==='readable')
 await check('deny','CORS · deny',async()=>{
    try{await (await fetch(other+'deny')).text();return false}catch(e){return e instanceof TypeError}
 })
 const reportSize=()=>{
   const columns=getComputedStyle(document.querySelector('#results')).gridTemplateColumns.split(' ').length
   document.querySelector('#size').textContent=innerWidth+' × '+innerHeight+'  /  '+columns+' COLUMN'+(columns>1?'S':'')
   fetch('/viewport/'+[mode,innerWidth,innerHeight,columns].join('/'))
 }
 addEventListener('resize',reportSize)
 reportSize()
 await fetch('/result/'+mode,{method:'POST',body:JSON.stringify(fields)})
})()
</script>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,body,kind='text/plain',headers=()):
        data=body.encode()
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        for k,v in headers:self.send_header(k,v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.server is first and self.path in ('/seed','/read','/empty'):
            headers=[('Set-Cookie','server_marker=yes; HttpOnly; SameSite=Lax; Path=/')] if self.path=='/seed' else []
            print('page',self.path,flush=True)
            return self.reply(PAGE.replace('@OTHER@',str(second.server_port)),'text/html',headers)
        if self.server is first and re.fullmatch(r'/viewport/(seed|read|empty)/[0-9]+/[0-9]+/[12]',self.path):
            print(self.path,flush=True)
            return self.reply('done')
        if self.server is first and self.path=='/check':
            return self.reply('present' if 'server_marker=yes' in self.headers.get('Cookie','') else 'absent')
        if self.server is second and self.path in ('/allow','/deny'):
            print('cross-origin',self.path,flush=True)
            return self.reply('readable',headers=[('Access-Control-Allow-Origin','*')] if self.path=='/allow' else [])
        self.send_error(404)

    def do_POST(self):
        if self.server is not first or not re.fullmatch('/result/(seed|read|empty)',self.path):
            return self.send_error(404)
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<=len(PAGE):return self.send_error(400)
        data=json.loads(self.rfile.read(n))
        if set(data)!={'isolated','js_cookie','http_cookie','localStorage','sessionStorage','idb','allow','deny'} or any(type(v)!=bool for v in data.values()):
            return self.send_error(400)
        print(self.path,json.dumps(data,sort_keys=True),flush=True)
        return self.reply('done')

if __name__=='__main__':
    first=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    second=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    print('ports',first.server_port,second.server_port,flush=True)
    threading.Thread(target=second.serve_forever,daemon=True).start()
    first.serve_forever()

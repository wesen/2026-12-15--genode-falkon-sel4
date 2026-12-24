import {createRequire} from 'node:module'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const {chromium}=createRequire(resolve('repos/gems/experiments/desktop_shell/ui/package.json'))('playwright-core')
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true})
try{
 const one=await browser.newPage()
 const two=await browser.newPage()
 const visit=async(p,path)=>{
   const sent=p.waitForRequest(req=>req.url().includes('/result/'+path))
   await p.goto('http://127.0.0.1:'+process.argv[2]+'/'+path)
   const values=JSON.parse((await sent).postData())
   assert.equal(Object.keys(values).length,8)
   assert.ok(Object.values(values).every(Boolean),JSON.stringify(values))
   console.log('PASS',path)
 }
 await visit(one,'seed')
 await visit(two,'empty')
 await visit(one,'read')
 // Same dimensions as the desktop control, its smallest tile and the full tile.
 for(const [width,height,columns] of [[960,640,2],[633,497,1],[1910,1023,2]]){
   const path='/viewport/read/'+[width,height,columns].join('/')
   const sent=one.waitForRequest(r=>new URL(r.url()).pathname===path)
   await one.setViewportSize({width,height})
   await sent
   console.log('PASS page reports',path)
 }
}finally{await browser.close()}

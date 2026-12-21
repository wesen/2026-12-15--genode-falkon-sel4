// Ordinary anonymous host control. Keep path, body and response headers out of diagnostics.
import {createRequire} from 'node:module'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {mkdirSync} from 'node:fs'
const out=fileURLToPath(new URL('../sources/local/host-sites/',import.meta.url))
mkdirSync(out,{recursive:true})
const {chromium}=createRequire(resolve('repos/gems/experiments/desktop_shell/ui/package.json'))('playwright-core')
const stock=process.argv.includes('--stock')
const browser=stock?await chromium.connectOverCDP('http://127.0.0.1:'+Number(process.argv[3])):
    await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true})
try{
 console.log('Host control',browser.version())
 for(const site of (process.argv.includes('--text-only')?['nytimes']:['nytimes','amazon','youtube'])){
  const p=await browser.newPage({viewport:{width:960,height:640}})
  const counts={errors:0,failed:0,documents:0,scripts:0}
  p.on('pageerror',()=>counts.errors++)
  p.on('requestfailed',()=>counts.failed++)
  p.on('response',r=>{
    if(r.request().resourceType()==='document')counts.documents++
    if(r.request().resourceType()==='script')counts.scripts++
    if(r.request().isNavigationRequest()&&r.frame()===p.mainFrame())
      console.log('main',site,new URL(r.url()).origin,r.status())
  })
  try{
    await p.goto('https://www.'+site+'.com/',{waitUntil:'commit'})
    // Use the first control screenshot interval from 08-control.sh.
    await p.waitForTimeout(24000)
    const result=await p.evaluate(()=>({
      text:document.body.innerText.length,
      search:!!document.querySelector('input[type=search],input[name=k],input[name=search_query]'),
      links:document.links.length,images:[...document.images].filter(i=>i.naturalWidth>0).length,
      watchLinks:document.querySelectorAll('a[href*="/watch?"]').length
    }))
    console.log(site,JSON.stringify({...result,...counts}))
    if(site!=='nytimes')await p.screenshot({path:out+(stock?'stock-':'')+site+'.png'})
  }catch(e){console.log(site,e.message.split('\n')[0].slice(0,150))}
  await p.close()
 }
}finally{await browser.close()}

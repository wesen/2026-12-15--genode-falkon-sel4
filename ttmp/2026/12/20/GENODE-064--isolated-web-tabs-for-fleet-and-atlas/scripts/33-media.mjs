import {createRequire} from 'node:module'
import {resolve} from 'node:path'
const {chromium}=createRequire(resolve('repos/gems/experiments/desktop_shell/ui/package.json'))('playwright-core')
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true})
try{
 const p=await browser.newPage()
 await p.goto('http://127.0.0.1:'+process.argv[2]+'/')
 await p.waitForFunction(()=>document.querySelector('video').ended)
 console.log(await p.locator('#state').innerText())
}finally{await browser.close()}

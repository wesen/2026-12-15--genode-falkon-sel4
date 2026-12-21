import {createRequire} from 'node:module'
import assert from 'node:assert/strict'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const ui=resolve('repos/gems/experiments/desktop_shell/ui')
const {chromium}=createRequire(ui+'/package.json')('playwright-core')
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true})
try{
 for(const mode of ['','tiles/']){
  const page=await browser.newPage({viewport:{width:1920,height:1080}})
  const errors=[]
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
  await page.addInitScript(()=>{window.sent=[];window.genode={request:v=>sent.push(v),publish:v=>window.scene=v,log:console.log}})
  await page.goto(pathToFileURL(ui+'/'+mode+'dist/index.html').href)
  const send=(topic,object)=>page.evaluate(([topic,data])=>genode.onstate(topic,JSON.stringify(data)),[topic,object])
  const reply={apps:[{id:'web_a',title:'Web A',epoch:7,version:1,state:'ready',window:true,
    browser:{address:'https://www.example.com/',back:true,frame:true}}],pending:[],events:[],settings:{layout:[],apps:[],theme:'sage'}}
  await send('windows',{serial:1,windows:[{id:8,app:'fleet/web_a',w:960,h:640}]})
  await send('fleet',reply)
  // Use the shell's own geometry rather than assuming the default gap or bar size.
  if(mode){
    const panel=page.locator('article').filter({has:page.getByLabel('Web address')})
    const w=await panel.boundingBox()
    const body=await panel.locator('section').boundingBox()
    const width=Math.round(w.width-2),height=Math.round(w.y+w.height-body.y-1)
    const resizes=await page.evaluate(()=>sent.filter(line=>line.startsWith('request |')))
    assert.ok(resizes.some(line=>line.includes('id: 8 | width: '+width+' | height: '+height)),resizes.join(' / '))
    console.log('PASS resize Tiles',width,height)
  }else{
    const grip=await page.getByRole('button',{name:'Resize Web A'}).boundingBox()
    const body=await page.locator('article section').boundingBox()
    await page.mouse.move(grip.x+grip.width/2,grip.y+grip.height/2)
    await page.mouse.down()
    await page.mouse.move(body.x+633,body.y+497)
    await page.mouse.up()
    assert.match(await page.evaluate(()=>sent.at(-1)),/id: 8 \| width: 633 \| height: 497/)
    console.log('PASS resize Atlas',633,497)
  }
  const address=page.getByLabel('Web address')
  await address.click()
  assert.match(await page.evaluate(()=>scene),/focus: 0/)
  await address.fill('www.amazon.com')
  await send('catalog',{})
  await send('fleet',reply)
  assert.equal(await address.inputValue(),'www.amazon.com')
  await address.press('Enter')
  const last=()=>page.evaluate(()=>JSON.parse(sent.at(-1)))
  assert.deepEqual(await last(),{op:'desktop',action:'navigate',id:'web_a',epoch:7,url:'https://www.amazon.com'})
  assert.match(await page.evaluate(()=>scene),/focus: 8/)
  await send('fleet',reply)
  await page.getByRole('button',{name:'Back',exact:true}).click()
  assert.equal((await last()).action,'back')
  await send('fleet',reply)
  await page.getByRole('button',{name:'Close private tab'}).click()
  assert.equal((await last()).action,'stop')
  assert.equal(errors.length,0)
  console.log('PASS',mode||'atlas','focus, draft survives refresh, URL, back, close')
  await page.close()
 }
}finally{await browser.close()}

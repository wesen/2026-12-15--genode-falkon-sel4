// Trusted examples only. There is no listener, networked model or host workspace.
import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {resolve} from 'node:path'
import {createInterface} from 'node:readline'
import {base,read,fixture} from './manager.mjs'

const workspace = resolve(base,'workspace')
const relay = resolve(workspace,'studio/relay')
const slop = resolve(process.argv[3],'apps/relay')
const app = path => readFileSync(resolve(slop,path),'utf8')
const example = readFileSync(new URL('observatory.html',import.meta.url),'utf8')
const {chromium} = createRequire(resolve(workspace,'package.json'))('playwright-core')
const browser = await chromium.launch({executablePath:'/usr/bin/google-chrome'})
const provider = spawn(process.execPath,[resolve(relay,'host/agent.mjs'),'--fixture'],{stdio:['pipe','pipe','inherit']})
const lines = createInterface({input:provider.stdout})[Symbol.asyncIterator]()
const f = fixture()
const errors = []
let requests = 0, maxBytes = 0
try {
  const page = await browser.newPage({viewport:{width:850,height:570}})
  page.on('pageerror',e=>errors.push(e.message))
  await page.exposeFunction('relayCall',async (channel,r)=>{
    if (channel === 'agent') {
      provider.stdin.write(JSON.stringify(r)+'\n')
      return JSON.parse((await lines.next()).value)
    }
    assert.equal(channel,'compute')
    requests++
    maxBytes = Math.max(maxBytes,Buffer.byteLength(JSON.stringify({op:'relay',target:channel,payload:r})))
    const value = await f.send(r)
    if (r.op === 'start' && r.kind === 'task') f.runTask()
    return value
  })
  const head = app('index.html').split('<!-- classic')[0].replace('<link rel="stylesheet" href="style.css">','')
  await page.setContent(head + '<script type="application/json" id="relay-viewer"></script></body></html>')
  await page.addStyleTag({content:app('style.css')})
  for (const [,src] of app('index.html').matchAll(/<script src="(js\/[^"]+)"/g)) {
    if (src === 'js/boot.js') break
    await page.addScriptTag({path:resolve(slop,src)})
    if (src === 'js/core.js') await page.addScriptTag({content:'const STARTERS=RelayCore.STARTERS'})
  }
  const files = await page.evaluate(()=>VIEWER_FILES)
  await page.evaluate(data=>{document.querySelector('#relay-viewer').textContent = JSON.stringify(data)},files.map(app))
  await page.addScriptTag({path:resolve(slop,'vendor/jspdf.umd.min.js')})
  for (const name of ['agent.js','compute.js']) await page.addScriptTag({path:resolve(relay,name)})
  assert.deepEqual(errors,[])
  const versions = await page.evaluate(async code => {
    window.downloads = new Map()
    window.claude = {use:name=>name === 'downloads' ? relayDownloads : null}
    window.relayStore = {files:{async write(path,text){ downloads.set(path,text); return 1 }}}
    await initAgent(relayAgent)
    const c = mkChat('Energy')
    window.run = new Run(c,{id:'m1',branches:[[]],bi:0})
    window.ctx = {signal:run.ctl.signal,callId:'fixture'}
    await TOOLS.create_artifact(run,{title:'Observatory',code},ctx)
    const id = run.parts[0].aid
    const next = code.replace('06:00','09:00')
    await TOOLS.update_artifact(run,{id,code:next},ctx)
    const first = await TOOLS.read_artifact(run,{id,version:1})
    const second = await TOOLS.read_artifact(run,{id})
    const view = VIEWS.artifact({ref:id})
    document.querySelector('#dock').replaceChildren(view.el)
    window.artifactId = id
    return [first.output.includes('06:00'),second.output.includes('09:00'),S.objs.get(id).versions.length]
  },example)
  assert.deepEqual(versions,[true,true,2])
  assert.equal(await page.locator('iframe').count(),0)
  await page.getByText('Diff',{exact:true}).click()
  assert.match(await page.locator('.artsc').innerText(),/1 lines added/)
  await page.getByText('Preview',{exact:true}).click()
  const previews = []
  for (const [version,initial] of [['v1','06:00'],['v2','09:00']]) {
    await page.getByText(version,{exact:true}).click()
    await page.getByText('Open in Atlas').click()
    await page.getByText(/Preview requested/).waitFor()
    const child = f.fleet.running.get('relay_preview')
    const preview = await browser.newPage({viewport:{width:700,height:460}})
    await preview.exposeFunction('getPreview',async message=>{
      const {op,target,payload} = JSON.parse(message)
      assert.equal(op,'relay')
      assert.equal(target,'compute')
      return f.fleet.handle({op:'compute',epoch:child.epoch,data:payload},3)
    })
    await preview.evaluate(()=>{
      window.genode = {async request(s){ genode.onstate('state',JSON.stringify(await getPreview(s))) }}
    })
    await preview.setContent(read('workspace/studio/relay/preview.html'))
    const next = preview.getByText('Next hour',{exact:false})
    await next.waitFor()
    assert.equal(await preview.evaluate(()=>typeof genode),'undefined')
    assert.equal(await preview.locator('#hour').innerText(),initial)
    await next.click()
    previews.push([child.epoch,initial,await preview.locator('#hour').innerText()])
    if (process.argv[4]) await preview.screenshot({path:resolve(process.argv[4],version+'.png')})
    await preview.close()
  }
  assert.deepEqual(previews.map(row=>row[2]),['07:00','10:00'])
  assert.ok(previews[1][0]>previews[0][0])
  await page.getByText('Stop preview').click()
  await page.getByText('Preview stopped.').waitFor()
  assert.ok(!f.fleet.running.has('relay_preview'))

  const tasks = await page.evaluate(async ()=>{
    const {output} = await TOOLS.run_js(run,{code:'console.log(env.artifacts.list()[0].title); return [typeof host,typeof genode,typeof fetch,env.artifacts.get("Observatory").versions].join("/")'},ctx)
    const [large,syntax] = await Promise.all([
      runInWorker('return env.docs.get("d").markdown',{docs:[{id:'d',markdown:'🧭'.repeat(20000)}]}),
      runInWorker('return (',{ })
    ])
    const controller = new AbortController()
    const stalled = runInWorker('return new Promise(()=>{})',{},controller.signal)
    setTimeout(()=>controller.abort(),100)
    const cancelled = await stalled
    const retry = await runInWorker('return 6*7',{})
    return {output,large:large.value === '🧭'.repeat(20000),syntax:syntax.error,cancelled:cancelled.error,retry:retry.value}
  })
  assert.equal(tasks.output,'Observatory\nundefined/undefined/undefined/2')
  assert.ok(tasks.large)
  assert.match(tasks.syntax,/SyntaxError/)
  assert.equal(tasks.cancelled,'stopped')
  assert.equal(tasks.retry,42)
  assert.ok(!f.fleet.running.has('relay_task'))
  assert.ok(maxBytes < 32768)
  const images = await page.evaluate(async ()=>{
    const card = {}
    await TOOLS.render_svg(run,{svg:'<svg viewBox="0 0 2 1"><rect width="2" height="1" fill="teal"/></svg>',width:96},ctx,card)
    const id = card.images[0]
    const stats = await TOOLS.analyze_image(run,{id},ctx,{})
    await TOOLS.edit_image(run,{id,op:'invert'},ctx,card)
    const image = S.objs.get(card.images[0])
    await saveFile('energy.png',dataUrlBytes(image.src))
    await saveFile('energy.md','# Energy')
    await saveFile('energy.pdf',await mdToPdf('Energy','# Sun'))
    await saveFile('energy.html',await exportBundle({view:'artifact',ref:artifactId}))
    const pdf = downloads.get('exports/energy.pdf')
    const html = downloads.get('exports/energy.html')
    return {image:[image.w,image.h],stats:stats.output.includes(id),png:downloads.get('exports/energy.png') === image.src,
      pdf:atob(pdf.split(',')[1]).slice(0,5),text:downloads.get('exports/energy.md'),
      html:html.includes('Observatory') && html.includes('data-relay-export="1"'),htmlUnits:html.length}
  })
  assert.deepEqual(images.image,[96,48])
  assert.ok(images.stats && images.png && images.html)
  assert.equal(images.text,'# Energy')
  assert.equal(images.pdf,'%PDF-')
  await assert.rejects(page.evaluate(()=>relayDownloads.save({filename:'../x',data:'no'})),/single file name/)
  const subagents = await page.evaluate(async ()=>{
    AG.budget.kids = 2
    const {output} = await TOOLS.spawn_subagents(run,{tasks:[{title:'A',prompt:'East'},{title:'B',prompt:'West'}]},ctx)
    return {output,active:AG.sessions.size}
  })
  assert.match(subagents.output,/Fixture 1 · East/)
  assert.match(subagents.output,/Fixture 1 · West/)
  assert.equal(subagents.active,0)
  assert.deepEqual(errors,[])
  assert.doesNotMatch(f.logs.join('\n'),/Observatory|East|West/)
  console.log(JSON.stringify({browser:browser.version(),versions,previews,tasks,requests,maxBytes,images,subagents},null,2))
} finally {
  provider.stdin.end()
  await browser.close()
}

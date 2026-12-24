// Run from the fork root with SHOTS_SERVER=local. Add exactly the named guest PNGs.
// A digest and server-side id are recorded only after reading back all the parts.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {readFileSync,writeFileSync} from 'node:fs'
import {pathToFileURL,fileURLToPath} from 'node:url'
import {resolve} from 'node:path'
import {createHash} from 'node:crypto'
const {publish}=await import(pathToFileURL(resolve('repos/gems/experiments/host/publish.mjs')))
const dir=fileURLToPath(new URL('../sources/',import.meta.url))
const store='atlas-shots',server='local'
assert.equal(process.env.SHOTS_SERVER,server)
const slop=(...args)=>JSON.parse(execFileSync('slop',[...args,'--server',server,'-o','json'],{encoding:'utf8'}))
const list=()=>slop('on',store,'ls')
const doc=p=>slop('docs','get',store,p).body
const url='https://apps.slop.f.scapegoat.dev/atlas-shots'
assert.ok(slop('mount','ls','apps.slop.f.scapegoat.dev').some(m=>m.url===url&&m.mount.store===store))
const series=[
  [3,'loaded','Two web pairs and Tasks','Both independent browser processes loaded genode.org. The control uses the old native toolbar below the new shell strip. Starting indicates that this binary predates status reports.'],
  [3,'peer','Private tabs on the same origin','A reads the saved test markers. B sees empty private state. Cookie, storage, IndexedDB, boundary and CORS checks passed.'],
  [3,'zoom','One tab after closing its peer','Web B retained both Genode component IDs after Web A closed. Zoom reveals the fixed 960 × 640 surface.'],
  [3,'amazon','Amazon home','The browser followed HTTP 202 with 200 and rendered the public homepage, search field and product artwork.'],
  [3,'notebooks','Amazon search','A keyboard search for notebook populated the filter column, results, ratings and images.'],
  [3,'product','Amazon product detail','Selecting a search result opened its detail page. No sign-in, cart change or purchase.'],
  [4,'yt','YouTube at the old limit','The renderer reached its 1 GiB allowance after the shopping sequence. The page was still showing placeholders.'],
  [4,'yt-home','YouTube with more renderer memory','A new tab on the same 2 GiB total allowance, now split 512 MiB for the browser and 1,536 MiB for rendering. The signed-out page is populated.'],
  [4,'ytresults','YouTube search for Genode','Search results with thumbnails and a Genode Labs presentation on Sculpt OS.'],
  [4,'watch1','Opening the watch page','Watch-page navigation and controls loaded. The player was still waiting for the initial stream.'],
  [4,'watch3','Talk still waiting','After the ad, the talk was still at 0:00. Playback of the talk remains unverified.'],
  [4,'media','Local VP8 playback','A ten-second 640 × 360 silent WebM reached the end. Chromium reported 240 total frames and 58 dropped under compiler load.'],
  [5,'second-home','Repeat run · Amazon home','A new web pair starts the mixed browsing sequence with the revised memory split.'],
  [5,'second-search','Repeat run · Amazon results','The same tab loads search results before switching sites.'],
  [5,'second-yt','Repeat run · YouTube home','The tab moves directly from Amazon search to a populated YouTube homepage.'],
  [5,'second-results','Repeat run · YouTube results','Thumbnail search results after Amazon. The renderer reached 1,247,293,440 bytes, above the previous hard limit.'],
  [6,"profiles","Atlas · one address bar per tab","The source-built browser on base-hw. Web A reads its own markers and Web B sees empty private state on the same origin. Both addresses are reported to the trusted Atlas header. The lower toolbar is gone."],
  [6,"tasks","Tasks next to Web B","After restarting and retiring Web A, Web B still reads its original private data. The Tasks application runs in a separate Fleet worker and view."],
  [6,"wide","Two-column layout at 952 pixels","The document reads 952 × 1023 CSS pixels in the tile next to Sketch. Two cards fit on each row."],
  [6,"resize-check","First resize test · surface error","Diagnostic capture before the frame fix. The page in A already reported 632 × 1023 and one column, but its display stopped at a surface error. B opened at 633 × 1023."],
  [7,"narrow","Responsive · two private tabs","Web A resized from 952 to 632 CSS pixels and Web B opened at 633. Both documents report one column and the full 1023 pixels of height. Each tab has one Atlas address bar."],
  [7,"expanded","Responsive · zoomed to 1918 × 1031","After B closed, zooming Web A with Super+F preserved the original document. Its two-column grid expanded to the width of the display."],
  [7,"restored","Responsive · restored to Atlas","Super+W returns to the original 960 × 640 floating window. The tab kept its browser and renderer identities and fetched the document only once."],
  [8,"live-amazon","Amazon · Atlas address field","The shell accepted www.amazon.com. The Fleet guest resolved the hostname through Genode libc, followed HTTP 202 with 200 and painted the signed-out home page."],
  [8,"search-entry","Amazon · live suggestions","Keyboard input reached the page. Typing notebook displayed Amazon autocomplete rows above the home page."],
  [8,"live-search","Amazon · results in Web A","The guest rendered filters, prices and product thumbnails after Enter. The narrow desktop page exposes horizontal scrolling."],
  [8,"live-product","Amazon · product page","A click on the first notebook photograph opened the product page. This sequence ends at public product details, with no sign-in or purchase."],
  [9,"live-youtube","YouTube · signed-out home","After the Amazon product visit, the same Web A reached YouTube with HTTP 200 and rendered the search field and sign-in control."],
  [9,"live-results","YouTube · Genode results","Search for Genode produced thumbnails and the Sculpt OS presentation. Launching a result is a separate playback test."],
  [9,"live-watch","YouTube · renderer at its cap limit","Before adjusting the split, the watch page showed a spinner. The renderer requested four capabilities after reaching 1,345 of 1,345 slots."],
  [10,"live-later","YouTube · watch page after cap adjustment","The renderer stayed within quota and showed the 27:38 talk. The time was still 0:00 after 42 seconds. Playback remains unverified."],
  [10,"source-media","Local VP8 · fresh source build","The ten-second silent clip reached the end. Chromium reported 240 total frames, one dropped and 11.586 seconds elapsed."]
]
const initial=list()
const results=[]
for(const [step,file,label,details] of series){
  const name='064 · '+label
  const caption='GENODE-064 · '+(step<6?'Fleet control':'Fleet build')+' · '+details
  const chapter='064.'+step
  const path=dir+'screens/'+file+'.png'
  const found=initial.filter(item=>item.step===chapter&&item.caption===caption)
  assert.ok(found.length<=1)
  let id=found[0]?.id
  if(!id){
    const reply=JSON.parse(await publish(path,{name,caption,step:chapter,store}))
    assert.equal(reply.length,1)
    id=reply[0].id
  }
  assert.ok(id)
  const saved=doc('shots/'+id)
  assert.equal(saved.caption,caption)
  assert.equal(saved.name,name)
  assert.equal(saved.step,chapter)
  const parts=[]
  for(let n=0;n<saved.parts;n++)parts.push(doc('parts/'+id+'-'+n).data)
  const bytes=Buffer.from(parts.join(''),'base64')
  assert.ok(bytes.equals(readFileSync(path)),'readback mismatch '+id)
  results.push({file:file+'.png',id,sha256:createHash('sha256').update(bytes).digest('hex')})
  console.log('Verified',id,bytes.length)
}
const final=new Set(list().map(x=>x.id))
assert.ok(initial.every(item=>final.has(item.id)))
assert.ok(results.every(item=>final.has(item.id)))
writeFileSync(dir+'gallery.json',JSON.stringify({url,results},null,2)+'\n')
console.log('PASS',results.length,'verified shots. Total',final.size)

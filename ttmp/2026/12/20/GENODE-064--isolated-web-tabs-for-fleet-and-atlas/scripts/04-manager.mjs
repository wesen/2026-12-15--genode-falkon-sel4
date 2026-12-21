// Run with Node in the Genode checkout. No JS bindings to a web page.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const folder='repos/gems/experiments/workspace/studio/fleet/'
const body=['policy','manager','web-tabs'].map(f=>readFileSync(folder+f+'.js','utf8')).join('\n')
const pair='+ start @slot@_ui | version: @epoch@\n+ start @slot@_render | version: @epoch@'
let source='',config=''
const host=(action,token,data)=>{
  if(action==='source')return source
  if(action==='graph')config=data
  return true
}
const {check,command,handle,snapshot,supervise,graph}=Function('host','log','browserPair',
  body+'\nreturn {check,command,handle,snapshot,supervise,graph}')(host,()=>{},pair)
for(const id of ['web_a','web_b','web_a_render','web_b_render'])assert.throws(()=>check({id}),/reserved/)
assert.deepEqual(snapshot().apps.map(a=>a.state),['stopped','stopped'])
const a='web_a',b='web_b',url='https://example.org/'
const act=(id,action,more={})=>command({id,op:'desktop',action,...more})
for(const address of ['file:///data','https://a@b','http://example.org/\n+ start evil','javascript:open()'])
  await assert.rejects(act(a,'start',{url:address}),/address/)
await act(a,'start',{url})
await act(b,'start')
assert.equal(config.match(/\+ start/g).length,4)
assert.equal(graph([]),config)
const report={op:'browser',epoch:1,address:url,frame:true}
for(source of ['fleet -> web_a_render -> control','fleet -> web_b_ui -> control','fleet -> notes -> control'])
  await assert.rejects(handle(report,3),/route/)
source='fleet -> web_a_ui -> control'
assert.deepEqual(await handle(report,3),{action:'navigate',url})
assert.equal(snapshot().apps[0].browser.frame,true)
assert.deepEqual(await handle(report,3),{})
await act(a,'back',{epoch:1})
await assert.rejects(act(a,'reload',{epoch:1}),/busy/)
assert.equal((await handle(report,3)).action,'back')
await act(a,'restart',{url})
await assert.rejects(handle(report,3),/route/)
await assert.rejects(act(a,'stop',{epoch:1}),/retired/)
supervise('+ child web_a_ui | version: 1 | exited: 0')
assert.ok(config.includes('web_a_ui | version: 3'))
supervise('+ child web_a_render | version: 3 | exited: 1')
assert.ok(!config.includes('web_a_'))
assert.ok(config.includes('web_b_render | version: 2'))
console.log('PASS lifecycle, labels, stale reports, URL policy, single delivery, renderer exit, live peer')

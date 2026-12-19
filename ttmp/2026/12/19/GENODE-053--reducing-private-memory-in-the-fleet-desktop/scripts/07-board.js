const bytes={type:'int',unit:'B'}
const fleet=tap.type('footprint.desktop',{doc:'Fleet charges at one inner init snapshot',fields:{checkpoint:'string',workers:bytes,views:bytes,fleet:bytes,caps:'int'}})
const phase=tap.type('footprint.phase',{doc:'Worker startup stages before application traffic',fields:{app:'string',step:'int',phase:'string',pd:bytes,delta:'int',used:bytes,total:bytes,physical:bytes,external:bytes,caps:'int',epoch:'int',event_id:'int'}})
const child=tap.type('footprint.child',{doc:'PD report at the full checkpoint',fields:{child:'string',binary:'string',pd:bytes,caps:'int'}})
const app=param.select('app',['vault','relay','desktop_notes','tasks','files','indexer','notebook','monitor'],{default:'vault'})
const detail=param.select('detail',['share53','probe53'],{default:'share53'})
const full=tap.events(fleet).where(e=>e.data.checkpoint.eq('full'))
const state=tap.events(phase).run(detail).where((e,p)=>e.data.app.eq(p.app))
dash('fleet-footprint').title('Sculpt · The cost of a process').group('Genode').params(app,detail).view(ui.grid(
 ui.md('The six windows each have a worker. The vault and indexer add two more. **Full** counts all fourteen children. The guest charges below exclude Atlas, the file server and host QEMU memory.').title('01   Where does the desktop memory go?').span(3),
 ui.stat(full.run('probe53').select(e=>({n:e.data.fleet}))).label('Original · measured worker stages').unit('B').id('before'),
 ui.stat(full.run('share53').select(e=>({n:e.data.fleet}))).label('Shared tables · diagnostic').unit('B').id('shared'),
 ui.stat(state.where(e=>e.data.phase.eq('entry')).select(e=>({n:e.data.pd}))).label('Selected worker · entry cost').unit('B').id('entry'),
 ui.table(full.select(e=>({recording:e.run,views:e.data.views,workers:e.data.workers,Fleet:e.data.fleet,caps:e.data.caps}))).unit('views','B').unit('workers','B').unit('Fleet','B').title('Full checkpoint · RAM and capability charges').span(3).id('runs'),
 ui.md('Select a worker and a diagnostic recording. Entry includes loader and libc startup. ICU loads internationalization data. Isolate creates the V8 runtime. **PD** is the cumulative charge. **Step bytes** shows how much it changed. JS used is part of that account.').title('02   Follow one worker').span(3),
 ui.chart.bar(state.select(e=>({stage:e.data.phase,PD:e.data.pd,JS:e.data.used,step:e.data.step})).order('step','asc')).x('stage').y('PD','JS').unit('B').span(3).title('Worker RAM versus live V8 heap').id('curve'),
 ui.table(state.select(e=>({step:e.data.step,phase:e.data.phase,PD:e.data.pd,step_bytes:e.data.delta,JS_used:e.data.used,heap:e.data.total,caps:e.data.caps})).order('step','asc')).unit('PD','B').unit('JS_used','B').unit('heap','B').span(3).title('The same stages in numbers').id('steps'),
 ui.md('**probe53** uses the original ICU file read. **share53** maps the data and moves unwind metadata into the existing ROM. It also runs a formatting check that increases the final worker charge. Tasks relaunched without presenting a frame in that run. Use the clean build for the release comparison.').title('03   Interpreting the experiment').span(3),
 ui.heat(tap.events(child).select(e=>({recording:e.run,process:e.data.child,charge:e.data.pd}))).x('recording').y('process').v('charge').unit('B').span(3).title('One cell per process at full').id('grid')
).cols(3)).register()

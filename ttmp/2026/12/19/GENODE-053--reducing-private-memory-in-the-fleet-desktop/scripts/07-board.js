const bytes={type:'int',unit:'B'}
const fleet=tap.type('footprint.desktop',{doc:'Fleet charges at one inner init snapshot',fields:{checkpoint:'string',workers:bytes,views:bytes,fleet:bytes,caps:'int'}})
const phase=tap.type('footprint.phase',{doc:'Worker startup stages before application traffic',fields:{app:'string',step:'int',phase:'string',pd:bytes,delta:'int',used:bytes,total:bytes,physical:bytes,external:bytes,caps:'int',epoch:'int',event_id:'int'}})
const child=tap.type('footprint.child',{doc:'PD report at the full checkpoint',fields:{child:'string',binary:'string',pd:bytes,caps:'int'}})
const owned=tap.type('footprint.owner',{doc:'Core allocator grants active at the start of a PD sample',fields:{child:'string',epoch:'int',checkpoint:'string',pd:bytes,live:bytes,objects:'int',gap:'int',changes:'int'}})
const rom=tap.type('footprint.rom',{doc:'One cached ROM identity per server, peak reference count through full',fields:{provider:'string',object:'int',volume:bytes,peak:'int',path:'string'}})
const alloc=tap.type('footprint.allocator',{doc:'Vault allocator control, one 256 KiB request at a time',fields:{child:'string',step:'int',phase:'string',pd:bytes,ctl:'int',retain:'int',allocated:bytes,active:bytes,mapped:bytes,reserved:bytes}})
const grants=tap.events(owned).run('trim53').where(e=>e.data.checkpoint.eq('full'))
const app=param.select('app',['vault','relay','desktop_notes','tasks','files','indexer','notebook','monitor'],{default:'vault'})
const detail=param.select('detail',['share53','probe53'],{default:'share53'})
const full=tap.events(fleet).where(e=>e.data.checkpoint.eq('full'))
const state=tap.events(phase).run(detail).where((e,p)=>e.data.app.eq(p.app))
dash('fleet-footprint').title('Sculpt · The cost of a process').group('Genode').params(app,detail).view(ui.grid(
 ui.md('The six windows each have a worker. The vault and indexer add two more. **Full** counts all fourteen children. The guest charges below exclude Atlas, the file server and host QEMU memory.').title('01   Where does the desktop memory go?').span(3),
 ui.stat(full.run('probe53').select(e=>({n:e.data.fleet}))).label('Original · measured worker stages').unit('B').id('before'),
 ui.stat(full.run('direct53').select(e=>({n:e.data.fleet}))).label('Direct paint · full replay').unit('B').id('shared'),
 ui.stat(state.where(e=>e.data.phase.eq('entry')).select(e=>({n:e.data.pd}))).label('Selected worker · entry cost').unit('B').id('entry'),
 ui.table(full.select(e=>({recording:e.run,views:e.data.views,workers:e.data.workers,Fleet:e.data.fleet,caps:e.data.caps}))).unit('views','B').unit('workers','B').unit('Fleet','B').title('Full checkpoint · RAM and capability charges').span(3).id('runs'),
 ui.md('Select a worker and a diagnostic recording. Entry includes loader and libc startup. ICU loads internationalization data. Isolate creates the V8 runtime. **PD** is the cumulative charge. **Step bytes** shows how much it changed. JS used is part of that account.').title('02   Follow one worker').span(3),
 ui.chart.bar(state.select(e=>({stage:e.data.phase,PD:e.data.pd,JS:e.data.used,step:e.data.step})).order('step','asc')).x('stage').y('PD','JS').unit('B').span(3).title('Worker RAM versus live V8 heap').id('curve'),
 ui.table(state.select(e=>({step:e.data.step,phase:e.data.phase,PD:e.data.pd,step_bytes:e.data.delta,JS_used:e.data.used,heap:e.data.total,caps:e.data.caps})).order('step','asc')).unit('PD','B').unit('JS_used','B').unit('heap','B').span(3).title('The same stages in numbers').id('steps'),
 ui.md('**probe53** uses the original ICU file read. **share53** maps the data and moves unwind metadata into the existing ROM. It also runs a formatting check that increases the final worker charge. Tasks relaunched without presenting a frame in that run. clean53 also stalled. owner53 and trim53 are core-instrumented controls. trim53 ran with jemalloc retention enabled. direct53 paints the full framebuffer every frame.').title('03   Interpreting the experiment').span(3),
 ui.heat(tap.events(child).select(e=>({recording:e.run,process:e.data.child,charge:e.data.pd}))).x('recording').y('process').v('charge').unit('B').span(3).title('One cell per process at full').id('grid'),
 ui.md('**trim53** records RAM grants inside the kernel-facing Genode core. Each grant belongs to one process lifetime. Live sums all grants still open at the start of the sample. Gap is PD minus live. The parent report can lag the trace, so the gap can have either sign.').title('04   What can we account for?').span(3),
 ui.table(grants.select(e=>({child:e.data.child,epoch:e.data.epoch,objects:e.data.objects,live:e.data.live,PD:e.data.pd,gap:e.data.gap})).order('live','desc')).unit('live','B').unit('PD','B').unit('gap','B').span(3).title('Core grants and the PD report · full').id('grants'),
 ui.md('The depot owns these files. Peak counts references to each object, including other services. One ICU object had 15 simultaneous references. A second path served another client. A reference need not be a mapping or a distinct process.').title('05   Shared inputs').span(3),
 ui.table(tap.events(rom).run('trim53').select(e=>({key:e.data.object,file:e.data.path,volume:e.data.volume,peak:e.data.peak})).order('volume','desc')).unit('volume','B').title('Selected ROM objects · one depot server').id('rom').span(3),
 ui.md('Follow two anonymous mappings, then malloc and free of the same size. The data pages return on unmap. Free can instead leave capacity for reuse. The jemalloc statistics overlap one another and the PD total.').title('06   What does free return?').span(3),
 ui.table(tap.events(alloc).run('trim53').select(e=>({step:e.data.step,phase:e.data.phase,PD:e.data.pd,allocated:e.data.allocated,active:e.data.active,mapped:e.data.mapped,retained:e.data.reserved})).order('step','asc')).unit('PD','B').unit('allocated','B').unit('active','B').unit('mapped','B').unit('retained','B').span(3).title('Vault · 256 KiB per request').id('ctl')
).cols(3)).register()

// GENODE-061. Import with 26-results.py. Each source is a distinct trial.
const B = {type:'int',unit:'B'}
const snap = tap.type('startup61.sample', {doc:'One child PD, measured after a visible update or a static tile. JS and malloc objects are nested counters.', fields:{
  case:'string',pd:B,js:B,physical:B,code:B,heap:B,objects:B,chunks:B,anon:B,raster:B,pa:B,stacks:B,other:B,threads:'int',entry:B,caps:'int'
}})
const bucket = tap.type('startup61.account', {doc:'Nonzero entries of the accounting estimate. Includes a residual to reconcile with PD used.',fields:{case:'string',owner:'string',amount:B}})
const event = tap.type('startup61.cut', {doc:'First occurrence of a named source checkpoint on the way to the tile. seq is execution order.',fields:{case:'string',step:'string',seq:'int',pd:B,delta:B,heap:B,anon:B,pa:B}})
const trial = tap.type('startup61.trial', {doc:'One fresh Tasks child per configuration. Pixels compared with the rebuilt control.', fields:{
  build:'string',entry:B,before:B,charge:B,zoom:B,restored:B,saved:B,caps:'int',matches:'int',crops:'int',unmap:'int'
}})
const store = tap.type('startup61.store', {doc:'Directly counted malloc backing operations through the edit in the UI only.', fields:{
  build:'string',acquired:'int',released:'int',requested:B,returned:B,backing:B,chunks:B,workers:'int',caps:'int',charge:B
}})
const workload = param.select('workload',['Tasks','Color','Blank','Text','Grid'],{default:'Tasks'})
const samples = tap.events(snap).run('startup61')
const point = samples.where((e,p)=>e.data.case.eq(p.workload))
const parts = tap.events(bucket).run('startup61').where((e,p)=>e.data.case.eq(p.workload))
const stages = tap.events(event).run('startup61').where((e,p)=>e.data.case.eq(p.workload))
const changes = tap.events(trial).run('startup61')
dash('blink-startup').title('Sculpt · Inside one Blink window').group('Genode').params(workload).view(ui.grid(
  ui.md('**One process.** Select a workload to inspect its 952 × 1023 tile. Tasks renders a real list after an edit. Color updates a background from the same worker. Blank and Text execute only `0`. Grid adds 1,024 cells. Genode charges the window for private RAM. The worker, Atlas and the compositor have separate accounts.').title('01   What is being measured?').span(3),
  ui.stat(point.select(e=>({n:e.data.pd}))).unit('B').label('Window · PD used').id('charge'),
  ui.stat(point.select(e=>({n:e.data.js}))).unit('B').label('Of that · JS heap used').id('live'),
  ui.stat(point.select(e=>({n:e.data.entry}))).unit('B').label('Already charged at entry').id('loaded'),
  ui.chart.bar(parts.select(e=>({part:e.data.owner,bytes:e.data.amount})).order('bytes','desc')).x('part').y('bytes').unit('B').span(3).id('parts').title('Selected tile · estimated contributions to PD used'),
  ui.md('**At entry** includes the writable ELF segments and initial runtime. **Anonymous** counts live libc mappings. **Malloc store** counts backing dataspaces, including spare room. **PartitionAlloc** and **V8 code** use native pools. **Pthreads** counts stack requests. **Private pixels** covers a scratch surface. **Other** is the remaining charge. JS heap bytes sit inside these categories and must be counted only once.').title('02   What do the labels mean?').span(3),
  ui.table(samples.select(e=>({case:e.data.case,PD:e.data.pd,JS:e.data.js,heap:e.data.heap,chunks:e.data.chunks,threads:e.data.threads,PA:e.data.pa,caps:e.data.caps})).order('PD','asc')).unit('PD','B').unit('JS','B').unit('heap','B').unit('chunks','B').unit('PA','B').title('All five workloads · rounded malloc chunks fit inside heap backing').span(3).id('cases'),
  ui.md('**Read the change column as a net difference.** Each row follows a named call. Several allocators can change between calls. The first idle sample can precede the worker update used for the totals above. Steps count checkpoints, so the horizontal distance between steps says nothing about elapsed time.').title('03   When is the RAM charged?').span(3),
  ui.table(stages.select(e=>({seq:e.data.seq,stage:e.data.step,PD:e.data.pd,change:e.data.delta,heap:e.data.heap,anon:e.data.anon,PA:e.data.pa})).order('seq','asc')).unit('PD','B').unit('change','B').unit('heap','B').unit('anon','B').unit('PA','B').span(3).id('phases').title('Selected workload · from loader to first idle frame'),
  ui.md('Each row is a new Tasks launch. **Saved** compares the edited tile to stockapp. **Zoom** expands to 1918 × 1031. **Back** restores the original size. **Same** counts full-screen RGB matches across four checkpoints. Positive savings reduce private memory. Changes can overlap, so use a measured combined build for a total.').title('04   Which changes helped?').span(3),
  ui.table(changes.select(e=>({build:e.data.build,entry:e.data.entry,edited:e.data.charge,saved:e.data.saved,zoom:e.data.zoom,back:e.data.restored,caps:e.data.caps,same:e.data.matches})).order('edited','asc')).unit('entry','B').unit('edited','B').unit('saved','B').unit('zoom','B').unit('back','B').title('Tasks · independent measurements against the source build').span(3).id('trials'),
  ui.md('**Combined result.** After an edit, basecutapp uses 30.08 MiB compared with 39.72 MiB for stockapp. The blank document drops from 21.29 to 13.13 MiB. The separate worker uses 5.75 MiB. The scratch surface grows on zoom and stays allocated on restore. Other allocations can shrink independently.').title('05   Smaller independent windows').span(3),
  ui.md('**fixedapp** shares local pointer tables. **dispatchapp** also shares most C++ virtual tables. **threadapp** uses the libc default for stacks. **codecapp** defers more codec tables. **nonssapp** omits NSS in the local document. **packsapp** borrows data from ROM. **band128** paints 128 rows at a time. **dataapp** routes V8 data through native backing. **basecutapp** combines the larger table set, small stacks, deferred codecs, no NSS, borrowed packs and 128 rows. These runs include diagnostic counters.').title('Build key   ·   GENODE-061').span(3),
  ui.md('**meterapp** grows an ordinary Genode heap. **sliceapp** uses Sliced_heap for each backing request, including blocks of the small-object slabs. Compare the same edit. Fewer retained bytes came with thousands of requests, extra capabilities and an additional thread in this run. These calls measure work, with no assumption about elapsed time.').title('06   Can the heap return more memory?').span(3),
  ui.table(tap.events(store).run('startup61').select(e=>({store:e.data.build,gets:e.data.acquired,frees:e.data.released,backing:e.data.backing,chunks:e.data.chunks,threads:e.data.workers,caps:e.data.caps,PD:e.data.charge}))).unit('backing','B').unit('chunks','B').unit('PD','B').title('UI child · malloc store operations through the update').span(3).id('stores')
).cols(3)).register()

// GENODE-051 constraint controls, restricted to the two reference recordings.
const sample = tap.type('window.sample', {doc:'Full Fleet reading and first-frame native data pool.',fields:{app:'string',pd:{type:'number',unit:'MiB'},pa:{type:'number',unit:'MiB'}}})
const request = tap.type('window.request', {doc:'Original mapping site resolved against the guest ELF.',fields:{app:'string',site:'string',mib:{type:'number',unit:'MiB'},path:'string'}})
const charges = tap.events(sample).select(e=>({run:e.run,window:e.data.app,charged:e.data.pd,pool:e.data.pa}))
const original = tap.events(request).where(e=>e.data.site.eq('V8 code range')).select(e=>({run:e.run,window:e.data.app,reserved:e.data.mib,stack:e.data.path}))
dash('sparse-code').title('Sculpt · Executable memory').group('Genode').view(ui.grid(
  ui.heat(charges).x('run').y('window').v('charged').unit('MiB').title('Genode charge · two constraint controls').id('charges'),
  ui.table(original).columns('run','window','reserved').title('Code range request · MiB').id('requests'),
  ui.table(charges).title('Component RAM and non-executable backing · MiB').id('controls'),
  ui.table(original).columns('window','stack').title('Allocation path · V8 to Genode').id('stacks').span(3)
).cols(3)).register()

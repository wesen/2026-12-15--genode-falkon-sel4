// Install the applications of this checkout in a guest and add the sample content of
// host/demo.mjs. usage, from the Genode checkout: node 07-fill.mjs RUN [APP ...]
import {execFileSync} from 'node:child_process'
const [run,...chosen]=process.argv.slice(2),x=process.cwd()+'/repos/gems/experiments'
const {fill}=await import(x+'/host/demo.mjs')
const studio=x+'/workspace/studio/'
const op=(...args)=>{
  const r=JSON.parse(execFileSync('python3',['-B',studio+'studio','--socket','../'+run+'.operator',...args],{encoding:'utf8'}))
  if(r.error)throw Error(args.slice(0,3).join(' ')+': '+r.error)
  return r
}
const apps=chosen.length?chosen:['indexer','tasks','notebook','files','monitor','console','widgets']
for(const id of apps)op('install',studio+'apps/'+id)
const start=['indexer','tasks','notebook','files','monitor'].filter(id=>apps.includes(id))
for(const id of start){
  op('start',id)
  while(op('inspect',id).state!=='ready')execFileSync('sleep',['0.3'])
}
await fill(async(_,{id,method,args})=>op('call',id,method,JSON.stringify(args)))
console.log(op('list').map(a=>a.id+' '+a.state).join(', '))

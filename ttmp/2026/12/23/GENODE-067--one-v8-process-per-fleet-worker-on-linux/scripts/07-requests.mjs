// Time of one exported method: a stored task, and a question that needs no database.
// usage: node 07-requests.mjs EXPERIMENTS-DIRECTORY contexts|processes
import {mkdtempSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
const [root,how]=process.argv.slice(2),host=join(root,'host/')
const {Fleet}=await import(host+'fleet.mjs'),{builds}=await import(host+'dev.mjs')
const dir=mkdtempSync(join(tmpdir(),'fleet-measure-')),data=join(dir,'data')
const set=how==='processes'?await (await import(host+'processes.mjs')).processes({data,dir}):undefined
const packages=await builds.packages(dir,[]),fleet=new Fleet(data,set)
const run=async(op,f)=>{const r=await fleet.command(op,f);if(r?.error)throw Error(op+': '+r.error);return r}
await run('install',{package:packages.get('tasks')});await run('start',{id:'tasks'})
while((await run('inspect',{id:'tasks'})).state!=='ready')await new Promise(r=>setTimeout(r,5))
async function measure(name,n,work){
  const times=[]
  for(let i=0;i<n;i++){const t=performance.now();await work(i);times.push(performance.now()-t)}
  times.sort((a,b)=>a-b)
  console.log(how.padEnd(9),name.padEnd(16),'median',times[n>>1].toFixed(2),'ms, 95 %',times[Math.floor(n*.95)].toFixed(2),'ms, n =',n)
}
await measure('empty call',400,()=>fleet.desktop('{"op":"none"}'))
await measure('window reads',200,()=>fleet.view('tasks','{"op":"read"}'))
await measure('task is stored',60,i=>run('call',{id:'tasks',method:'add',args:'Task '+i}))
fleet.close();setTimeout(()=>rmSync(dir,{recursive:true}),300)

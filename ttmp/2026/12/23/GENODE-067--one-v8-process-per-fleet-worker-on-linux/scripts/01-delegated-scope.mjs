// GENODE-067 trial 1: a delegated cgroup without root, and a child that exceeds its limit.
// Trial: move this process into its own delegated scope and give a child a memory limit.
import {execFileSync,spawn} from 'node:child_process'
import {readFileSync,writeFileSync,mkdirSync,rmdirSync} from 'node:fs'
const t=performance.now(),name='fleet-'+process.pid+'.scope'
execFileSync('busctl',['--user','call','org.freedesktop.systemd1','/org/freedesktop/systemd1','org.freedesktop.systemd1.Manager','StartTransientUnit','ssa(sv)a(sa(sv))',name,'fail','2','PIDs','au','1',String(process.pid),'Delegate','b','true','0'],{encoding:'utf8'})
const here=()=>readFileSync('/proc/self/cgroup','utf8').trim().slice(3)
for(let i=0;i<100&&!here().endsWith(name);i++)Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,5)
const root='/sys/fs/cgroup'+here()
console.log('scope after',Math.round(performance.now()-t),'ms',root.split('/').slice(-2).join('/'))
mkdirSync(root+'/host');writeFileSync(root+'/host/cgroup.procs',String(process.pid))
writeFileSync(root+'/cgroup.subtree_control','+memory +pids')
const g=root+'/tasks';mkdirSync(g)
writeFileSync(g+'/memory.max','32M');writeFileSync(g+'/memory.swap.max','0');writeFileSync(g+'/pids.max','16')
const c=spawn('/bin/sh',['-c','echo 0 >"$0/cgroup.procs" && exec "$@"',g,'bwrap','--unshare-all','--die-with-parent','--ro-bind','/','/','--dev','/dev','--proc','/proc','python3','-c','import os\nx=[]\nprint("fd3 family", os.fstat(3).st_mode & 0o170000 == 0o140000)\nfor i in range(100): x.append(bytearray(b"x"*1048576)); print(i,end=" ",flush=True)'],{stdio:['ignore','inherit','inherit','pipe']})
c.on('exit',(code,signal)=>{console.log('\nchild ended',code,signal);console.log(readFileSync(g+'/memory.events','utf8').replace(/\n/g,' '))
 setTimeout(()=>{rmdirSync(g);console.log('group removed')},50)})

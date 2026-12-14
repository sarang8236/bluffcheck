// VM-based regression checks for UI data flow; no claim of browser rendering.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const load=n=>fs.readFileSync('bluffcheck/web/'+n,'utf8');
const handlers={};
const ctx=vm.createContext({console,location:{hash:'#arena'},document:{addEventListener:(type,fn)=>(handlers[type]??=[]).push(fn)},setTimeout:()=>0,clearTimeout:()=>{},FormData:class {constructor(f){this.data=f.data}get(k){return this.data[k]}has(k){return !!this.data[k]}},renders:0});
vm.runInContext(load('app.js').split("document.addEventListener('submit'")[0],ctx);
vm.runInContext("render=()=>renders++;toast=()=>{};api=async p=>p==='/analyses'?[{id:'demo'}]:{report:{id:'demo'}}",ctx);
const run=s=>vm.runInContext(s,ctx);
(async()=>{
 assert.equal(run('pct("<script>")'),'—');
 assert.equal(run('pct(0)'),'0%');
 await run('refresh()');assert.equal(ctx.renders,0,'Loading history must not replace Arena inputs');
 ctx.location.hash='#overview';await run('refresh()');assert.equal(ctx.renders,1);
 run('report=null');ctx.location.hash='#repair';await run('refresh()');assert.equal(ctx.renders,2,'Direct AutoFix URL must load selected report');
 vm.runInContext(load('arena.js').split("document.addEventListener('input'")[0],ctx);
 run('arenaLoad({...arenaDemo,workers:4})');assert.equal(run('arenaDraft.workers'),4);
 run('arenaLoad({source:"pass",entrants:arenaDemo.entrants})');assert.equal(run('arenaDraft.workers'),2,'Omitted settings use defaults, not old state');
 assert.throws(()=>run('arenaLoad({...arenaDemo,workers:99})'),/Invalid manifest setting/);
 assert.throws(()=>run('arenaLoad({...arenaDemo,entrants:[{kind:"unknown"},{}]})'),/invalid entrant/);
 assert.throws(()=>run('arenaLoad({...arenaDemo,entrants:[{cost_usd:-1},{}]})'),/invalid entrant/);
 assert.equal(run('arenaDraft.source'),'pass','Rejected import must not alter draft');
 // Simulate a repository inspection resolving AFTER the user edits the source scope.
 vm.runInContext(load('git.js'),ctx);
 const out={textContent:'',innerHTML:'',isConnected:true};const btn={disabled:false};
 ctx.document.querySelector=s=>s==='#git-result'?out:null;
 let resolve;ctx.pending=new Promise(r=>resolve=r);run('api=()=>pending');
 const form={id:'git-form',data:{project:'demo',base:'HEAD',scope:'.',trust_project:true},querySelector:()=>btn};
 const job=handlers.submit[0]({target:form,preventDefault(){}});
 handlers.input[0]({target:{id:'git-scope'}});
 resolve({project:'demo',head:'abc',files:[]});await job;
 assert.equal(run('gitData'),null,'Edited inputs invalidate pending inspection');
 assert.match(out.textContent,/Inspect again/);
 assert.equal(btn.disabled,false);
 console.log('14 redesign regression assertions passed (not browser end-to-end).');
})().catch(e=>{console.error(e);process.exitCode=1});

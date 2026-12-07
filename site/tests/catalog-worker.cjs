const assert=require("node:assert/strict");
const {candidates,matcher,bucket}=require("../assets/catalog-worker.js");
(async()=>{
 const f={q:"python",scope:"",now:Date.parse("2026-12-07T00:00:00Z"),hidden:[],viewed:[],watched:[],saved:[],applied:[],company:[],kind:[],mode:[],level:[],sort:"relevance"};
 const j={id:"a",title:"Python Engineer",company:"Example",last_seen:"2026-12-07T00:00:00Z",first_seen:"2026-12-07T00:00:00Z"};
 assert.notEqual(matcher(f)(j),null);assert.equal(matcher(f)({...j,title:"Java Engineer"}),null);
 const buckets=Array.from({length:64},(_,i)=>String(i));
 const data={};for(const g of ["pyt","yth","tho","hon"]){(data[bucket(g)]??={})[g]=[1]}
 const idx={files:["a","b","c"],search:{buckets,facets:[{}, {}, {}]}};
 assert.deepEqual(await candidates(idx,f,async x=>data[x]||{}),[1]);
 assert.deepEqual(await candidates(idx,{...f,q:"java or python"},async x=>data[x]||{}),[0,1,2]);
 console.log("Global catalog matching and index pruning passed");
})().catch(e=>{console.error(e);process.exitCode=1});

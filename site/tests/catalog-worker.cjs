const assert=require("node:assert/strict");
const {candidates,matcher,bucket,run,geoMatches}=require("../assets/catalog-worker.js");
(async()=>{
 const f={q:"python",scope:"",now:Date.parse("2026-12-07T00:00:00Z"),hidden:[],viewed:[],watched:[],saved:[],applied:[],company:[],kind:[],mode:[],level:[],sort:"relevance"};
 const j={id:"a",title:"Python Engineer",company:"Example",last_seen:"2026-12-07T00:00:00Z",first_seen:"2026-12-07T00:00:00Z"};
 assert.notEqual(matcher(f)(j),null);assert.notEqual(matcher({...f,geo:["City|Pune"],department:["Engineering"]})({...j,location_choices:["City|Pune","Country|India"],department:"Engineering"}),null);assert.equal(matcher({...f,geo:["City|Mumbai"]})({...j,location_choices:["City|Pune"]}),null);assert.equal(matcher(f)({...j,title:"Java Engineer"}),null);
 assert.equal(geoMatches(["Country|India","City|Pune"],["Country|India","City|Mumbai"]),false);assert.equal(geoMatches(["City|Pune","City|Mumbai","Country|India"],["City|Pune","Country|India"]),true);assert.notEqual(matcher({...f,category:["Software & IT"]})({...j,category:"Software & IT"}),null);
 const verified={...j,company:"Example",category:"Software & IT",employment_type:"Internship",level:"Entry level",work_mode:"Remote",location_choices:["Country|India","State / region|Maharashtra","City|Pune"],location:"Pune",skills:["Python"],compensation:true,posted_date_verified:true,posted_at:"2026-12-07",graduation_batches:[2028],visa_sponsorship:true,off_campus:true};
 for(const [key,good,bad] of [["company",["Example"],["Other"]],["category",["Software & IT"],["Finance & Accounting"]],["kind",["Internship"],["Full-time"]],["mode",["Remote"],["Hybrid"]],["level",["Entry level"],["Senior"]],["geo",["State / region|Maharashtra"],["City|Mumbai"]],["location","Pune","London"],["skill","Python","Java"],["batch","2028","2027"]]){assert.notEqual(matcher({...f,[key]:good})(verified),null,key);assert.equal(matcher({...f,[key]:bad})(verified),null,key)}
 for(const [key,field] of [["salary","compensation"],["visa","visa_sponsorship"],["offcampus","off_campus"],["postedAge","posted_date_verified"]]){assert.notEqual(matcher({...f,[key]:1})(verified),null,key);assert.equal(matcher({...f,[key]:1})({...verified,[field]:false}),null,key)}
 const buckets=Array.from({length:64},(_,i)=>String(i));
 const data={};for(const g of ["pyt","yth","tho","hon"]){(data[bucket(g)]??={})[g]=[1]}
 const idx={files:["a","b","c"],search:{buckets,facets:[{}, {}, {}]}};
 assert.deepEqual(await candidates(idx,f,async x=>data[x]||{}),[1]);
 assert.deepEqual(await candidates(idx,{...f,q:"java or python"},async x=>data[x]||{}),[1]);
 assert.deepEqual(await candidates(idx,{...f,q:"java"},async x=>data[x]||{}),[]);
 const urls=["/immutable/data/jobs-0.aaaaaaaaaaaaaaaaaaaaaaaa.json","/immutable/data/jobs-1.bbbbbbbbbbbbbbbbbbbbbbbb.json"];
 const rows=Array.from({length:500},(_,i)=>({...j,id:"x"+i,title:"Other role"}));
 global.fetch=async url=>({ok:true,json:async()=>url===urls[0]?rows:[j]});
 let result;await run({index:{files:urls,count:501,generated_at:"test"},filters:f,page:0,key:"test"},m=>{if(m.type==="result")result=m});
 assert.equal(result.total,1);assert.equal(result.rows[0].id,"a");
 console.log("Global catalog matching and index pruning passed");
})().catch(e=>{console.error(e);process.exitCode=1});

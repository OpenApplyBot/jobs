/* Global search over immutable static shards. Only pointers to matches are retained. */
const synonyms={sde:["software development engineer","software engineer"],swe:["software engineer"],fresher:["entry level","entry-level","graduate","new grad","fresher"],wfh:["remote","work from home"],js:["javascript"],ai:["artificial intelligence","machine learning"],bangalore:["bengaluru","bangalore"],frontend:["frontend","front-end","front end"],internship:["internship","intern"]};
const lower=x=>String(x||"").toLowerCase();
const stopWords=new Set(["a","an","the","and","or","in","near","around","at","for","find","show","give","list","search","me","jobs","job","roles","role","positions","position","opportunities","openings","please","want","looking"]);
const locationTerms=new Set(["india","indian","pune","mumbai","bengaluru","bangalore","hyderabad","delhi","new delhi","chennai","noida","gurugram","gurgaon","kolkata","ahmedabad","united states","usa","united kingdom","uk","canada","germany","france","singapore","australia","remote"]);
const locationText=x=>" "+lower(x).normalize("NFKD").replace(/[\\u0300-\\u036f]/g,"").replace(/[^a-z0-9]+/g," ").trim()+" ";
function locationMatches(value,query){
 const needle=locationText(query);
 return needle.length>2 && locationText(value).includes(needle);
}
function groups(q){
 const positive=[[]],negative=[];
 for(const term of lower(q).match(/-?"[^"]+"|-?[^\s"]+/g)||[]){
  if(term.startsWith("-"))negative.push(term.slice(1));
  else if(term==="or"){if(positive.at(-1).length)positive.push([])}
  else if(term!=="and"&&!stopWords.has(term))positive.at(-1).push(term);
 }
 if(positive.length>1&&!positive.at(-1).length)positive.pop();
 return {positive,negative};
}
function alternatives(term){const literal=term.startsWith('"'),t=term.replace(/^"|"$/g,"");return [t,...(literal?[]:synonyms[t]||[])];}
function grams(t){return /^[\x00-\x7f]+$/.test(t)?[...new Set(Array.from({length:Math.max(0,t.length-2)},(_,i)=>t.slice(i,i+3)))]:[]}
const bucket=t=>[...t].reduce((n,c)=>n+c.charCodeAt(0),0)%64;
const urlOK=u=>/^\/immutable\/data\/[a-z0-9-]+\.[a-f0-9]{24}\.json$/.test(u);
const intersection=(a,b)=>a===null?b:b===null?a:new Set([...a].filter(x=>b.has(x)));
const union=(a,b)=>a===null||b===null?null:new Set([...a,...b]);
async function candidates(index,f,get){
 const meta=index.search,all=index.files.map((_,i)=>i);
 if(!meta)return all;
 const loaded=new Map();
 async function posting(g){
  const id=bucket(g),url=meta.buckets[id];
  if(!url)return new Set();
  if(!loaded.has(id))loaded.set(id,get(url));
  const data=await loaded.get(id);return !Object.hasOwn(data,g)?new Set():data[g]===null?null:new Set(data[g]);
 }
 async function term(t){
  let result=new Set();
  for(const alt of alternatives(t)){
   let match=null;
   for(const g of grams(alt))match=intersection(match,await posting(g));
   result=union(result,match);
  }
  return result;
 }
 let possible=new Set();
 for(const group of groups(f.q).positive){
  let match=null;
  for(const t of group)match=intersection(match,await term(t));
  possible=union(possible,match);
 }
 // Exact facets cannot introduce false negatives.
 return all.filter(i=>(possible===null||possible.has(i))&&[["company","company"],["kind","employment_type"],["mode","work_mode"],["level","level"]].every(([key,field])=>!f[key]?.length||f[key].some(v=>meta.facets[i]?.[field]?.includes(v))));
}
function matcher(f){
 const {positive,negative}=groups(f.q),phrase=lower(f.q).trim(),hidden=new Set(f.hidden),viewed=new Set(f.viewed),watched=new Set(f.watched),saved=new Set(f.saved),applications=new Set(f.applied);
 const exact=(key,v)=>!f[key]?.length||f[key].includes(v);
 return j=>{
  if(hidden.has(j.id)||(!f.savedOnly&&Date.parse(j.last_seen)<f.now-72*3600000)||(!f.savedOnly&&!Number.isFinite(Date.parse(j.last_seen)))||f.scope==="internship"&&j.is_internship!==true)return null;
  if(!exact("company",j.company)||!exact("kind",j.employment_type)||!exact("mode",j.work_mode||"Unknown")||!exact("level",j.level||"Unknown"))return null;
  if(f.location&&!locationMatches(j.location_search||j.location,f.location)||f.skill&&!lower((j.skills||[]).join(" ")+" "+j.title).includes(lower(f.skill)))return null;
  if(f.age&&!(Date.parse(j.first_seen)>=f.now-f.age*3600000)||f.postedAge&&!(j.posted_date_verified===true&&Date.parse(j.posted_at)>=Math.floor(f.now/86400000)*86400000-(f.postedAge-1)*86400000))return null;
  if(f.unapplied&&applications.has(j.id)||f.unviewed&&viewed.has(j.id)||f.salary&&!j.compensation||f.batch&&!(j.graduation_batches||[]).includes(Number(f.batch))||f.offcampus&&j.off_campus!==true||f.visa&&j.visa_sponsorship!==true||f.since&&!(Date.parse(j.first_seen)>f.since)||f.savedOnly&&!saved.has(j.id)||f.watchedOnly&&!watched.has(j.company))return null;
  const title=lower(j.title),company=lower(j.company),hay=[j.title,j.company,j.location,j.location_search,j.department,j.level,j.work_mode,...(j.skills||[])].map(lower).join(" ");
  const match=t=>alternatives(t).some(x=>locationTerms.has(lower(x))?locationMatches(j.location_search||j.location,x):hay.includes(x));
  if(negative.some(match)||!positive.some(g=>g.every(match)))return null;
  let rank=title===phrase?1000:title.startsWith(phrase)?100:0;
  for(const term of positive.flat()){const t=term.replace(/^"|"$/g,"");rank+=title.includes(t)?20:company.includes(t)?8:2}
  return f.sort==="title"?[title]:f.sort==="new"?[j.posted_at||"",j.last_seen||""]:f.sort==="seen"?[j.last_seen||""]:f.sort==="relevance"&&phrase?[rank,j.first_seen||""]:[j.first_seen||""];
 };
}
function compare(a,b,sort){
 for(let i=0;i<a.k.length;i++){if(a.k[i]===b.k[i])continue;return (a.k[i]<b.k[i]?-1:1)*(sort==="title"?1:-1)}
 return a.s-b.s||a.r-b.r;
}
let cache=new Map(),last=null,controller=null,serial=0;
async function run(m,post){
 const id=++serial;if(controller)controller.abort();controller=new AbortController();const signal=controller.signal;
 const index=m.index,f=m.filters;
 const get=async url=>{
  if(!urlOK(url))throw Error("Invalid catalog URL");
  if(cache.has(url)){const hit=cache.get(url);cache.delete(url);cache.set(url,hit);return hit}
  const response=await fetch(url,{signal});if(!response.ok)throw Error("Catalog shard unavailable");
  const value=await response.json();cache.set(url,value);while(cache.size>12)cache.delete(cache.keys().next().value);return value;
 };
 const getRows=async s=>{const rows=await get(index.files[s]);if(!Array.isArray(rows)||rows.length!==Math.min(500,index.count-s*500))throw Error("Invalid catalog shard");return rows};
 const getSearchRows=async s=>{
  if(!index.search?.records)return getRows(s);
  const rows=await get(index.search.records[s]),fields=index.search.fields;
  if(!Array.isArray(fields)||!Array.isArray(rows)||rows.length!==Math.min(500,index.count-s*500))throw Error("Invalid compact catalog shard");
  return rows.map(row=>Object.fromEntries(fields.map((k,i)=>[k,row[i]])));
 };
 const key=JSON.stringify([index.generated_at,index.files[0],f]);
 const simple=!f.q&&!f.location&&!f.skill&&!f.company.length&&!f.kind.length&&!f.mode.length&&!f.level.length&&!f.age&&!f.postedAge&&!f.unapplied&&!f.unviewed&&!f.salary&&!f.batch&&!f.offcampus&&!f.visa&&!f.since&&!f.savedOnly&&!f.watchedOnly&&!f.hidden.length&&(f.sort==="relevance"||f.sort==="discovery")&&Date.parse(index.oldest_seen)>=f.now-72*3600000;
 let total,rows=[],page;
 if(simple){
  total=index.count;page=Math.min(m.page,Math.max(0,Math.ceil(total/20)-1));
  const offset=page*20;
  if(total){const s=Math.floor(offset/500);rows=(await getRows(s)).slice(offset%500,offset%500+20)}
 }else{
  if(!last||last.key!==key){
   const match=matcher(f),hits=[];
   if(f.savedOnly){
    for(const j of m.savedRows||[]){const k=match(j);if(k!==null)hits.push({s:-1,r:hits.length,k,j})}
   }else{
    const shards=await candidates(index,f,get);
    for(let offset=0;offset<shards.length;offset+=4){
     if(id!==serial)return;
     const batch=shards.slice(offset,offset+4),parts=await Promise.all(batch.map(getSearchRows));
     for(let i=0;i<parts.length;i++)for(let r=0;r<parts[i].length;r++){const k=match(parts[i][r]);if(k!==null)hits.push({s:batch[i],r,k})}
     if(offset%32===0)post({type:"progress",key:m.key,done:Math.min(offset+4,shards.length),total:shards.length});
    }
   }
   hits.sort((a,b)=>compare(a,b,f.sort));
   if(id!==serial)return;
   last={key,hits};
  }
  total=last.hits.length;page=Math.min(m.page,Math.max(0,Math.ceil(total/20)-1));
  const selected=last.hits.slice(page*20,page*20+20),parts=new Map();
  await Promise.all([...new Set(selected.filter(x=>x.s>=0).map(x=>x.s))].map(async s=>parts.set(s,await getRows(s))));
  rows=selected.map(x=>x.s<0?x.j:parts.get(x.s)[x.r]);
 }
 if(id===serial)post({type:"result",key:m.key,rows,total,page});
}
if(typeof self!=="undefined")self.onmessage=({data:m})=>{
 if(m.type!=="catalog")return;
 run(m,x=>self.postMessage(x)).catch(e=>{if(e.name!=="AbortError")self.postMessage({type:"error",key:m.key,message:String(e.message||e)})});
};
if(typeof module!=="undefined")module.exports={groups,grams,bucket,candidates,matcher,compare,run,locationMatches};

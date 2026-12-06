const $=id=>document.getElementById(id);
const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key)||"null")??fallback}catch{return fallback}};
const put=(key,val)=>{try{localStorage.setItem(key,JSON.stringify(val))}catch{}};
const demo=$("results")?.dataset.feed==="/data/demo.json";
const prefix=demo?"openapply.demo.":"openapply.";
const saved=read(prefix+"saved.v1",{}), watched=read(prefix+"watch.v1",[]), searches=read(prefix+"searches.v1",[]);
const el=(tag,text="",cls="")=>{const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n};
const button=(text,cb,cls="secondary")=>{const b=el("button",text,cls);b.type="button";b.addEventListener("click",cb);return b};
const link=(text,url,cls="")=>{const a=el("a",text,cls);try{const u=new URL(url,location.origin);if(u.protocol==="https:"||u.origin===location.origin)a.href=u.href}catch{}a.rel="noopener noreferrer";return a};
const recent=j=>j.demo||Date.parse(j.last_seen)>=Date.now()-72*3600000;
for(const card of document.querySelectorAll("[data-seen]"))if(!recent({last_seen:card.dataset.seen}))card.hidden=true;
if($("match")){$("match").addEventListener("click",()=>{const tokens=t=>new Set(t.toLowerCase().match(/[a-z][a-z0-9+#.]{2,}/g)||[]);const resume=tokens($("resume").value),jd=[...tokens($("jd").value)].filter(x=>!["the","and","for","with","that","you","your","are","will","our","have","from","this"].includes(x));const missing=jd.filter(x=>!resume.has(x));$("match-output").textContent=jd.length?Math.round((jd.length-missing.length)/jd.length*100)+"% keyword overlap. Missing terms: "+(missing.slice(0,30).join(", ")||"none")+". This is not an ATS score.":"Enter a job description."});$("salary-calc").addEventListener("click",()=>{const a=Number($("annual").value),h=Number($("hours").value);$("salary-output").textContent=$("annual").value&&a>=0&&h>=1&&h<=168?"Monthly gross: "+(a/12).toFixed(2)+" · Hourly gross: "+(a/(h*52)).toFixed(2)+" (same currency, before deductions)":"Enter a nonnegative annual amount and valid weekly hours."})}
if($("results")){
let jobs=[],filtered=[],page=0,selected=new Set();
const ids=["query","location","mode","kind","company","level","skill","age","salary","saved","watched","sort"];
const params=new URLSearchParams(location.search);
const checkbox=id=>$(id).type==="checkbox";
function applyParams(p){for(const id of ids){const v=p.get(id==="query"?"q":id);if(checkbox(id))$(id).checked=v==="1";else if($(id).tagName!=="SELECT"||[...$(id).options].some(o=>o.value===v))$(id).value=v|| (id==="sort"?"new":"");else $(id).value=id==="sort"?"new":""}}
function query(){const p=new URLSearchParams();for(const id of ids){const v=checkbox(id)?($(id).checked?"1":""):$(id).value;if(v&&!(id==="sort"&&v==="new"))p.set(id==="query"?"q":id,v)}return p}
function change(){page=0;const q=query();history.replaceState(null,"",location.pathname+(q.size?"?"+q:""));render()}
function chip(text){return el("span",text,"chip")}
function workspace(){
 $("saved-count").textContent=Object.keys(saved).length;
 $("searches").replaceChildren();for(const s of searches){const row=el("div","","mini-row");row.append(link(s.label,location.pathname+"?"+s.query),button("Remove",()=>{searches.splice(searches.indexOf(s),1);put(prefix+"searches.v1",searches);workspace()},"text-button"));$("searches").append(row)}if(!searches.length)$("searches").append(el("p","Save a filter combination to return later.","small muted"));
 $("watchlist").replaceChildren();for(const c of watched){const row=el("div","","mini-row");row.append(el("span",c),button("Remove",()=>{watched.splice(watched.indexOf(c),1);put(prefix+"watch.v1",watched);render()},"text-button"));$("watchlist").append(row)}if(!watched.length)$("watchlist").append(el("p","Watch employers from job cards.","small muted"));
}
function render(){
 const words=$("query").value.toLowerCase().trim().split(/\s+/).filter(Boolean), loc=$("location").value.toLowerCase().trim(),skill=$("skill").value.toLowerCase().trim(),age=Number($("age").value);
 filtered=jobs.filter(j=>recent(j)&&(!loc||(j.location||"").toLowerCase().includes(loc))&&(!$("company").value||j.company===$("company").value)&&(!$("kind").value||j.employment_type===$("kind").value)&&(!$("mode").value||(j.work_mode||"Unknown")===$("mode").value)&&(!$("level").value||(j.level||"Unknown")===$("level").value)&&(!skill||(j.skills||[]).join(" ").toLowerCase().includes(skill)||j.title.toLowerCase().includes(skill))&&(!age||(j.first_seen&&Date.parse(j.first_seen)>=Date.now()-age*3600000))&&(!$("salary").checked||j.compensation)&&(!$("saved").checked||saved[j.id])&&(!$("watched").checked||watched.includes(j.company))&&words.every(w=>[j.title,j.company,j.location,j.department,...(j.skills||[])].join(" ").toLowerCase().includes(w)));
 if($("sort").value==="title")filtered.sort((a,b)=>a.title.localeCompare(b.title));if($("sort").value==="seen")filtered.sort((a,b)=>b.last_seen.localeCompare(a.last_seen));if($("sort").value==="discovery"||location.pathname==="/radar/")filtered.sort((a,b)=>(b.first_seen||"").localeCompare(a.first_seen||""));
 const pages=Math.max(1,Math.ceil(filtered.length/20));page=Math.min(page,pages-1);$("status").textContent=filtered.length.toLocaleString()+" "+(demo?"demo":"matching")+" jobs";$("page").textContent=(page+1)+" / "+pages;$("prev").disabled=page===0;$("next").disabled=page+1>=pages;$("results").replaceChildren();
 if(!filtered.length){const empty=el("div","","empty");empty.append(el("h3","No matching opportunities"),el("p","Try clearing filters or returning after the next snapshot."),button("Clear filters",reset));$("results").append(empty)}
 for(const j of filtered.slice(page*20,page*20+20)){
 const card=el("article","","job"),mark=el("div",j.company.slice(0,2).toUpperCase(),"mark");mark.setAttribute("aria-hidden","true");const content=el("div"),heading=el("h3");heading.append(j.demo?el("span",j.title):link(j.title,j.detail||j.url));const meta=el("div","","chips");for(const x of [j.location||"Location not specified",j.employment_type||"Type not specified",j.work_mode||"Workplace not specified",j.level||"Experience not specified",j.compensation||"Pay not specified"])meta.append(chip(x));const skill=el("div","","chips");for(const s of j.skills||[])skill.append(chip(s));content.append(el("p",(j.demo?"DEMO · ":"")+j.company,"company"),heading,meta,skill,el("p","Discovered: "+(j.first_seen?j.first_seen.slice(0,10):"Unknown")+" · Posted: "+(j.posted_at||"Not specified")+" · Last observed: "+j.last_seen.slice(0,10),"small muted"));
 const actions=el("div","","actions");if(j.demo){const b=button("Demo only",()=>{},"secondary");b.disabled=true;actions.append(b)}else actions.append(link("Apply on employer site ↗",j.url,"apply primary"));
 const b=button(saved[j.id]?"Saved ✓":"Save job",()=>{if(saved[j.id])delete saved[j.id];else saved[j.id]="saved";put(prefix+"saved.v1",saved);render();document.getElementById("save-"+j.id)?.focus()});b.id="save-"+j.id;b.setAttribute("aria-pressed",String(Boolean(saved[j.id])));actions.append(b);
 const w=button(watched.includes(j.company)?"Watching ✓":"Watch company",()=>{const i=watched.indexOf(j.company);if(i>=0)watched.splice(i,1);else watched.push(j.company);put(prefix+"watch.v1",watched);render();document.getElementById("watch-"+j.id)?.focus()});w.id="watch-"+j.id;w.setAttribute("aria-pressed",String(watched.includes(j.company)));actions.append(w);
 if(saved[j.id]){const s=el("select");s.setAttribute("aria-label","Application status for "+j.title);for(const v of ["saved","applied","interview","offer","rejected"]){const o=el("option",v);o.value=v;s.append(o)}s.value=saved[j.id];s.addEventListener("change",()=>{saved[j.id]=s.value;put(prefix+"saved.v1",saved)});actions.append(s)}
 const check=el("label"," Compare","check"),input=el("input");input.type="checkbox";input.checked=selected.has(j.id);input.disabled=selected.size>=3&&!input.checked;input.setAttribute("aria-label","Compare "+j.title);input.addEventListener("change",()=>{if(input.checked)selected.add(j.id);else selected.delete(j.id);render();document.getElementById("compare-"+j.id)?.focus()});input.id="compare-"+j.id;check.prepend(input);actions.append(check);card.append(mark,content,actions);$("results").append(card)
 }
 $("compare").textContent="Compare ("+selected.size+")";$("compare").disabled=selected.size<2;workspace()
}
function reset(){applyParams(new URLSearchParams());change()}
$("reset").addEventListener("click",reset);
$("prev").addEventListener("click",()=>{page--;render();$("status").scrollIntoView({block:"center"})});$("next").addEventListener("click",()=>{page++;render();$("status").scrollIntoView({block:"center"})});
$("save-search").addEventListener("click",()=>{const q=query().toString();if(!searches.some(s=>s.query===q)){searches.push({query:q,label:$("query").value||$("location").value||$("kind").value||"Search "+(searches.length+1)});put(prefix+"searches.v1",searches)}workspace()});
$("share-search").addEventListener("click",async()=>{try{await navigator.clipboard.writeText(location.href);$("status").textContent="Search link copied."}catch{$("status").textContent="Copy this page's URL from your address bar."}});
$("compare").addEventListener("click",()=>{const c=$("compare-content");c.replaceChildren();const table=el("table");for(const j of jobs.filter(j=>selected.has(j.id))){const tr=el("tr");for(const value of [j.title,j.company,j.location||"Unknown",j.work_mode||"Unknown",j.compensation||"Not specified"])tr.append(el("td",value));table.append(tr)}c.append(table);$("comparison").showModal()});$("close-compare").addEventListener("click",()=>$("comparison").close());
$("export").addEventListener("click",()=>{const cell=v=>'"'+String(v??"").replace(/^[\s]*[=+\-@]/,"'$&").replaceAll('"','""')+'"';const keys=["title","company","location","employment_type","work_mode","compensation","posted_at","first_seen","url","demo"];const csv=[keys.join(","),...filtered.map(j=>keys.map(k=>cell(j[k])).join(","))].join("\r\n");const u=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));const a=el("a");a.href=u;a.download=demo?"demo-jobs.csv":"openapply-jobs.csv";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)});
for(const b of document.querySelectorAll("[data-age]"))b.addEventListener("click",()=>{$("age").value=b.dataset.age;change()});
for(const b of document.querySelectorAll("[data-quick]"))b.addEventListener("click",()=>{const k=b.dataset.quick;if(k==="internship")$("kind").value=[...$("kind").options].find(o=>o.value.toLowerCase().includes("intern"))?.value||"";if(k==="entry")$("level").value="Entry level";if(k==="remote")$("mode").value="Remote";if(k==="india")$("location").value="India";if(k==="today")$("age").value="24";change()});
try{
 const get=async url=>{const r=await fetch(url);if(!r.ok)throw Error("snapshot unavailable");return r.json()};
 const index=await get($("results").dataset.feed);
 if(demo)jobs=index;else{if(!Number.isInteger(index.shards)||index.shards<0||index.shards>1000)throw Error("invalid index");for(let i=0;i<index.shards;i+=4)jobs.push(...(await Promise.all(Array.from({length:Math.min(4,index.shards-i)},(_,n)=>get("/data/jobs-"+(i+n)+".json")))).flat())}
 for(const [id,key] of [["company","company"],["kind","employment_type"]])for(const v of [...new Set(jobs.map(j=>j[key]).filter(Boolean))].sort()){const o=el("option",v);o.value=v;$(id).append(o)}
 applyParams(params);if(location.pathname==="/radar/"&&!params.has("sort"))$("sort").value="discovery";for(const id of ids)$(id).addEventListener($(id).tagName==="INPUT"&&!checkbox(id)?"input":"change",change);render()
}catch{$("status").textContent="Interactive search unavailable. Showing the initial snapshot."}
}

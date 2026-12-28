const $=id=>document.getElementById(id);
const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key)||"null")??fallback}catch{return fallback}};
const put=(key,val)=>{try{localStorage.setItem(key,JSON.stringify(val))}catch{}};
const demo=$("results")?.dataset.demo==="1";
const scope=$("results")?.dataset.scope||"";
const prefix=demo?"openapply.demo.":"openapply.";
const applicationStore=window.OpenApplyWorkspace.open(prefix);applicationStore.load();
const saved=read(prefix+"saved.v1",{}), savedRecords=read(prefix+"savedRecords.v1",{}), watched=read(prefix+"watch.v1",[]), searches=read(prefix+"searches.v1",[]);
const el=(tag,text="",cls="")=>{const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n};
const button=(text,cb,cls="secondary")=>{const b=el("button",text,cls);b.type="button";b.addEventListener("click",cb);return b};
const link=(text,url,cls="")=>{const a=el("a",text,cls);try{const u=new URL(url,location.origin);if(u.protocol==="https:"||u.origin===location.origin)a.href=u.href}catch{}a.rel="noopener noreferrer";if(a.href&&new URL(a.href).origin!==location.origin)a.target="_blank";return a};
const recent=j=>j.demo||Date.parse(j.last_seen)>=Date.now()-72*3600000;
const locationText=x=>" "+String(x||"").toLowerCase().normalize("NFKD").replace(/[\\u0300-\\u036f]/g,"").replace(/[^a-z0-9]+/g," ").trim()+" ";
const locationMatches=(value,query)=>locationText(value).includes(locationText(query));
for(const card of document.querySelectorAll("[data-seen]"))if(!recent({last_seen:card.dataset.seen}))card.hidden=true;
if($("match")){$("match").addEventListener("click",()=>{const tokens=t=>new Set(t.toLowerCase().match(/[a-z][a-z0-9+#.]{2,}/g)||[]);const resume=tokens($("resume").value),jd=[...tokens($("jd").value)].filter(x=>!["the","and","for","with","that","you","your","are","will","our","have","from","this"].includes(x));const missing=jd.filter(x=>!resume.has(x));$("match-output").textContent=jd.length?Math.round((jd.length-missing.length)/jd.length*100)+"% keyword overlap. Missing terms: "+(missing.slice(0,30).join(", ")||"none")+". This is not an ATS score.":"Enter a job description."});}if($("salary-calc")){$("salary-calc").addEventListener("click",()=>{const a=Number($("annual").value),h=Number($("hours").value);$("salary-output").textContent=$("annual").value&&a>=0&&h>=1&&h<=168?"Monthly gross: "+(a/12).toFixed(2)+" · Hourly gross: "+(a/(h*52)).toFixed(2)+" (same currency, before deductions)":"Enter a nonnegative annual amount and valid weekly hours."})}
if($("ctc-calc"))$("ctc-calc").addEventListener("click",()=>{const fields=["ctc","ctc-employer","ctc-bonus","ctc-deduct"],a=fields.map(id=>Number($(id).value));const net=a[0]-a[1]-a[2]-a[3];$("ctc-output").textContent=$("ctc").value&&a.every(n=>Number.isFinite(n)&&n>=0)&&net>=0?"Estimated monthly take-home: ₹"+(net/12).toLocaleString("en-IN",{maximumFractionDigits:2}):"Enter valid amounts; deductions cannot exceed CTC."});
if($("results")){
let jobs=[],filtered=[],page=0,selected=new Set(),selectedRecords=new Map();
let catalog=null,catalogIndex=null,catalogResult=null,catalogPending="",catalogTotal=0,catalogClock=Date.now();
let worker=null,revision=0,answerKey="",pendingKey="",scores={};try{worker=new Worker($("results").dataset.worker)}catch{}
const indexJobs=rows=>{if(worker){worker.postMessage({type:"add",jobs:rows});revision++}};
if(worker){worker.onmessage=({data:m})=>{if(m.key!==pendingKey)return;answerKey=m.key;scores=m.scores;pendingKey="";render()};worker.onerror=()=>{worker.terminate();worker=null;render()}}
const ids=["query","location","mode","kind","company","level","skill","batch","age","posted-age","salary","offcampus","visa","unapplied","unviewed","saved","watched","sort"];
const previousVisit=read(prefix+"lastVisit.v1",null);let sinceVisit=false,loading=false,totalExpected=0,windowLabel="";
const params=new URLSearchParams(location.search);if(!demo&&!params.size){try{const loc=localStorage.getItem("openapply.defaultLocation"),sort=localStorage.getItem("openapply.defaultSort");if(loc)params.set("location",loc);if(["relevance","new","discovery","seen","title"].includes(sort))params.set("sort",sort)}catch{}}page=Math.max(0,Math.min(100000,Math.trunc(Number(params.get("page")||1)-1)))||0;
function rememberPage(){const q=query();if(page>0)q.set("page",String(page+1));if(currentId&&!demo)q.set("job",currentId);history.replaceState(null,"",location.pathname+(q.size?"?"+q:""))}
const hiddenJobs=new Set(read(prefix+"hidden.v1",[])),seenJobs=new Set(read(prefix+"viewed.v1",[]));let timer;const debounce=()=>{clearTimeout(timer);if(!$("query").value.trim()){pendingKey="";answerKey="";change()}else timer=setTimeout(change,140)};
document.addEventListener("keydown",ev=>{if((ev.key==="/"&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName))||((ev.ctrlKey||ev.metaKey)&&ev.key.toLowerCase()==="k")){ev.preventDefault();$("query").focus()}});
const checkbox=id=>$(id).type==="checkbox",multi=id=>$(id).multiple===true;
const values=id=>multi(id)?[...$(id).selectedOptions].map(o=>o.value).filter(Boolean):[$(id).value].filter(Boolean);
const matches=(id,v)=>!values(id).length||values(id).includes(v);
const clear=id=>{if(checkbox(id))$(id).checked=false;else if(multi(id))for(const o of $(id).options)o.selected=false;else $(id).value=""};
let currentId=params.get("job")||"", currentJob=null, detailSequence=0;const desktop=matchMedia("(min-width: 1000px)"), detailCache=new Map();
function applyParams(p){for(const id of ids){const v=p.get(id==="query"?"q":id);if(multi(id)){const set=p.getAll(id);for(const o of $(id).options)o.selected=set.includes(o.value)&&Boolean(o.value);continue}if(checkbox(id))$(id).checked=v==="1";else if($(id).tagName!=="SELECT"||[...$(id).options].some(o=>o.value===v))$(id).value=v|| (id==="sort"?"relevance":"");else $(id).value=id==="sort"?"relevance":""}}
function query(){const p=new URLSearchParams();for(const id of ids){if(multi(id)){for(const v of values(id))p.append(id,v);continue}const v=checkbox(id)?($(id).checked?"1":""):$(id).value;if(v&&!(id==="sort"&&v==="relevance"))p.set(id==="query"?"q":id,v)}return p}
function change(){clearTimeout(timer);page=0;rememberPage();render()}
function suggestions(id,items){const list=$(id);if(!list)return;const existing=new Set([...list.options].map(o=>o.value));for(const v of items){if(typeof v!=="string"||!v||existing.has(v)||existing.size>=600)continue;const o=el("option");o.value=v;list.append(o);existing.add(v)}}
function recentSearches(){const root=$("recent-searches");if(!root)return;root.replaceChildren();const recent=read(prefix+"recentQueries.v1",[]);if(!recent.length)return;root.append(el("span","Recent searches","muted"));for(const value of recent)root.append(button(value,()=>{$("query").value=value;change()},"secondary"));root.append(button("Clear",()=>{put(prefix+"recentQueries.v1",[]);recentSearches()},"text-button"))}
$("query").addEventListener("search",()=>{clearTimeout(timer);change()});
$("query").addEventListener("keydown",ev=>{if(ev.key==="Enter"){const v=$("query").value.trim().slice(0,120);if(v){put(prefix+"recentQueries.v1",[v,...read(prefix+"recentQueries.v1",[]).filter(x=>x!==v)].slice(0,5));recentSearches()}clearTimeout(timer);change()}});recentSearches();
function chip(text){return el("span",text,"chip")}
function workspace(){
 $("save-search").setAttribute("aria-checked",String(searches.some(s=>s.query===query().toString())));
 $("saved-count").textContent=Object.keys(saved).length;
 $("searches").replaceChildren();for(const s of searches){const row=el("div","","mini-row");row.append(link(s.label,location.pathname+"?"+s.query),button("Remove",()=>{searches.splice(searches.indexOf(s),1);put(prefix+"searches.v1",searches);workspace()},"text-button"));$("searches").append(row)}if(!searches.length)$("searches").append(el("p","Save a filter combination to return later.","small muted"));
 $("watchlist").replaceChildren();for(const c of watched){const row=el("div","","mini-row");row.append(el("span",c),button("Remove",()=>{watched.splice(watched.indexOf(c),1);put(prefix+"watch.v1",watched);render()},"text-button"));$("watchlist").append(row)}if(!watched.length)$("watchlist").append(el("p","Watch employers from job cards.","small muted"));
}
function near(a,b){if(Math.abs(a.length-b.length)>1||a.length<5)return false;let i=0,j=0,errors=0;while(i<a.length&&j<b.length){if(a[i]===b[j]){i++;j++;continue}if(++errors>1)return false;if(a.length>=b.length)i++;if(b.length>=a.length)j++}return errors+(a.length-i)+(b.length-j)<=1}
function render(){
 syncFilterOptions();
 const applications=applicationStore.load().status;
 if(catalogIndex){
  const filters={q:$("query").value,location:$("location").value,skill:$("skill").value,company:values("company"),kind:values("kind"),mode:values("mode"),level:values("level"),age:Number($("age").value),postedAge:Number($("posted-age").value),unapplied:$("unapplied").checked,unviewed:$("unviewed").checked,salary:$("salary").checked,batch:$("batch").value,offcampus:$("offcampus").checked,visa:$("visa").checked,since:sinceVisit?previousVisit:0,savedOnly:$("saved").checked,watchedOnly:$("watched").checked,hidden:[...hiddenJobs],viewed:$("unviewed").checked?[...seenJobs]:[],saved:$("saved").checked?Object.keys(saved):[],watched:$("watched").checked?watched:[],applied:$("unapplied").checked?Object.entries(applicationStore.load().status).filter(([,v])=>!["saved","ready"].includes(v)).map(([k])=>k):[],sort:$("sort").value,scope,now:catalogClock};
  const key=JSON.stringify([page,filters]);
  if(!catalogResult||catalogResult.key!==key){if(catalogPending!==key){catalogPending=key;catalog.postMessage({type:"catalog",key,index:catalogIndex,filters,page,savedRows:filters.savedOnly?Object.values(savedRecords):[]});$("status").textContent="Searching the complete catalog…";$("next").disabled=true;$("prev").disabled=true;}return}
  filtered=catalogResult.rows;jobs=filtered;catalogTotal=catalogResult.total;page=catalogResult.page;
 }else{
 const raw=$("query").value.trim(),key=revision+"|"+raw;if(worker&&raw&&answerKey!==key){if(pendingKey!==key){pendingKey=key;worker.postMessage({type:"search",query:raw,key});$("status").textContent="Searching opportunities…"}return}if(!raw)pendingKey="";
 const phrase=$("query").value.toLowerCase().trim(),words=phrase.split(/\s+/).filter(Boolean), loc=$("location").value.toLowerCase().trim(),skill=$("skill").value.toLowerCase().trim(),age=Number($("age").value);
 const activeIds=new Set(jobs.map(j=>j.id));
 const pool=$("saved").checked?[...jobs,...Object.values(savedRecords).filter(j=>!activeIds.has(j.id)&&saved[j.id])]:jobs;
 filtered=pool.filter(j=>!hiddenJobs.has(j.id)&&(scope!=="internship"||j.is_internship===true)&&(recent(j)||($("saved").checked&&saved[j.id]))&&(!loc||locationMatches(j.location_search||j.location,loc))&&matches("company",j.company)&&matches("kind",j.employment_type)&&matches("mode",j.work_mode||"Unknown")&&matches("level",j.level||"Unknown")&&(!skill||(j.skills||[]).join(" ").toLowerCase().includes(skill)||j.title.toLowerCase().includes(skill))&&(!age||(j.first_seen&&Date.parse(j.first_seen)>=Date.now()-age*3600000))&&(!Number($("posted-age").value)||(j.posted_date_verified===true&&Date.parse(j.posted_at)>=Date.parse(new Date().toISOString().slice(0,10))- (Number($("posted-age").value)-1)*86400000))&&(!$("unapplied").checked||!applications[j.id]||["saved","ready"].includes(applications[j.id]))&&(!$("unviewed").checked||!seenJobs.has(j.id))&&(!$("salary").checked||j.compensation)&&(!$("batch").value||(j.graduation_batches||[]).includes(Number($("batch").value)))&&(!$("offcampus").checked||j.off_campus===true)&&(!$("visa").checked||j.visa_sponsorship===true)&&(!sinceVisit||(previousVisit&&Date.parse(j.first_seen)>previousVisit))&&(!$("saved").checked||saved[j.id])&&(!$("watched").checked||watched.includes(j.company))&&(worker&&phrase?Object.hasOwn(scores,j.id):words.every(w=>{const hay=[j.title,j.company,j.location,j.department,...(j.skills||[])].join(" ").toLowerCase();return hay.includes(w)||(w.length>=5&&hay.split(/[^a-z0-9+#]+/).some(t=>near(w,t)))})));
 if($("sort").value==="relevance"&&words.length){const score=j=> (j.title.toLowerCase()===phrase?1000:j.title.toLowerCase().startsWith(phrase)?100:j.title.toLowerCase().includes(phrase)?40:0)+words.reduce((n,w)=>n+(j.title.toLowerCase()===w?100:j.title.toLowerCase().startsWith(w)?20:j.title.toLowerCase().includes(w)?10:0)+(j.company.toLowerCase().includes(w)?5:0)+((j.skills||[]).some(s=>s.toLowerCase()===w)?7:0),0);filtered.sort((a,b)=>worker?(scores[b.id]||0)-(scores[a.id]||0):score(b)-score(a))}if($("sort").value==="relevance"&&!words.length)filtered.sort((a,b)=>(b.first_seen||"").localeCompare(a.first_seen||""));if($("sort").value==="new")filtered.sort((a,b)=>(b.posted_at||"").localeCompare(a.posted_at||"")||b.last_seen.localeCompare(a.last_seen));if($("sort").value==="title")filtered.sort((a,b)=>a.title.localeCompare(b.title));if($("sort").value==="seen")filtered.sort((a,b)=>b.last_seen.localeCompare(a.last_seen));if($("sort").value==="discovery")filtered.sort((a,b)=>(b.first_seen||"").localeCompare(a.first_seen||""));
 }
 suggestions("query-suggestions",filtered.flatMap(j=>[j.title,j.company,...(j.skills||[])]).slice(0,500));suggestions("location-suggestions",filtered.map(j=>j.city||j.location).slice(0,500));
 const active=$("active-filters");active.replaceChildren();$("restore-hidden").hidden=!hiddenJobs.size;
 for(const id of ids){if(id==="sort")continue;const v=checkbox(id)?($(id).checked?"Yes":""):values(id).join(", ");if(!v)continue;const label={query:"Search",location:"Location",mode:"Workplace",kind:"Employment",company:"Company",level:"Experience",skill:"Skill",batch:"Graduation batch",offcampus:"Off-campus",visa:"Visa sponsorship",age:"Discovered within","posted-age":"Employer date",unapplied:"Not yet applied",unviewed:"Not yet viewed",salary:"Pay disclosed",saved:"Saved only",watched:"Watched only"}[id];const b=button(label+": "+(id==="age"?v+"h":v)+" ×",()=>{clear(id);change();$("query").focus()},"filter-chip");b.setAttribute("aria-label","Remove "+label+" filter");active.append(b)}
 if(active.childElementCount){active.append(button("Clear all filters",reset,"text-button"))}
 const count=ids.filter(id=>id!=="sort"&&id!=="query"&&id!=="location"&&(checkbox(id)?$(id).checked:values(id).length)).length;
 const filterLabel=$("filter-toggle");let countLabel=filterLabel.querySelector(".filter-count");if(!countLabel){countLabel=el("span","","filter-count");filterLabel.append(countLabel)}countLabel.textContent=count?" ("+count+")":"";
 const matchCount=catalogIndex?catalogTotal:filtered.length;const pageRows=catalogIndex?filtered:filtered.slice(page*20,page*20+20);const pages=Math.max(1,Math.ceil(matchCount/20));if(!loading)page=Math.min(page,pages-1);$("status").textContent=matchCount.toLocaleString()+" "+(demo?"demo":"matching")+" jobs"+(loading?" · Loading "+jobs.length.toLocaleString()+" / "+totalExpected.toLocaleString():"")+(windowLabel?" · "+windowLabel:"");$("page").textContent=(page+1)+" / "+pages;$("prev").disabled=page===0;$("next").disabled=page+1>=pages;$("results").replaceChildren();
 if(!filtered.length){const empty=el("div","","empty");empty.append(el("h3","No matching opportunities"),el("p","Try clearing filters or returning after the next snapshot."),button("Clear filters",reset));$("results").append(empty)}
 for(const j of pageRows){
 const card=el("article","","job");card.dataset.jobId=j.id;card.classList.toggle("selected-job",j.id===currentId);const mark=el("div",j.company.slice(0,2).toUpperCase(),"mark");mark.setAttribute("aria-hidden","true");if(/^\/immutable\/assets\/company-icons\/[a-z0-9.-]+\.[a-f0-9]{24}\.png$/.test(j.favicon_url||"")){const img=el("img");img.className="company-icon";img.src=j.favicon_url;img.alt="";img.loading="lazy";img.addEventListener("error",()=>img.remove());mark.append(img)}const content=el("div"),heading=el("h3");const titleButton=button(j.title,()=>showPreview(j),"job-title-button");titleButton.setAttribute("aria-label","View "+j.title);heading.append(titleButton);const meta=el("div","","chips");for(const x of [...new Set([j.location,j.employment_type,j.work_mode,j.level,j.compensation].filter(x=>x&&x!=="Unknown"))])meta.append(chip(x));const skill=el("div","","chips");for(const s of (j.skills||[]).slice(0,4))skill.append(chip(s));content.append(el("p",(j.demo?"DEMO · ":"")+j.company,"company"),heading,meta,skill,el("p","Discovered "+relative(j.first_seen)+(j.posted_date_verified&&j.posted_at?" · Posted "+j.posted_at:""),"small muted"));
 const actions=el("div","","actions");actions.append(button("View opportunity",()=>showPreview(j),"preview-trigger"));if(seenJobs.has(j.id))content.append(el("p","Viewed","small muted"));if(applications[j.id]&&applications[j.id]!=="saved")content.append(el("p","Application: "+applications[j.id],"small muted"));if(j.demo){const b=button("Demo only",()=>{},"secondary");b.disabled=true;actions.append(b)}else if(!recent(j)){actions.append(el("p","Not in recent snapshot. Availability unknown.","small muted"),link("Check employer ↗",j.url,"secondary"))}else actions.append(link("Apply on employer site ↗",j.url,"apply primary"));
 const b=button(saved[j.id]?"Saved ✓":"Save job",()=>{if(saved[j.id]){delete saved[j.id];delete savedRecords[j.id]}else{saved[j.id]="saved";savedRecords[j.id]=j;try{applicationStore.track(j)}catch{alert("Application storage unavailable")}}put(prefix+"saved.v1",saved);put(prefix+"savedRecords.v1",savedRecords);render();document.getElementById("save-"+j.id)?.focus()});b.id="save-"+j.id;b.setAttribute("aria-pressed",String(Boolean(saved[j.id])));b.classList.add("save-action");b.title=saved[j.id]?"Remove saved job":"Save job";actions.append(b);
 const w=button(watched.includes(j.company)?"Watching ✓":"Watch company",()=>{const i=watched.indexOf(j.company);if(i>=0)watched.splice(i,1);else watched.push(j.company);put(prefix+"watch.v1",watched);render();document.getElementById("watch-"+j.id)?.focus()});w.id="watch-"+j.id;w.setAttribute("aria-pressed",String(watched.includes(j.company)));const more=el("details","","card-more");more.append(el("summary","More"),w);if(!j.demo){more.append(button("Share ↗",async()=>{const url=new URL(j.detail||j.url,location.origin).href;try{if(navigator.share)await navigator.share({title:j.title+" at "+j.company,url});else await navigator.clipboard.writeText(url)}catch{}}));}
 if(applications[j.id]){const s=el("select");s.setAttribute("aria-label","Application status for "+j.title);for(const v of ["saved","ready","applied","assessment","interview","offer","closed","rejected","withdrawn"]){const o=el("option",v);o.value=v;s.append(o)}s.value=applications[j.id];s.addEventListener("change",()=>{try{const state=applicationStore.load();state.status[j.id]=s.value;state.records[j.id]=j;applicationStore.save(state)}catch{alert("Application storage unavailable")}});more.append(s)}
 const check=el("label"," Compare","check"),input=el("input");input.type="checkbox";input.checked=selected.has(j.id);input.disabled=selected.size>=3&&!input.checked;input.setAttribute("aria-label","Compare "+j.title);input.addEventListener("change",()=>{if(input.checked){selected.add(j.id);selectedRecords.set(j.id,j)}else{selected.delete(j.id);selectedRecords.delete(j.id)}render();document.getElementById("compare-"+j.id)?.focus()});input.id="compare-"+j.id;check.prepend(input);actions.append(check);actions.append(more);const dismiss=button("",()=>{hiddenJobs.add(j.id);put(prefix+"hidden.v1",[...hiddenJobs]);render()},"job-dismiss");dismiss.setAttribute("aria-label","Hide "+j.title);dismiss.dataset.icon="x";dismiss.title="Hide job";card.append(mark,content,actions,dismiss);card.addEventListener("click",ev=>{if(!ev.target.closest("a,button,input,select,label,summary"))showPreview(j)});$("results").append(card)
 }
 if(desktop.matches){const chosen=pageRows.find(j=>j.id===currentId)||pageRows[0];if(chosen&&(!currentJob||currentJob.id!==chosen.id))showPreview(chosen,false);else if(!chosen){currentId="";currentJob=null;detailSequence++;$("desktop-preview").replaceChildren(el("p","No matching opportunity selected.","muted"))}}
 renderSuggestions();$("filter-done").textContent="Show "+matchCount.toLocaleString()+" results";
 $("compare").textContent="Compare ("+selected.size+")";$("compare").disabled=selected.size<2;$("compare").hidden=selected.size===0;workspace()
}
function relative(value){const t=Date.parse(value);if(!Number.isFinite(t))return "date not supplied";const h=Math.max(0,Math.floor((Date.now()-t)/3600000));return h<1?"within the hour":h<24?h+"h ago":Math.floor(h/24)+"d ago"}
function showPreview(j,explicit=true){
 currentId=j.id;currentJob=j;const request=++detailSequence;
 if(explicit){seenJobs.add(j.id);put(prefix+"viewed.v1",[...seenJobs].slice(-500));rememberPage()}
 for(const c of $("results").querySelectorAll("[data-job-id]"))c.classList.toggle("selected-job",c.dataset.jobId===j.id);
 const pane=desktop.matches?$("desktop-preview"):$("preview-body");
 if(desktop.matches&&$("job-preview").open)$("job-preview").close();
 const header=el("div","","detail-header"),body=el("div","","detail-content");
 header.append(el("p",j.company,"company"),el("h2",j.title,"detail-title"),el("p",[j.location,j.employment_type,j.work_mode].filter(x=>x&&x!=="Unknown").join(" · "),"muted"));
 header.append(el("p",(j.demo?"Fictional example":"Employer-direct listing")+" · Observed "+relative(j.last_seen)+(j.posted_date_verified&&j.posted_at?" · Posted "+j.posted_at:""),"small muted"));
 const bar=el("div","","quick detail-actions");
 if(!j.demo){bar.append(link(recent(j)?"Apply on employer site ↗":"Check employer ↗",j.url,"primary"),link("Full details",j.detail||j.url,"secondary"))}
 const save=button(saved[j.id]?"Saved ✓":"Save job",()=>{const b=document.getElementById("save-"+j.id);if(b)b.click();else{if(saved[j.id]){delete saved[j.id];delete savedRecords[j.id]}else{saved[j.id]="saved";savedRecords[j.id]=j;try{applicationStore.track(j)}catch{alert("Application storage unavailable")}}put(prefix+"saved.v1",saved);put(prefix+"savedRecords.v1",savedRecords)}save.textContent=saved[j.id]?"Saved ✓":"Save job";save.setAttribute("aria-pressed",String(Boolean(saved[j.id])))});save.setAttribute("aria-pressed",String(Boolean(saved[j.id])));bar.append(save);
 bar.append(button("Track application",()=>{try{applicationStore.track(j);notice.textContent="Added to tracker."}catch{notice.textContent="Storage unavailable."}}));
 bar.append(button(watched.includes(j.company)?"Watching company":"Watch company",()=>{const i=watched.indexOf(j.company);if(i>=0)watched.splice(i,1);else watched.push(j.company);put(prefix+"watch.v1",watched);workspace();showPreview(j,false)}));
 if(!j.demo)bar.append(button("Share",async()=>{const url=new URL(j.detail||j.url,location.origin).href;try{if(navigator.share)await navigator.share({title:j.title,url});else{await navigator.clipboard.writeText(url);notice.textContent="Link copied."}}catch{notice.textContent="Share unavailable."}}));
 const menu=el("details","","detail-menu");const menuSummary=el("summary","⋯");menuSummary.setAttribute("aria-label","More job actions");menu.append(menuSummary);if(!j.demo){menu.append(link("Report this job","https://github.com/OpenApplyBot/jobs/issues/new?title="+encodeURIComponent("Listing correction: "+j.id),"secondary"),button("Copy job link",async()=>{try{await navigator.clipboard.writeText(new URL(j.detail||j.url,location.origin).href);notice.textContent="Link copied."}catch{notice.textContent="Copy unavailable."}}))}menu.append(button("Hide job",()=>{hiddenJobs.add(j.id);put(prefix+"hidden.v1",[...hiddenJobs]);if($("job-preview").open)$("job-preview").close();currentId="";currentJob=null;render()}));header.append(menu,bar);const notice=el("p","","small muted");notice.setAttribute("role","status");header.append(notice);
 if(!j.demo){const invite=el("section","","match-invite");invite.append(el("strong","How well does this job match your profile?"),el("p","Personalized resume matching is coming. Request early access or try the free keyword checker."),link("Join early access","/sign-in/","secondary"),link("Free keyword checker","/jobs/tools/resume-checker/","secondary"));body.append(invite)}
 body.append(el("h3","About this opportunity"));
 const facts=el("dl","","detail-facts");
 for(const [label,value] of [["Department",j.department],["Experience level",j.level],["Compensation",j.compensation],["Graduation batch",j.graduation_batches?.join(", ")],["Deadline",j.deadline],["Visa sponsorship",j.visa_sponsorship===true?"Explicitly disclosed":""],["Experience",j.experience_text],["Education",j.education_text]])if(value&&value!=="Unknown"){facts.append(el("dt",label),el("dd",value))}body.append(facts);
 if(j.skills?.length){body.append(el("h3","Mentioned skills"));const list=el("div","","chips");for(const skill of j.skills)list.append(chip(skill));body.append(list)}
 const description=el("div","","detail-description");body.append(el("h3","Job description"),description);
 description.textContent=j.demo?"This is an illustrative job, not an actual vacancy.":j.description_feed?"Loading employer description…":"Full description is not available for republication. Read the official employer listing for responsibilities, requirements and application instructions.";
 if(j.description_feed&&/^\/immutable\/data\/descriptions-\d+\.[a-f0-9]{24}\.json$/.test(j.description_feed)){
  let promise=detailCache.get(j.description_feed);if(!promise){promise=fetch(j.description_feed).then(r=>{if(!r.ok)throw Error();return r.json()});detailCache.set(j.description_feed,promise)}
  promise.then(data=>{if(request===detailSequence)description.textContent=data[j.id]?.description||"Read the employer listing for the description."}).catch(()=>{detailCache.delete(j.description_feed);if(request===detailSequence)description.textContent="Description unavailable. Read the employer listing."})
 }
 const terms=new Set(j.title.toLowerCase().match(/[a-z0-9+#]+/g)||[]);const similar=filtered.filter(x=>x.id!==j.id&&x.company===j.company).map(x=>({x,score:(x.title.toLowerCase().match(/[a-z0-9+#]+/g)||[]).filter(w=>w.length>3&&terms.has(w)).length*3+(x.skills||[]).filter(s=>(j.skills||[]).includes(s)).length})).filter(o=>o.score>0).sort((a,b)=>b.score-a.score).slice(0,3).map(o=>o.x);if(similar.length){body.append(el("h3","More from this employer"));for(const x of similar)body.append(button(x.title,()=>showPreview(x),"detail-related"))}
 const bottom=el("div","","quick");bottom.append(button("Hide job",()=>{hiddenJobs.add(j.id);put(prefix+"hidden.v1",[...hiddenJobs]);if($("job-preview").open)$("job-preview").close();currentId="";currentJob=null;render()}));if(!j.demo)bottom.append(link("Report incorrect listing","https://github.com/OpenApplyBot/jobs/issues/new?title="+encodeURIComponent("Listing correction: "+j.id),"secondary"));body.append(bottom);
 pane.replaceChildren(header,body);pane.scrollTop=0;if(!desktop.matches&&!$("job-preview").open)$("job-preview").showModal()
}
$("close-preview").addEventListener("click",()=>$("job-preview").close());
desktop.addEventListener("change",()=>{if(desktop.matches){if($("job-preview").open)$("job-preview").close();if(currentJob)showPreview(currentJob,false)}});
function reset(){clearTimeout(timer);sinceVisit=false;$("since-visit").setAttribute("aria-pressed","false");applyParams(new URLSearchParams());change()}
$("reset").addEventListener("click",reset);$("restore-hidden").addEventListener("click",()=>{hiddenJobs.clear();put(prefix+"hidden.v1",[]);change();$("query").focus()});
$("since-visit").addEventListener("click",()=>{if(!previousVisit){$("status").textContent="First visit — come back after the next update.";return}sinceVisit=!sinceVisit;$("since-visit").setAttribute("aria-pressed",String(sinceVisit));change()});
const drawer=$("filter-panel");
let drawerTrigger=null;
function openFilters(target,trigger){drawerTrigger=trigger||$("filter-toggle");if(!drawer.open)drawer.showModal();$("filter-toggle").setAttribute("aria-expanded","true");if(target){const field=$(target),group=field?.closest("details");if(group)group.open=true;const destination=drawer.querySelector('[data-options-for="'+target+'"]')||field;destination?.scrollIntoView({block:"nearest"});destination?.querySelector("input:not([disabled])")?.focus();if(!destination?.querySelector("input:not([disabled])"))field?.focus()}}
$("filter-toggle").addEventListener("click",()=>openFilters(null,$("filter-toggle")));
for(const btn of document.querySelectorAll("[data-filter-jump]"))btn.addEventListener("click",()=>openFilters(btn.dataset.filterJump,btn));
$("filter-close").addEventListener("click",()=>drawer.close());
$("filter-done").addEventListener("click",()=>{change();drawer.close()});
drawer.addEventListener("close",()=>{$("filter-toggle").setAttribute("aria-expanded","false");drawerTrigger?.focus()});
drawer.addEventListener("click",ev=>{if(ev.target===drawer){const r=drawer.getBoundingClientRect();if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)drawer.close()}});
const filterOptions=new Map();
function syncFilterOptions(){
 for(const id of ["mode","kind","company","level","posted-age"]){
  const sel=$(id);let wrap=filterOptions.get(id);
  if(!wrap){wrap=el("div","","filter-options");wrap.dataset.optionsFor=id;sel.after(wrap);sel.classList.add("native-filter");filterOptions.set(id,wrap)}
  const signature=[...sel.options].map(o=>o.value+"|"+o.textContent).join("\n");
  if(wrap.dataset.signature!==signature){wrap.dataset.signature=signature;wrap.replaceChildren();
   if(id==="company"){const search=el("input");search.type="search";search.placeholder="Find a company";search.setAttribute("aria-label","Find a company");wrap.append(search);search.addEventListener("input",()=>{for(const label of wrap.querySelectorAll(".filter-option"))label.hidden=!label.textContent.toLowerCase().includes(search.value.toLowerCase())})}
   const grid=el("div","","filter-option-grid");wrap.append(grid);
   for(const o of sel.options){if(sel.multiple&&!o.value)continue;const label=el("label","","filter-option"),input=el("input");input.type=sel.multiple?"checkbox":"radio";if(!sel.multiple)input.name="drawer-"+id;input.value=o.value;label.append(input,el("span",o.textContent));grid.append(label);input.addEventListener("change",()=>{if(sel.multiple)o.selected=input.checked;else sel.value=input.value;change()})}
  }
  for(const input of wrap.querySelectorAll(".filter-option input")){input.checked=[...sel.selectedOptions].some(o=>o.value===input.value);input.disabled=sel.disabled}
 }
}
function renderSuggestions(){const target=$("suggested-skills");if(!target)return;const counts=new Map();for(const j of filtered)for(const s of j.skills||[])counts.set(s,(counts.get(s)||0)+1);target.replaceChildren();for(const [skill] of [...counts].sort((a,b)=>b[1]-a[1]).slice(0,6))target.append(button(skill,()=>{$("skill").value=skill;change()},"secondary"))}

$("prev").addEventListener("click",()=>{page--;rememberPage();render();$("status").scrollIntoView({block:"center"})});$("next").addEventListener("click",()=>{page++;rememberPage();render();$("status").scrollIntoView({block:"center"})});
$("save-search").addEventListener("click",()=>{const q=query().toString();const existing=searches.findIndex(s=>s.query===q);if(existing>=0){searches.splice(existing,1);put(prefix+"searches.v1",searches)}else{searches.push({query:q,label:$("query").value||$("location").value||$("kind").value||"Search "+(searches.length+1)});put(prefix+"searches.v1",searches)}workspace()});
$("share-search").addEventListener("click",async()=>{try{await navigator.clipboard.writeText((()=>{const p=query();p.delete("saved");p.delete("watched");p.delete("unapplied");p.delete("unviewed");return location.origin+location.pathname+(p.size?"?"+p:"")})());$("status").textContent="Search link copied."}catch{$("status").textContent="Copy this page's URL from your address bar."}});
$("compare").addEventListener("click",()=>{const c=$("compare-content");c.replaceChildren();const table=el("table"),thead=el("thead"),hr=el("tr");for(const name of ["Role","Company","Location","Workplace","Pay"]){const th=el("th",name);th.scope="col";hr.append(th)}thead.append(hr);table.append(thead);for(const j of selectedRecords.values()){const tr=el("tr");for(const value of [j.title,j.company,j.location||"Unknown",j.work_mode||"Unknown",j.compensation||"Not specified"])tr.append(el("td",value));table.append(tr)}c.append(table);$("comparison").showModal()});$("close-compare").addEventListener("click",()=>$("comparison").close());
$("export").addEventListener("click",()=>{const cell=v=>'"'+String(v??"").replace(/^[\s]*[=+\-@]/,"'$&").replaceAll('"','""')+'"';const keys=["title","company","location","employment_type","work_mode","compensation","posted_at","first_seen","url","demo"];const csv=[keys.join(","),...filtered.map(j=>keys.map(k=>cell(j[k])).join(","))].join("\r\n");const u=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));const a=el("a");a.href=u;a.download=demo?"demo-jobs.csv":"openapply-jobs.csv";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)});
for(const b of document.querySelectorAll("[data-age]"))b.addEventListener("click",()=>{$("age").value=b.dataset.age;change()});
for(const b of document.querySelectorAll("[data-quick]"))b.addEventListener("click",()=>{const k=b.dataset.quick;if(k==="internship"){if(scope==="internship")return; if(![...$("kind").options].some(o=>o.value==="Internship")){const o=el("option","Internship");o.value="Internship";$("kind").append(o)}$("kind").value="Internship";}if(k==="entry")$("level").value="Entry level";if(k==="remote")$("mode").value="Remote";if(k==="india")$("location").value="India";if(k==="today")$("age").value="24";change()});
try{
 const get=async url=>{if(!/^\/immutable\/data\/[a-z0-9-]+\.[a-f0-9]{24}\.json$/.test(url))throw Error("invalid snapshot URL");const r=await fetch(url);if(!r.ok)throw Error("snapshot unavailable");return r.json()};
 const index=await get($("results").dataset.feed);
 if(demo){if(!Array.isArray(index))throw Error("invalid demo");jobs=index;indexJobs(jobs);}else{
 if(!Number.isInteger(index.shards)||index.shards<0||index.shards>4000||!Array.isArray(index.files)||index.files.length!==index.shards)throw Error("invalid index");
 loading=true;totalExpected=index.count;suggestions("query-suggestions",[...(index.suggestions?.query||[]),...(index.facets?.company||[])]);suggestions("location-suggestions",index.suggestions?.location||[]);
 for(const [id,key] of [["company","company"],["kind","employment_type"]])for(const v of [...new Set([...(index.facets?.[key]||[]),...(id==="kind"?["Internship"]:[])])].filter(Boolean)){const o=el("option",v);o.value=v;$(id).append(o)}
 for(let y=new Date().getFullYear();y<=new Date().getFullYear()+4;y++){const o=el("option",String(y));o.value=String(y);$("batch").append(o)}
 applyParams(params);if(scope==="internship")clear("kind");
 for(const id of ids)$(id).addEventListener($(id).tagName==="INPUT"&&!checkbox(id)?"input":"change",id==="query"?debounce:change);
 if(index.search){
  catalogIndex=index;
  if(worker){worker.terminate();worker=null}
  catalog=new Worker($("results").dataset.catalogWorker);
  catalog.onmessage=({data:m})=>{
   if(m.key!==catalogPending)return;
   if(m.type==="progress"){$("status").textContent="Searching catalog · "+m.done+" / "+m.total+" candidate shards";return}
   if(m.type==="error"){catalogPending="";$("status").textContent="Catalog search failed. Change filters or reload to retry.";return}
   catalogResult=m;catalogPending="";
   for(const j of m.rows)if(saved[j.id])savedRecords[j.id]=j;put(prefix+"savedRecords.v1",savedRecords);
   if(m.page!==page){page=m.page;rememberPage();catalogResult.key=JSON.stringify([page,JSON.parse(m.key)[1]])}
   render();
  };
  catalog.onerror=()=>{catalogPending="";$("status").textContent="Catalog worker failed. Reload to retry."};
  windowLabel="Global catalog · exact keyword search";
  $("export").textContent="Export this page CSV";
  loading=false;
 }else{
  for(let i=0;i<index.files.length;i+=4){const parts=await Promise.all(index.files.slice(i,i+4).map(get));if(parts.some(p=>!Array.isArray(p)))throw Error("invalid shard");const rows=parts.flat();jobs.push(...rows);indexJobs(rows);if(i===0||i%12===0)render()}
  if(jobs.length!==index.count)throw Error("incomplete snapshot");loading=false;
 }
}
 if(scope==="internship"){jobs=jobs.filter(j=>j.is_internship===true);$("kind").disabled=true;}
 for(const j of jobs){if(saved[j.id])savedRecords[j.id]=j}put(prefix+"savedRecords.v1",savedRecords);
 if(demo)for(const [id,key] of [["company","company"],["kind","employment_type"]])for(const v of [...new Set([...jobs.map(j=>j[key]).filter(Boolean),...(id==="kind"?["Internship"]:[])])].sort()){const o=el("option",v);o.value=v;$(id).append(o)}
 if(demo){for(let y=new Date().getFullYear();y<=new Date().getFullYear()+4;y++){const o=el("option",String(y));o.value=String(y);$("batch").append(o)}applyParams(params);for(const id of ids)$(id).addEventListener($(id).tagName==="INPUT"&&!checkbox(id)?"input":"change",id==="query"?debounce:change)}if(scope==="internship")$("kind").disabled=true;suggestions("query-suggestions",jobs.flatMap(j=>[j.company,j.title,...(j.skills||[])]).slice(0,500));suggestions("location-suggestions",jobs.map(j=>j.city||j.location).slice(0,500));put(prefix+"lastVisit.v1",Date.now());indexJobs(Object.values(savedRecords).filter(j=>!jobs.some(x=>x.id===j.id)));render()
}catch{loading=false;$("status").textContent="Search data unavailable or site updated. Showing the initial listings. ";const reload=el("button","Reload page","secondary");reload.type="button";reload.addEventListener("click",()=>location.reload());$("status").append(reload)}
}

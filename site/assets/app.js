const $ = id => document.getElementById(id);
const state = (() => { try { const parsed=JSON.parse(localStorage.getItem("openapply.saved.v1") || "{}"); return parsed && typeof parsed==="object" && !Array.isArray(parsed) ? parsed : {}; } catch { return {}; } })();
const save = () => { try { localStorage.setItem("openapply.saved.v1", JSON.stringify(state)); } catch { /* unavailable */ } };
const fresh = j => Date.parse(j.last_seen) >= Date.now() - 72 * 3600000;
const make = (tag, text, cls) => { const el=document.createElement(tag); if(text) el.textContent=text; if(cls) el.className=cls; return el; };
const safeLink = value => { try { const u=new URL(value,location.origin); return u.protocol==="https:" || (u.origin===location.origin && u.protocol==="http:") ? u.href : "#"; } catch { return "#"; } };
if (!$("results")) {
  for(const card of document.querySelectorAll("[data-seen]")) if(!fresh({last_seen:card.dataset.seen})) card.hidden=true;
  const detail=document.querySelector(".detail");
  // The static detail page is removed by the next build; warn on old deployments.
  if(detail) {
    const line=[...detail.querySelectorAll("p")].find(x=>x.textContent.startsWith("Last observed:"));
    if(line && Date.parse(line.textContent.slice(15,25)) < Date.now()-72*3600000) {
      const warning=make("p","This listing has not been refreshed recently. Check the employer website for current availability.","notice");
      detail.prepend(warning);
    }
  }
} else {
  let jobs=[], page=0;
  const ids=["query","company","location","kind","age","saved","sort"];
  const params=new URLSearchParams(location.search);
  $("query").value=params.get("q")||"";
  $("location").value=params.get("location")||"";
  $("saved").checked=params.get("saved")==="1";
  const size=25;
  function render(){
    const words=$("query").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const loc=$("location").value.trim().toLowerCase(), company=$("company").value, kind=$("kind").value, age=Number($("age").value);
    const rows=jobs.filter(j=>fresh(j)&&(!company||j.company===company)&&(!kind||j.employment_type===kind)&&(!loc||j.location.toLowerCase().includes(loc))&&(!age||Date.parse(j.last_seen)>=Date.now()-age*3600000)&&(!$("saved").checked||state[j.id])&&words.every(w=>[j.title,j.company,j.location,j.department,j.employment_type].join(" ").toLowerCase().includes(w)));
    if($("sort").value==="title") rows.sort((a,b)=>a.title.localeCompare(b.title));
    if($("sort").value==="seen") rows.sort((a,b)=>b.last_seen.localeCompare(a.last_seen));
    const pages=Math.max(1,Math.ceil(rows.length/size));
    page=Math.min(page,pages-1);
    $("results").replaceChildren();
    $("status").textContent=rows.length.toLocaleString()+" matching listings";
    $("page").textContent=(page+1)+" / "+pages;
    $("prev").disabled=page===0;
    $("next").disabled=page+1>=pages;
    if(!rows.length) $("results").append(make("p","No matching recent listings. Try changing your filters.","empty"));
    for(const j of rows.slice(page*size,(page+1)*size)){
      const card=make("article","","job"), logo=make("div",j.company.slice(0,2).toUpperCase(),"mark");logo.setAttribute("aria-hidden","true");
      const info=make("div"), title=make("h3"), a=make("a",j.title);
      a.href=safeLink(j.detail);title.append(a);
      info.append(make("p",j.company,"company"),title,make("p",(j.location||"Location not supplied")+" · "+(j.employment_type||"Type not supplied"),"muted"),make("p","Observed "+j.last_seen.slice(0,10)+(j.posted_at?" · Posted "+j.posted_at:""),"small muted"));
      const actions=make("div","","actions"), apply=make("a","Official listing ↗","apply");apply.href=safeLink(j.url);apply.rel="noopener noreferrer";
      const b=make("button",state[j.id]?"Saved ✓":"Save","secondary");b.type="button";b.setAttribute("aria-pressed",String(Boolean(state[j.id])));b.setAttribute("aria-label",(state[j.id]?"Remove saved ":"Save ")+j.title);
      b.addEventListener("click",()=>{if(state[j.id]) delete state[j.id];else state[j.id]="saved";save();render();const buttons=[...$("results").querySelectorAll("button")];buttons.find(x=>x.getAttribute("aria-label")===(state[j.id]?"Remove saved ":"Save ")+j.title)?.focus();});
      actions.append(apply,b);
      if(state[j.id]){
        const label=make("label","Application status","small");
        const status=make("select"); status.setAttribute("aria-label","Application status for "+j.title);
        for(const v of ["saved","applied","interview","offer","rejected"]){const opt=make("option",v[0].toUpperCase()+v.slice(1));opt.value=v;status.append(opt);}
        status.value=state[j.id];status.addEventListener("change",()=>{state[j.id]=status.value;save();});
        label.append(status);actions.append(label);
      }
      card.append(logo,info,actions);$("results").append(card);
    }
  }
  function change(){page=0; const p=new URLSearchParams(); if($("query").value)p.set("q",$("query").value);if($("location").value)p.set("location",$("location").value);if($("saved").checked)p.set("saved","1");if($("company").value)p.set("company",$("company").value);if($("kind").value)p.set("kind",$("kind").value);if($("age").value)p.set("age",$("age").value);if($("sort").value!=="new")p.set("sort",$("sort").value);history.replaceState(null,"",location.pathname+(p.size?"?"+p:""));render();}
  for(const card of document.querySelectorAll("[data-seen]")) if(!fresh({last_seen:card.dataset.seen})) card.hidden=true;
  $("status").textContent="Loading latest snapshot…";
  try{
    const response=await fetch("/data/index.json");if(!response.ok)throw Error("index");
    const index=await response.json();
    if(!Number.isInteger(index.shards)||index.shards<0||index.shards>1000)throw Error("shards");
    for(let i=0;i<index.shards;i+=4){
      const batch=await Promise.all(Array.from({length:Math.min(4,index.shards-i)},async(_,n)=>{const r=await fetch("/data/jobs-"+(i+n)+".json");if(!r.ok)throw Error("snapshot");return r.json();}));
      jobs.push(...batch.flat());
    }
    for(const [id,key] of [["company","company"],["kind","employment_type"]]){
      for(const v of [...new Set(jobs.map(j=>j[key]).filter(Boolean))].sort()){const o=make("option",v);o.value=v;$(id).append(o);}
      $(id).value=params.get(id)||"";if($(id).selectedIndex<0)$(id).selectedIndex=0;
    }
    for(const id of ["age","sort"]){const v=params.get(id);if(v&&[...$(id).options].some(o=>o.value===v))$(id).value=v;}
    ids.forEach(id=>$(id).addEventListener(id==="query"||id==="location"?"input":"change",change));
    $("reset").addEventListener("click",()=>{ids.forEach(id=>{if(id==="saved")$(id).checked=false;else $(id).value=id==="sort"?"new":"";});change();});
    $("prev").addEventListener("click",()=>{page--;render();$("status").scrollIntoView({block:"center"});});
    $("next").addEventListener("click",()=>{page++;render();$("status").scrollIntoView({block:"center"});});
    render();
  }catch{ $("status").textContent="Live filters unavailable. The initial snapshot is shown; check employer availability."; }
}

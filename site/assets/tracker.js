const $=id=>document.getElementById(id);
const root=$("tracker"), demo=root.dataset.demo==="1", prefix=demo?"openapply.demo.":"openapply.";
const stages=[["saved","Saved"],["ready","Ready to apply"],["applied","Applied"],["interview","Interview"],["assessment","Assessment"],["offer","Offer"],["rejected","Rejected"],["withdrawn","Withdrawn"],["closed","Closed"]];
const read=(k,f)=>{try{return JSON.parse(localStorage.getItem(prefix+k)||"null")??f}catch{return f}};
const put=(k,v)=>{try{localStorage.setItem(prefix+k,JSON.stringify(v))}catch{}};
const store=window.OpenApplyWorkspace.open(prefix);let state=store.load(),saved=state.status,records=state.records,extra=state.details;
const el=(tag,text="",cls="")=>{const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n};
const validUrl=v=>{try{const u=new URL(v);return u.protocol==="https:"&&!u.username&&!u.password?u.href:""}catch{return ""}};
const normalized=s=>stages.some(x=>x[0]===s)?s:"saved";
const today=()=>{const d=new Date();return new Date(d-d.getTimezoneOffset()*60000).toISOString().slice(0,10)};
function persist(){try{store.save({status:saved,records,details:extra});return true}catch{$("tracker-count").textContent="Could not save changes. Export a backup before leaving.";return false}}
function options(select,value){select.replaceChildren();for(const [key,label] of stages){const o=el("option",label);o.value=key;select.append(o)}select.value=normalized(value)}
function changeStage(id,stage){if(!Object.hasOwn(saved,id))return;saved[id]=normalized(stage);extra[id]={...extra[id],updatedAt:new Date().toISOString()};if(persist())render();document.getElementById("move-"+id)?.focus()}
function due(id){return ["saved","ready"].includes(normalized(saved[id]))||Boolean(extra[id]?.followUp&&extra[id].followUp<=today()&&normalized(saved[id])!=="closed")}
let listMode=read("trackerList.v2",false), editing=null;
const backup=el("button","Export backup","secondary");document.querySelector(".tracker-toolbar").append(backup);backup.addEventListener("click",()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({version:2,status:saved,records,details:extra},null,2)],{type:"application/json"}));const a=el("a");a.href=url;a.download="openapplybot-applications.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
window.addEventListener("storage",e=>{if(e.key===prefix+"applications.v2"){state=store.load();saved=state.status;records=state.records;extra=state.details;render()}});
function render(){
 const q=$("tracker-search").value.toLowerCase().trim(), rows=Object.keys(saved).filter(id=>records[id]&&(!q||[records[id].title,records[id].company].join(" ").toLowerCase().includes(q))&&(!$("needs-you").checked||due(id)));
 $("tracker-count").textContent=rows.length+" applications · "+rows.filter(due).length+" need attention"+(demo?" · Demo workspace":"");
 const board=$("tracker-board");board.classList.toggle("list-mode",listMode);board.replaceChildren();
 for(const [stage,title] of stages){
  const col=el("section","","tracker-column");col.dataset.stage=stage;const ids=rows.filter(id=>normalized(saved[id])===stage);
  const h=el("h2",title);h.append(el("span",String(ids.length),"stage-count"));col.append(h);
  col.addEventListener("dragover",e=>{e.preventDefault();col.classList.add("dragover")});col.addEventListener("dragleave",()=>col.classList.remove("dragover"));col.addEventListener("drop",e=>{e.preventDefault();col.classList.remove("dragover");changeStage(e.dataTransfer.getData("text/plain"),stage)});
  if(!ids.length)col.append(el("p","No applications","tracker-empty"));
  for(const id of ids){
   const j=records[id],detail=extra[id]||{},card=el("article","","tracker-card");card.draggable=true;card.addEventListener("dragstart",e=>e.dataTransfer.setData("text/plain",id));
   const head=el("div","","tracker-card-head"),mark=el("div",j.company.slice(0,2).toUpperCase(),"mark");mark.setAttribute("aria-hidden","true");
   if(j.favicon_domain&&/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(j.favicon_domain)){const img=el("img");img.className="company-icon";img.alt="";img.src="https://www.google.com/s2/favicons?domain="+encodeURIComponent(j.favicon_domain)+"&sz=64";img.referrerPolicy="no-referrer";img.loading="lazy";img.addEventListener("error",()=>img.remove());mark.append(img)}
   const text=el("div");text.append(el("p",j.company,"company"),el("h3",j.title));head.append(mark,text);card.append(head);
   if(j.location)card.append(el("p",j.location,"small muted"));if(detail.followUp)card.append(el("p","Follow-up: "+detail.followUp,"small muted"));if(detail.notes)card.append(el("p",detail.notes.slice(0,100),"small muted"));if(detail.updatedAt)card.append(el("p","Updated "+detail.updatedAt.slice(0,10),"small muted"));
   const move=el("select");move.id="move-"+id;move.setAttribute("aria-label","Move "+j.title+" to stage");options(move,stage);move.addEventListener("change",()=>changeStage(id,move.value));card.append(move);
   const actions=el("div","","quick"),edit=el("button","Edit","secondary");edit.type="button";edit.addEventListener("click",()=>openEdit(id));actions.append(edit);
   const url=validUrl(j.url);if(url&&!demo){const a=el("a","Listing ↗","secondary");a.href=url;a.rel="noopener noreferrer";actions.append(a)}card.append(actions);col.append(card)
  }board.append(col)
 }
}
function openEdit(id=null){editing=id;const j=records[id]||{},detail=extra[id]||{};$("edit-title").textContent=id?"Edit application":"Add application";$("edit-company").value=j.company||"";$("edit-role").value=j.title||"";$("edit-url").value=j.url||"";options($("edit-stage"),saved[id]||"saved");$("edit-followup").value=detail.followUp||"";$("edit-notes").value=detail.notes||"";$("edit-delete").hidden=!id;$("tracker-edit").showModal()}
$("tracker-form").addEventListener("submit",e=>{e.preventDefault();const url=$("edit-url").value.trim();if(url&&!validUrl(url)){$("edit-url").setCustomValidity("Use a public HTTPS listing URL");$("edit-url").reportValidity();return}const company=$("edit-company").value.trim(),title=$("edit-role").value.trim();if(!company||!title)return;const id=editing||"manual-"+crypto.randomUUID();records[id]={...records[id],id,company,title,url:validUrl(url),demo:demo||false,manual:!editing||records[id]?.manual,last_seen:records[id]?.last_seen||""};saved[id]=$("edit-stage").value;extra[id]={createdAt:extra[id]?.createdAt||new Date().toISOString(),updatedAt:new Date().toISOString(),followUp:$("edit-followup").value,notes:$("edit-notes").value};if(persist()){$("tracker-edit").close();render()}});
$("edit-url").addEventListener("input",()=>$("edit-url").setCustomValidity(""));$("edit-close").addEventListener("click",()=>$("tracker-edit").close());$("edit-delete").addEventListener("click",()=>{if(editing&&confirm("Remove this application from your tracker?")){delete saved[editing];delete records[editing];delete extra[editing];if(persist()){$("tracker-edit").close();render()}}});
$("add-application").addEventListener("click",()=>openEdit());$("tracker-search").addEventListener("input",render);$("needs-you").addEventListener("change",render);for(const id of ["board-view","list-view"])$(id).addEventListener("click",()=>{listMode=id==="list-view";put("trackerList.v2",listMode);$("board-view").setAttribute("aria-pressed",String(!listMode));$("list-view").setAttribute("aria-pressed",String(listMode));render()});render();

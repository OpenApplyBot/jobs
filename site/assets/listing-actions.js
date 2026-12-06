// Static collection and job-detail pages share the same local tracker.
(()=>{const read=k=>{try{return JSON.parse(localStorage.getItem("openapply."+k)||"{}")}catch{return {}}};
function iconFallback(img){if(img.complete&&!img.naturalWidth)img.remove();else img.addEventListener("error",()=>img.remove(),{once:true})}
document.querySelectorAll(".company-icon").forEach(iconFallback);
for(const b of document.querySelectorAll(".static-save")){
 if(b.closest("#results"))continue; // Interactive search manages its own state.
 let job;try{job=JSON.parse(b.dataset.job)}catch{continue}
 if(!job||!job.id)continue;
 function sync(){const has=Boolean(read("saved.v1")[job.id]);b.textContent=has?"Saved ✓":"Save job";b.setAttribute("aria-pressed",String(has));}
 b.hidden=false;sync();b.addEventListener("click",()=>{const saved=read("saved.v1"),records=read("savedRecords.v1");if(saved[job.id]){delete saved[job.id];delete records[job.id]}else{saved[job.id]="saved";records[job.id]=job;try{window.OpenApplyWorkspace.open("openapply.").track(job)}catch{b.textContent="Storage unavailable";return}}try{localStorage.setItem("openapply.saved.v1",JSON.stringify(saved));localStorage.setItem("openapply.savedRecords.v1",JSON.stringify(records));sync()}catch{b.textContent="Storage unavailable"}});
}
})();

(()=>{const section=document.querySelector("[data-share-page]");if(!section||section.hidden)return;
 const canonical=document.querySelector('link[rel="canonical"]')?.href;if(!canonical)return;
 const title=document.querySelector("h1")?.textContent||document.title;
 section.querySelector("[data-whatsapp]").href="https://wa.me/?text="+encodeURIComponent(title+" "+canonical);
 section.querySelector("[data-telegram]").href="https://t.me/share/url?url="+encodeURIComponent(canonical)+"&text="+encodeURIComponent(title);
 for(const a of section.querySelectorAll("a")){a.target="_blank";a.rel="noopener noreferrer"}
 const btn=section.querySelector("[data-native-share]");btn.addEventListener("click",async()=>{try{if(navigator.share)await navigator.share({title,url:canonical});else{await navigator.clipboard.writeText(canonical);btn.textContent="Link copied"}}catch{btn.textContent="Copy link from address bar"}});
})();

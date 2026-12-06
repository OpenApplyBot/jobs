// Static collection and job-detail pages share the same local tracker.
(()=>{const read=k=>{try{return JSON.parse(localStorage.getItem("openapply."+k)||"{}")}catch{return {}}};
function iconFallback(img){if(img.complete&&!img.naturalWidth)img.remove();else img.addEventListener("error",()=>img.remove(),{once:true})}
document.querySelectorAll(".company-icon").forEach(iconFallback);
for(const b of document.querySelectorAll(".static-save")){
 if(b.closest("#results"))continue; // Interactive search manages its own state.
 let job;try{job=JSON.parse(b.dataset.job)}catch{continue}
 if(!job||!job.id)continue;
 function sync(){const has=Boolean(read("saved.v1")[job.id]);b.textContent=has?"Saved ✓":"Save job";b.setAttribute("aria-pressed",String(has));}
 b.hidden=false;sync();b.addEventListener("click",()=>{const saved=read("saved.v1"),records=read("savedRecords.v1");if(saved[job.id]){delete saved[job.id];delete records[job.id]}else{saved[job.id]="saved";records[job.id]=job}try{localStorage.setItem("openapply.saved.v1",JSON.stringify(saved));localStorage.setItem("openapply.savedRecords.v1",JSON.stringify(records));sync()}catch{b.textContent="Storage unavailable"}});
}
})();

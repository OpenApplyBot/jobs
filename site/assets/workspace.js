(()=>{const read=(k,f)=>{try{return JSON.parse(localStorage.getItem(k)||"null")??f}catch{return f}};
function open(prefix){const key=prefix+"applications.v2";function load(){const old=read(key,null);if(old&&old.status&&old.records&&old.details)return old;const state={status:read(prefix+"saved.v1",{}),records:read(prefix+"savedRecords.v1",{}),details:read(prefix+"trackerDetails.v1",{})};try{localStorage.setItem(key,JSON.stringify(state))}catch{}return state}
function save(s){localStorage.setItem(key,JSON.stringify(s))}
function track(job){const s=load();s.records[job.id]=job;if(!Object.hasOwn(s.status,job.id))s.status[job.id]="saved";save(s)}
return {load,save,track}}window.OpenApplyWorkspace={open}})();
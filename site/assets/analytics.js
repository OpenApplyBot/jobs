(()=>{if(location.hostname!=="openapplybot.pages.dev"||new URLSearchParams(location.search).has("saved"))return;
 const token=document.querySelector('meta[name="openapply-analytics-token"]')?.content,btn=document.getElementById("analytics-settings");if(!token||!btn)return;
 let pref="";try{pref=localStorage.getItem("openapply.analyticsConsent")||""}catch{}
 const load=()=>{if(document.getElementById("openapply-beacon"))return;const s=document.createElement("script");s.id="openapply-beacon";s.defer=true;s.src="https://static.cloudflareinsights.com/beacon.min.js";s.dataset.cfBeacon=JSON.stringify({token});document.head.append(s)};
 btn.hidden=false;btn.textContent=pref==="yes"?"Disable optional analytics":"Enable optional analytics";
 btn.addEventListener("click",()=>{try{localStorage.setItem("openapply.analyticsConsent",pref==="yes"?"no":"yes");location.reload()}catch{}});
 if(pref==="yes")load();
})();
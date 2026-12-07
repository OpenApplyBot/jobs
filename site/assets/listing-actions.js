// Static job cards offer guest-safe links; no personal data is stored.
(()=>{for(const img of document.querySelectorAll(".company-icon")){if(img.complete&&!img.naturalWidth)img.remove();else img.addEventListener("error",()=>img.remove(),{once:true})}})();

(()=>{const section=document.querySelector("[data-share-page]");if(!section||section.hidden)return;
 const canonical=document.querySelector('link[rel="canonical"]')?.href;if(!canonical)return;
 const title=document.querySelector("h1")?.textContent||document.title;
 section.querySelector("[data-whatsapp]").href="https://wa.me/?text="+encodeURIComponent(title+" "+canonical);
 section.querySelector("[data-telegram]").href="https://t.me/share/url?url="+encodeURIComponent(canonical)+"&text="+encodeURIComponent(title);
 for(const a of section.querySelectorAll("a")){a.target="_blank";a.rel="noopener noreferrer"}
 const btn=section.querySelector("[data-native-share]");btn.addEventListener("click",async()=>{try{if(navigator.share)await navigator.share({title,url:canonical});else{await navigator.clipboard.writeText(canonical);btn.textContent="Link copied"}}catch{btn.textContent="Copy link from address bar"}});
})();

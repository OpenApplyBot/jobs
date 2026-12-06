// Live Auto ads on the production origin only. Configure Google Privacy & messaging in AdSense.
if(location.origin==="https://openapplybot.pages.dev"&&!location.search.includes("saved=1")){
 const script=document.createElement("script");
 script.async=true;
 script.crossOrigin="anonymous";
 script.src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1363188339661193";
 document.head.append(script);
}

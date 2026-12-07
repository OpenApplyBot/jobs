const headers={"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff","X-Robots-Tag":"noindex, nofollow"};
const response=(status,body)=>new Response(JSON.stringify(body),{status,headers});
const interestsAllowed=new Set(["Resume matching","Recommendations","Application assistance","API access",...["45","95","175","250","500"].map(p=>"API plan $"+p+"/month")]);
export async function onRequest({request,env}){
 if(!env.WAITLIST_DB||!env.TURNSTILE_SITE_KEY||!env.TURNSTILE_SECRET_KEY)return response(503,{error:"Unavailable"});
 if(request.method==="GET")return response(200,{sitekey:env.TURNSTILE_SITE_KEY});
 if(request.method!=="POST")return response(405,{error:"Method not allowed"});
 if(request.headers.get("Origin")!==new URL(request.url).origin||!/^application\/json(?:;|$)/i.test(request.headers.get("Content-Type")||""))return response(403,{error:"Forbidden"});
 try{
 const reader=request.body?.getReader();if(!reader)return response(400,{error:"Invalid request"});let size=0;const decoder=new TextDecoder();let raw="";
 while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>8192){await reader.cancel();return response(413,{error:"Request too large"})}raw+=decoder.decode(value,{stream:true})}raw+=decoder.decode();
 let data;try{data=JSON.parse(raw)}catch{return response(400,{error:"Invalid request"})}
 if(!data||typeof data.email!=="string"||data.consent!==true||typeof data.token!=="string"||!data.token||data.token.length>2048||!Array.isArray(data.interests)||data.interests.length>4||!data.interests.every(x=>interestsAllowed.has(x)))return response(400,{error:"Invalid request"});
 const email=data.email.trim().toLowerCase();if(email.length>254||!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)||email.split("@")[0].length>64)return response(400,{error:"Invalid email"});
 const verify=await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify",{method:"POST",body:new URLSearchParams({secret:env.TURNSTILE_SECRET_KEY,response:data.token})});
 if(!verify.ok)return response(503,{error:"Unavailable"});
 const result=await verify.json();if(!result.success||result.action!=="waitlist"||result.hostname!==new URL(request.url).hostname)return response(400,{error:"Verification failed"});
 const saved=await env.WAITLIST_DB.prepare("INSERT INTO waitlist (email, interests, consent_version) VALUES (?, ?, ?) ON CONFLICT(email) DO UPDATE SET interests=(SELECT json_group_array(value) FROM (SELECT value FROM json_each(waitlist.interests) UNION SELECT value FROM json_each(excluded.interests)))").bind(email,JSON.stringify([...new Set(data.interests)]),"2026-12-07").run();
 if(!saved.success)return response(503,{error:"Unavailable"});
 return response(200,{ok:true});
 }catch{return response(503,{error:"Unavailable"})}
}

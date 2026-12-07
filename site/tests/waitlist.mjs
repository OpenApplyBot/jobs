import {test} from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const source=await readFile(new URL("../../functions/api/waitlist.js",import.meta.url),"utf8");
const {onRequest}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
test("private waitlist validation, deduplication and fail-closed behavior",async()=>{
 const rows=new Map();let writes=0, verified=true, fails=false;
 const env={TURNSTILE_SITE_KEY:"public",TURNSTILE_SECRET_KEY:"secret",WAITLIST_DB:{prepare(sql){assert.match(sql,/ON CONFLICT\(email\) DO UPDATE/);return {bind(email,interests,version){return {async run(){if(fails)throw Error();writes++;if(!rows.has(email))rows.set(email,{interests,version});else rows.get(email).interests=JSON.stringify([...new Set([...JSON.parse(rows.get(email).interests),...JSON.parse(interests)])]);return {success:true}}}}}}}};
 const url="https://openapplybot.pages.dev/api/waitlist";
 const call=(data,origin="https://openapplybot.pages.dev",e=env)=>onRequest({env:e,request:new Request(url,{method:"POST",headers:{Origin:origin,"Content-Type":"application/json"},body:JSON.stringify(data)})});
 const data={email:" Test@Example.com ",interests:["Resume matching"],consent:true,token:"token"};
 const oldFetch=globalThis.fetch;
 globalThis.fetch=async()=>Response.json({success:verified,action:"waitlist",hostname:"openapplybot.pages.dev"});
 try{
 let r=await onRequest({env,request:new Request(url)});assert.deepEqual(await r.json(),{sitekey:"public"});
 assert.equal((await call(data,"https://other.example")).status,403);
 assert.equal((await call({...data,consent:false})).status,400);
 assert.equal((await call({...data,email:"bad"})).status,400);
 assert.equal((await call({...data,interests:["unknown"]})).status,400);
 verified=false;assert.equal((await call(data)).status,400);assert.equal(writes,0);
 verified=true;r=await call(data);assert.equal(r.status,200);assert.deepEqual(await r.json(),{ok:true});assert.equal(r.headers.get("Cache-Control"),"no-store");
 r=await call({...data,email:"test@example.com"});assert.deepEqual(await r.json(),{ok:true});assert.equal(rows.size,1);r=await call({...data,interests:["API plan $95/month"]});assert.equal(r.status,200);assert.deepEqual(new Set(JSON.parse(rows.get("test@example.com").interests)),new Set(["Resume matching","API plan $95/month"]));
 fails=true;assert.equal((await call(data)).status,503);assert.equal((await call(data,"https://openapplybot.pages.dev",{})).status,503);
 }finally{globalThis.fetch=oldFetch}
});

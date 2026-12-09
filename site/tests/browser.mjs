import { chromium } from "playwright";
import { spawn } from "node:child_process";
import assert from "node:assert/strict";
import {mkdir,writeFile} from "node:fs/promises";
import AxeBuilder from "@axe-core/playwright";
const server=spawn("python3",["-m","http.server","8123","--directory","site/dist"],{stdio:"ignore"});
let browser,page;
await mkdir("site/test-artifacts",{recursive:true});
try{
  for(let i=0;i<30;i++){try{const r=await fetch("http://127.0.0.1:8123/jobs/demo/");if(r.ok)break}catch{}await new Promise(r=>setTimeout(r,200))}
  browser=await chromium.launch({headless:true});
  const context=await browser.newContext({viewport:{width:1440,height:900}});
  page=await context.newPage();
  const legacyRequests=[];
  page.on("pageerror",error=>console.error("Browser page error:",error.message));
  page.on("request",r=>{const p=new URL(r.url()).pathname;if(/^\/assets\/|^\/data\/(index|demo|jobs-\d+)\.json$/.test(p))legacyRequests.push(p)});
  await page.goto("http://127.0.0.1:8123/");
  assert.equal(await page.locator(".landing-hero").count(),1);
  assert.equal(await page.locator("#results").count(),0);
  assert.equal(await page.locator(".hero-search").getAttribute("action"),"/jobs/");
  await page.locator("#hero-query").fill("Python");
  await page.locator("#hero-location").fill("Pune");
  await page.locator(".hero-search button").click();
  await page.waitForURL(url=>url.pathname==="/jobs/"&&url.searchParams.get("q")==="Python"&&url.searchParams.get("location")==="Pune");
  await page.goto("http://127.0.0.1:8123/?q=Python");
  await page.waitForURL("**/jobs/?q=Python");
  await page.goto("http://127.0.0.1:8123/sign-in/");
  assert.equal(await page.locator("#waitlist-form").count(),1);
  assert.equal(await page.locator("#waitlist-email").getAttribute("type"),"email");
  await page.goto("http://127.0.0.1:8123/jobs/demo/");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="5 demo jobs");
  assert.equal(await page.locator("#results .job").count(),5);
  assert.equal(await page.locator("#results .apply").count(),0);
  await page.locator("#query").fill("Python");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="3 demo jobs");
  await page.locator("#query").fill("SWE");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="1 demo jobs");
  await page.locator("#filter-toggle").click();
  await page.locator('[data-options-for="mode"] input[value="Remote"]').check();
  await page.locator('[data-options-for="mode"] input[value="Hybrid"]').check();
  await page.locator("#filter-done").click();
  // The SWE keyword is still active: filters across dimensions combine with AND.
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="1 demo jobs");
  assert.equal(await page.locator("#results .job").count(),1);
  // Clear only the keyword. Remote and Hybrid within the same dimension combine with OR.
  assert.deepEqual(await page.locator("#mode").evaluate(s=>[...s.selectedOptions].map(o=>o.value)),["Remote","Hybrid"]);
  await page.locator("#query").fill("");
  assert.equal(await page.locator("#query").inputValue(),"");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="4 demo jobs");
  assert.equal(await page.locator("#results .job").count(),4);
  assert.deepEqual(await page.locator("#mode").evaluate(s=>[...s.selectedOptions].map(o=>o.value)),["Remote","Hybrid"]);
  await page.locator("#filter-toggle").click();
  await page.locator("#reset").click();
  await page.locator("#filter-done").click();
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="5 demo jobs");
  const firstTitle=await page.locator("#results .job-title-button").first().textContent();
  await page.locator("#results .job-title-button").first().click();
  assert.equal(await page.locator("#desktop-preview .detail-title").textContent(),firstTitle);
  await page.locator("#results button").filter({hasText:"Save job"}).first().click();
  assert.equal(await page.locator("#saved-count").textContent(),"1");
  await page.locator("#filter-toggle").click();
  await page.locator("#saved").check();
  await page.locator("#filter-done").click();
  assert.equal(await page.locator("#results .job").count(),1);
  await page.locator("#filter-toggle").click();
  await page.locator("#reset").click();
  await page.locator("#filter-done").click();
  await page.locator("#results input[type=checkbox]").nth(0).check();
  await page.locator("#results input[type=checkbox]").nth(1).check();
  await page.locator("#compare").click();
  assert.equal(await page.locator("#comparison").evaluate(x=>x.open),true);
  await page.locator("#close-compare").click();
  const theme=await page.locator("html").getAttribute("data-theme");
  await page.locator("#theme-toggle").click();
  assert.notEqual(await page.locator("html").getAttribute("data-theme"),theme);
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.locator("#mobile-nav-toggle").click();
  assert.equal(await page.locator("#main-nav").isVisible(),true);
  await page.locator("#mobile-nav-toggle").click();
  assert.equal(await page.locator("#main-nav").isVisible(),false);
  assert.equal(await page.locator(".mobile-bottom").isVisible(),true);
  assert.equal(await page.locator("#filter-panel").isVisible(),false);
  await page.locator("#filter-toggle").click();
  assert.equal(await page.locator("#filter-panel").isVisible(),true);
  await page.keyboard.press("Escape");
  await page.waitForFunction(()=>!document.getElementById("filter-panel").open);
  await page.locator("#filter-toggle").click();
  await page.locator("#filter-done").click();
  await page.locator("#results .job-title-button").first().click();
  assert.equal(await page.locator("#job-preview").evaluate(x=>x.open),true);
  await page.locator("#close-preview").click();
  await page.goto("http://127.0.0.1:8123/jobs/demo/tracker/");
  assert.equal(await page.locator(".tracker-card").count(),1);
  await page.locator(".tracker-card select").selectOption("interview");
  assert.equal(await page.locator('[data-stage="interview"] .tracker-card').count(),1);
  await page.locator("#tracker-undo").click();
  assert.equal(await page.locator('[data-stage="saved"] .tracker-card').count(),1);
  await page.locator(".tracker-card select").selectOption("interview");
  await page.locator("#list-view").click();
  assert.equal(await page.locator("#tracker-board").evaluate(x=>x.classList.contains("list-mode")),true);
  await page.reload();
  assert.equal(await page.locator('[data-stage="interview"] .tracker-card').count(),1);
  await page.goto("http://127.0.0.1:8123/jobs/demo/");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="5 demo jobs");
  await page.locator("#results button").filter({hasText:"Saved ✓"}).first().click();
  await page.goto("http://127.0.0.1:8123/jobs/demo/tracker/");
  assert.equal(await page.locator('[data-stage="interview"] .tracker-card').count(),1);
  await page.goto("http://127.0.0.1:8123/jobs/tools/");
  await page.locator("#resume").fill("Python Java");
  await page.locator("#jd").fill("Python Java SQL");
  await page.locator("#match").click();
  assert.match(await page.locator("#match-output").textContent(),/67%/);
  await page.goto("http://127.0.0.1:8123/jobs/tools/ctc-calculator/");
  await page.locator("#ctc").fill("600000");
  await page.locator("#ctc-deduct").fill("120000");
  await page.locator("#ctc-calc").click();
  assert.match(await page.locator("#ctc-output").textContent(),/40,000/);
  await page.goto("http://127.0.0.1:8123/jobs/tools/resume-checker/");
  await page.locator("#resume").fill("Python");
  await page.locator("#jd").fill("Python SQL");
  await page.locator("#match").click();
  assert.match(await page.locator("#match-output").textContent(),/50%/);
  await mkdir("site/test-artifacts",{recursive:true});
  const accessibility=[];
  for(const [route,name] of [["/","home"],["/jobs/demo/","discovery"],["/jobs/demo/tracker/","tracker"],["/jobs/companies/","companies"],["/jobs/insights/","insights"],["/jobs/tools/","tools"],["/jobs/settings/","settings"],["/press/","press"]]){
    for(const [width,height,device] of [[1440,900,"desktop"],[390,844,"mobile"]]){
      await page.setViewportSize({width,height});
      for(const theme of ["light","dark"]){
        await page.goto("http://127.0.0.1:8123"+route);
        await page.evaluate(t=>localStorage.setItem("openapply.theme",t),theme);
        await page.reload();
        await page.waitForFunction(t=>document.documentElement.dataset.theme===t,theme);
        if(name==="discovery")await page.waitForFunction(()=>document.querySelector("#status")?.textContent==="5 demo jobs");
        await page.screenshot({path:"site/test-artifacts/"+name+"-"+device+"-"+theme+".png",animations:"disabled"});
        const results=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]).analyze();
        if(name==="home"){
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,"Homepage overflow: "+device+" "+theme);
          assert.deepEqual(results.violations.map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)})),[],"Homepage accessibility: "+device+" "+theme);
        }
        accessibility.push({route,device,theme,violations:results.violations.map(v=>({id:v.id,impact:v.impact,description:v.description,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}))});
      }
    }
  }
  await writeFile("site/test-artifacts/accessibility.json",JSON.stringify(accessibility,null,2));
    assert.deepEqual(legacyRequests,[],"No current page may request legacy cache-prone asset/data aliases");
  console.log("Browser smoke: demo, filter, save, compare, themes, mobile and career tool passed");
}catch(error){
  if(page&&!page.isClosed()){
    try{await page.screenshot({path:"site/test-artifacts/failure.png"});await writeFile("site/test-artifacts/failure.json",JSON.stringify(await page.evaluate(()=>({url:location.href,status:document.getElementById("status")?.textContent,query:document.getElementById("query")?.value,mode:[...(document.getElementById("mode")?.selectedOptions||[])].map(o=>o.value),cards:[...document.querySelectorAll("#results .job h3")].map(n=>n.textContent)})),null,2))}catch{}
  }
  throw error;
}finally{await browser?.close();server.kill()}

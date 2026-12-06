import { chromium } from "playwright";
import { spawn } from "node:child_process";
import assert from "node:assert/strict";
const server=spawn("python3",["-m","http.server","8123","--directory","site/dist"],{stdio:"ignore"});
let browser;
try{
  for(let i=0;i<30;i++){try{const r=await fetch("http://127.0.0.1:8123/demo/");if(r.ok)break}catch{}await new Promise(r=>setTimeout(r,200))}
  browser=await chromium.launch({headless:true});
  const page=await browser.newPage({viewport:{width:1440,height:900}});
  await page.goto("http://127.0.0.1:8123/demo/");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="5 demo jobs");
  assert.equal(await page.locator("#results .job").count(),5);
  assert.equal(await page.locator("#results .apply").count(),0);
  await page.locator("#query").fill("Python");
  await page.waitForFunction(()=>document.querySelector("#status").textContent==="3 demo jobs");
  await page.locator("#reset").click();
  await page.locator("#results button").filter({hasText:"Save job"}).first().click();
  assert.equal(await page.locator("#saved-count").textContent(),"1");
  await page.locator("#saved").check();
  assert.equal(await page.locator("#results .job").count(),1);
  await page.locator("#reset").click();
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
  await page.goto("http://127.0.0.1:8123/tools/");
  await page.locator("#resume").fill("Python Java");
  await page.locator("#jd").fill("Python Java SQL");
  await page.locator("#match").click();
  assert.match(await page.locator("#match-output").textContent(),/67%/);
  console.log("Browser smoke: demo, filter, save, compare, themes, mobile and career tool passed");
}finally{await browser?.close();server.kill()}

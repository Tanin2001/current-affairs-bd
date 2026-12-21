import { readFileSync } from "node:fs";
import { strict as assert } from "node:assert";
const store = JSON.parse(readFileSync("data/store.json", "utf8"));
assert.equal(store.schemaVersion, 1);
for (const k of ["editions","months","years","digest","prep","jobs"]) assert.ok(Array.isArray(store[k]), k+" must be an array");
assert.ok(!Number.isNaN(Date.parse(store.updatedAt)), "invalid store updatedAt");
const cats = new Set(["bd","pol","eco","intl","sci","sport","env","days","awd","edu","law","hlt","frn","def"]);
function url(v,label){if(!v)return;const u=new URL(v);assert.ok(["https:","http:"].includes(u.protocol),label+" must be http(s)");}
function mcq(q,label){
 for(const k of ["q_en","q_bn","exp_en","exp_bn"])assert.ok(typeof q[k]==="string"&&q[k].trim(),label+" missing "+k);
 for(const k of ["opts_en","opts_bn"])assert.ok(Array.isArray(q[k])&&q[k].length===4,label+" needs four "+k);
 assert.ok(Number.isInteger(q.ans)&&q.ans>=0&&q.ans<4,label+" invalid answer index");
 url(q.url,label+" source");
}
function edition(e,kind,i){
 const label=kind+"["+i+"]";
 const valid=kind==="months"?/^\d{4}-\d{2}$/.test(e.date||""):kind==="years"?/^\d{4}$/.test(e.date||""):/^\d{4}-\d{2}-\d{2}$/.test(e.date||"");
 assert.ok(valid,label+" invalid date");
 assert.ok(e.title_en&&e.title_bn,label+" missing bilingual title");
 assert.ok(Array.isArray(e.sections)&&Array.isArray(e.mcqs),label+" missing sections/mcqs");
 for(const [si,s] of e.sections.entries()){
  assert.ok(cats.has(s.cat),label+" invalid category "+s.cat);
  assert.ok(s.title_en&&s.title_bn&&Array.isArray(s.items),label+" invalid section "+si);
  for(const [ii,it] of s.items.entries()){const hasSourceText=Boolean(it.en||it.bn);const validTranslation=Boolean(it.en&&it.bn)||it.translationStatus==="source-language-only"||(it.translationStatus==="pending"&&((it.language==="bn"&&it.bn)||(it.language==="en"&&it.en)));assert.ok(hasSourceText&&it.src&&validTranslation,label+" invalid item "+si+"/"+ii);url(it.url,label+" item URL");}
 }
 e.mcqs.forEach((q,qi)=>mcq(q,label+" MCQ "+qi));
}
for(const k of ["editions","months","years"])store[k].forEach((e,i)=>edition(e,k,i));
const dates=new Set();
for(const [i,d] of store.digest.entries()){
 assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(d.date||""),"digest invalid date");
 assert.ok(!dates.has(d.date),"duplicate digest date "+d.date);dates.add(d.date);
 assert.ok(Array.isArray(d.topics)&&Array.isArray(d.mcqs),"digest missing arrays");
 d.topics.forEach((t,j)=>{assert.ok(cats.has(t.cat)&&(t.title_en||t.title_bn)&&(t.title_bn||t.src),"invalid digest topic "+i+"/"+j);url(t.url,"digest URL");});
 d.mcqs.forEach((q,j)=>mcq(q,"digest MCQ "+i+"/"+j));
}
for(const [i,p] of store.prep.entries()){assert.ok(p.id&&Array.isArray(p.mcqs),"invalid prep group "+i);p.mcqs.forEach((q,j)=>mcq(q,"prep MCQ "+i+"/"+j));}
const jobIds=new Set();
for(const [i,g] of store.jobs.entries()){
 assert.ok(g.id&&!jobIds.has(g.id)&&Array.isArray(g.items),"invalid job group "+i);jobIds.add(g.id);
 for(const [j,x] of g.items.entries()){assert.ok(x.id&&(x.org_bn||x.org_en)&&x.link,"invalid job "+i+"/"+j);url(x.link,"job link");if(["private-dhakacareers","private-bdjobs"].includes(g.id))assert.equal(x.sector,"private","private job missing private sector tag");}
}
const html=readFileSync("index.html","utf8");
const match=html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(match,"missing app script");new Function(match[1]);
assert.ok(html.includes("data/store.json"),"missing shared data loader");
assert.ok(html.includes('id="ca-offline-data"'),"missing offline fallback");
assert.ok(!html.includes("claude.use(")&&!html.includes("sample.json("),"Claude runtime dependency remains");
assert.ok(html.includes("function chatResearchLink("),"missing ChatGPT research handoff");
assert.ok(!html.includes("var recentLeads=(AW||[])"),"Unverified Current Affairs source-watch leads must not be rendered in the curated main section");
assert.ok(html.includes("window.CA_PRIORITY_REFRESH_STATUS=raw.priorityRefreshStatus||null"),"priority refresh status is not loaded by the app");
assert.ok(html.includes("https://chatgpt.com/?q="),"ChatGPT handoff URL missing");
assert.ok(html.includes("$('#ref').onclick=function(){refresh()}"),"Refresh must only reload the latest published snapshot");
assert.ok(html.includes("$('#ai-update').onclick=function(){runFullUpdate($('#ai-update'))}"),"Update button must dispatch the protected collector");
const worker = readFileSync("worker/refresh-proxy.js","utf8");
assert.ok(worker.includes("env.GITHUB_TOKEN"),"Worker must read its private GitHub token from a secret binding");
assert.ok(worker.includes("https://tanin2001.github.io"),"Worker origin restriction missing");
assert.ok(worker.includes("/actions/workflows/live-updates.yml/dispatches"),"Worker must dispatch the repository workflow");
assert.ok(worker.includes("priority_only: true"),"Worker must dispatch the priority-only workflow input");
assert.ok(worker.includes("github.status !== 200 && github.status !== 204"),"Worker must accept current GitHub HTTP 200 and legacy 204 dispatch responses");
assert.ok(worker.includes("workflowRunId: dispatch.workflow_run_id"),"Worker should return the GitHub workflow run ID after dispatch");
assert.ok(worker.includes('"X-GitHub-Api-Version": "2026-03-10"'),"Worker should use the current documented GitHub REST API version");
console.log("Current Affairs BD validation passed.");
console.log("Daily "+store.editions.length+" | Monthly "+store.months.length+" | Yearly "+store.years.length+" | Digest "+store.digest.length+" | Prep "+store.prep.length+" | Jobs "+store.jobs.reduce((n,g)=>n+g.items.length,0));

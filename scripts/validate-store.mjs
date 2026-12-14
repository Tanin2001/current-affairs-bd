import { readFileSync } from "node:fs";
import { strict as assert } from "node:assert";

const store = JSON.parse(readFileSync("data/store.json", "utf8"));
assert.equal(store.schemaVersion, 1, "schemaVersion must be 1");
for (const key of ["editions", "months", "years", "digest", "prep", "jobs"]) {
  assert.ok(Array.isArray(store[key]), `${key} must be an array`);
}
assert.ok(typeof store.updatedAt === "string" && !Number.isNaN(Date.parse(store.updatedAt)), "updatedAt must be a valid ISO date");

const categories = new Set(["bd","pol","eco","intl","sci","sport","env","days","awd","edu","law","hlt","frn","def"]);
const dateRe = /^\d{4}-\d{2}-\d{2}$/;
const seen = new Set();

function urlOrEmpty(value, label) {
  if (value == null || value === "") return;
  let parsed;
  try { parsed = new URL(value); } catch { throw new Error(`${label}: invalid URL ${value}`); }
  assert.ok(parsed.protocol === "https:" || parsed.protocol === "http:", `${label}: URL must be http(s)`);
}
function checkMcq(q, label) {
  for (const field of ["q_en","q_bn","exp_en","exp_bn"]) {
    assert.ok(typeof q[field] === "string" && q[field].trim(), `${label}: missing ${field}`);
  }
  for (const field of ["opts_en","opts_bn"]) {
    assert.ok(Array.isArray(q[field]) && q[field].length === 4, `${label}: ${field} must contain four options`);
  }
  assert.ok(Number.isInteger(q.ans) && q.ans >= 0 && q.ans <= 3, `${label}: ans must be 0..3`);
  urlOrEmpty(q.url, label + " source");
}
function checkEdition(e, kind, i) {
  const label = `${kind}[${i}]`;
  const validDate = kind === "months" ? /^\\d{4}-\\d{2}$/.test(e.date || "") : kind === "years" ? /^\\d{4}$/.test(e.date || "") : dateRe.test(e.date || "");\n  assert.ok(validDate, `${label}: invalid date format for ${kind}`);
  const unique = kind + ":" + e.date;
  assert.ok(!seen.has(unique), `${label}: duplicate date ${e.date}`);
  seen.add(unique);
  assert.ok(e.title_en && e.title_bn, `${label}: bilingual titles required`);
  assert.ok(Array.isArray(e.sections), `${label}: sections must be an array`);
  assert.ok(Array.isArray(e.mcqs), `${label}: mcqs must be an array`);
  for (const [si, section] of e.sections.entries()) {
    assert.ok(categories.has(section.cat), `${label}.sections[${si}]: unknown category ${section.cat}`);
    assert.ok(section.title_en && section.title_bn, `${label}.sections[${si}]: bilingual section titles required`);
    assert.ok(Array.isArray(section.items), `${label}.sections[${si}].items must be an array`);
    for (const [ii, item] of section.items.entries()) {
      assert.ok(item.en && item.bn, `${label}.sections[${si}].items[${ii}]: bilingual text required`);
      assert.ok(item.src, `${label}.sections[${si}].items[${ii}]: source name required`);
      urlOrEmpty(item.url, label + " item source");
    }
  }
  e.mcqs.forEach((q, qi) => checkMcq(q, label + ".mcqs[" + qi + "]"));
}
for (const kind of ["editions","months","years"]) store[kind].forEach((e,i)=>checkEdition(e,kind,i));

const digestDates = new Set();
for (const [i, digest] of store.digest.entries()) {
  assert.ok(dateRe.test(digest.date || ""), `digest[${i}]: invalid date`);
  assert.ok(!digestDates.has(digest.date), `digest[${i}]: duplicate date`);
  digestDates.add(digest.date);
  assert.ok(Array.isArray(digest.topics) && Array.isArray(digest.mcqs), `digest[${i}]: topics and mcqs arrays required`);
  digest.topics.forEach((topic, ti) => {
    assert.ok(categories.has(topic.cat), `digest[${i}].topics[${ti}]: invalid category`);
    assert.ok(topic.title_en && topic.title_bn, `digest[${i}].topics[${ti}]: bilingual titles required`);
    urlOrEmpty(topic.url, "digest topic");
  });
  digest.mcqs.forEach((q, qi) => checkMcq(q, `digest[${i}].mcqs[${qi}]`));
}
for (const [i, prep] of store.prep.entries()) {
  assert.ok(prep.id, `prep[${i}]: stable id required`);
  assert.ok(Array.isArray(prep.mcqs), `prep[${i}]: mcqs array required`);
  prep.mcqs.forEach((q, qi) => checkMcq(q, `prep[${i}].mcqs[${qi}]`));
}
const jobIds = new Set();
for (const [i, group] of store.jobs.entries()) {
  assert.ok(group.id, `jobs[${i}]: stable id required`);
  assert.ok(!jobIds.has(group.id), `jobs[${i}]: duplicate id ${group.id}`);
  jobIds.add(group.id);
  assert.ok(Array.isArray(group.items), `jobs[${i}]: items array required`);
  for (const [ji, job] of group.items.entries()) {
    assert.ok(job.id && (job.org_bn || job.org_en) && job.link, `jobs[${i}].items[${ji}]: id, organization and link required`);
    urlOrEmpty(job.link, "job circular");
  }
}

const html = readFileSync("index.html", "utf8");
const match = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(match, "index.html must contain the application script");
new Function(match[1]);
assert.ok(html.includes("data/store.json"), "app must load the shared store");
assert.ok(!html.includes("claude.use(") && !html.includes("sample.json("), "Claude Artifact runtime must not be required");
console.log("Current Affairs BD validation passed.");
console.log(`Editions: ${store.editions.length}; digest: ${store.digest.length}; prep groups: ${store.prep.length}; job groups: ${store.jobs.length}`);

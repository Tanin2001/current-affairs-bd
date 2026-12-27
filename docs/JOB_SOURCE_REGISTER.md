# Bangladesh Job Circular Source Register

Last reviewed: 2026-12-27 (Shomvob and published-job quality audit)

This register separates **official recruitment publishers** from **discovery portals**. A third-party listing is a lead only; the original employer circular and application portal remain authoritative.

## 1. Official government and public-sector sources

| Source | URL | Scope | Collector policy |
|---|---|---|---|
| Alljobs by Teletalk | https://alljobs.teletalk.com.bd/en | Central listing for many government, semi-government and autonomous bodies | Primary discovery source; current live Teletalk collector remains active |
| Bangladesh Public Service Commission | https://bpsc.gov.bd | BCS, non-cadre and commission recruitment notices | Check official notice and linked PDF; do not infer application deadline from search snippets |
| Bangladesh Bank e-Recruitment | https://erecruitment.bb.org.bd | Bankers' Selection Committee and participating bank recruitment | Official notice/application source; verify job ID, participating banks and deadline |
| Directorate of Primary Education | https://dpe.gov.bd | Primary teacher recruitment and notices | Official notice source; apply only through the circular's named portal |
| NTRCA | https://ntrca.gov.bd | Teacher registration and recruitment notices | Official notice source; distinguish registration exam from institution-level recruitment |
| Bangladesh Judicial Service Commission | https://bjsc.gov.bd | BJS / Assistant Judge recruitment | Official notice and PDF source |
| Bangladesh National Portal | https://bangladesh.gov.bd | Government ministry and department directory | Discovery only; follow through to the recruiting organisation |
| Bangladesh Water Development Board jobs | https://jobs.bwdb.gov.bd | BWDB recruitment | Official recruitment portal; validate circular PDF and deadline |

## 2. Private-sector discovery sources

| Source | URL | Scope | Collector policy |
|---|---|---|---|
| Bdjobs | https://www.bdjobs.com/ | Broad private-sector, NGO, bank, fresher and internship listings | Manual discovery link only. Its published `robots.txt` disallows general crawlers from the site; do not run an automated collector without explicit permission or an approved API/feed |
| CV Bazar | https://cvbazar.com/jobs/ | Private, NGO, bank, fresher and district-filtered listings | Manual discovery candidate; do not automate until its robots policy and permission for reuse are confirmed |
| CircularBD | https://www.circularbd.com/alljobs | Government, private and NGO circular discovery | Manual discovery candidate only; its public page currently flags the site as under construction |
| Probdjobs | https://probdjobs.com/ | Government and private job circular discovery | Manual link only; its Terms prohibit bulk scraping and automated bots without prior written permission |
| DhakaCareers | https://dhakacareers.com/jobs/ | Aggregated private listings | Secondary manual discovery link; no reliable automated parser is currently enabled |
| The CV Guy | https://thecvguy.net/jobs-and-careertips/ | Curated MNC, bank, NGO, corporate, graduate and internship roles | Manual discovery link. Page was publicly showing fresh listings dated 19 Dec 2026 during this review; each job still requires employer-page and deadline verification. No automated republication enabled |
| LinkedIn Jobs | https://www.linkedin.com/jobs/ | Employer and recruiter listings | Manual/discovery link only; no login scraping or automated collection in this free collector |

## 3. Rules before a job is published

1. Prefer the employer's official recruitment page or signed circular PDF.
2. Third-party aggregators may identify a vacancy, but the record must retain both the discovery URL and the employer/application URL when available.
3. Never invent a deadline, salary, vacancy count, qualification, location or apply URL.
4. Reject expired jobs. If the deadline is absent, require a reliable posting date and expire after a bounded age; never keep undated jobs indefinitely.
5. Deduplicate by employer + source job ID or canonical URL, not just title.
6. Keep the original circular link visible. Label aggregator-sourced records clearly.
7. Do not collect personal recruiter contact details, scrape behind logins, defeat bot checks, or use paid API/scraper services.
8. A source outage is not proof that there are no vacancies. Preserve only plausibly current prior records and mark the source as unavailable.
9. Separate Government, Bank, Education, Private, NGO/Development, Internship and Overseas categories where the existing site schema supports them.
10. A job is not verified merely because an aggregator marks it “open”; verify the employer page and closing date.

## 3A. Additional verified discovery sources (reviewed 2026-12-20)

| Source | URL | Research finding | Use in this project |
|---|---|---|---|
| The CV Guy | https://thecvguy.net/jobs-and-careertips/ | Public feed showed current bank, MNC, corporate, NGO and graduate listings dated 19 Dec 2026, with employer apply links described on the page | Added to Private Jobs portal links; manual discovery only until reuse/automation terms are confirmed |
| Alo Ghor Jobs | https://aloghor.com/jobs/ | Public jobs page exposes government, private, bank and NGO categories and an RSS label, but visible sample listings included records 11–12 months old | Added as a manual discovery link only; stale records mean never infer active status from its category page |
| DhakaCareers | https://dhakacareers.com/jobs/ | Public page displays private-sector listings and separate government listings; its own page also shows expired government posts | Manual discovery only; verify employer and closing date |
| JobShathi | https://jobshathi.com/sources | Its source disclosure says circulars are drawn from Teletalk and official employer portals, and links back to original notices | Useful official-source discovery guide; not a private vacancy source |
| Careerjet Bangladesh | https://www.careerjet.com.bd/ | Job-search aggregator; free API terms restrict storing job links/data and full descriptions | Not used for scheduled storage under the no-cost requirement |

The website's Private Jobs portal list now includes The CV Guy and Alo Ghor. The government portal list also includes the Ministry of Public Administration, Bangladesh Railway, Bangladesh Police, Department of Livestock Services, Bangladesh Shipping Corporation and Bangladesh Coast Guard.

## 4. Current implementation status

- Government: the Teletalk live-jobs list is the only automated vacancy collector currently enabled. The probe monitors additional official portals, but reachability alone does not mean their vacancies are parsed or published.
- Private: no third-party private-job scraper is currently enabled. Bdjobs automation is disabled because its `robots.txt` disallows general crawlers. DhakaCareers, CV Bazar, Chakrie, CircularBD, Probdjobs and The CV Guy remain discovery links only until their access terms and automation permissions are verified.
- `scripts/job_source_probe.py` records reachability and basic page signals for official and private portals in `data/job_source_health.json`. This is a source-health report, not proof that a vacancy is open or that every circular has been collected.
- The workflow validates JSON and curated Current Affairs before publishing. A successful workflow run confirms code execution and validation; it does not mean every listed job portal has been automated.


## 5. Robots and permission review (2026-12-19)

The Bdjobs `robots.txt` includes a wildcard rule disallowing general crawlers from its site. The automated Bdjobs collector has therefore been removed from the scheduled workflow. Bdjobs remains linked in the website for people to browse manually. An official public API or written permission would be required before automated collection is reconsidered.

Probdjobs' published Terms and Conditions prohibit bulk scraping and automated bots/spiders without prior written permission. CV Bazar and CircularBD are useful public discovery candidates, but their automation permissions have not been established. They remain manual links only. Never infer permission from the fact that a page can be opened in a browser or indexed by a search engine.

The project should prefer official employer/agency vacancy pages, official RSS feeds, and documented APIs. If a third-party aggregator is considered later, first review its robots policy and terms, request permission if needed, and store only the minimum metadata plus the original employer application/circular URL.

## 6. Expanded official portal watchlist (reviewed 2026-12-19)

The Bangladesh National Portal's recruitment-services directory lists the following organisation-specific application portals. They are added to the non-invasive health probe; inclusion here does **not** mean a live vacancy is currently open.

| Authority / portal | Official link | Intended coverage | Automation status |
|---|---|---|---|
| National Job Portal (beta) | https://sqtc.jobs.gov.bd/ | Central government vacancy discovery | Probe only; verify each employer notice |
| BPSC Teletalk | https://bpsc.teletalk.com.bd/ | BCS and non-cadre application flow | Application portal; circular details remain on BPSC |
| PWD Teletalk | https://pwd.teletalk.com.bd/ | Public Works Department recruitment | Probe only; circular is authoritative |
| PWD HRIS | https://hris.pwd.gov.bd/ | Public Works Department recruitment workflow | Probe only; do not treat login page as a vacancy list |
| BIWTA | http://jobsbiwta.gov.bd/website/ | Inland water transport authority recruitment | Probe only |
| BADC Teletalk | http://badc.teletalk.com.bd/ | Agricultural Development Corporation recruitment | Probe only |
| BJRI Teletalk | http://bjri.teletalk.com.bd/ | Bangladesh Jute Research Institute recruitment | Probe only |
| Department of Livestock Services | http://job.dls.gov.bd/ | Livestock Services recruitment | Probe only |
| Bangladesh Shipping Corporation | https://job.bsc.gov.bd/ | Shipping Corporation recruitment | Probe only |
| Bangladesh Coast Guard | https://jobs.coastguard.gov.bd/ | Coast Guard recruitment | Probe only |
| Bangladesh Computer Council | https://recruitment.bcc.gov.bd/exam/?lang=en | Government e-recruitment service | Probe only; platform may serve multiple agencies |

The expanded `scripts/job_source_probe.py` checks these alongside BPSC, Bangladesh Bank, DPE, NTRCA, BJSC, BWDB and the private discovery sites. Probes run concurrently with bounded timeouts to avoid making the scheduled workflow wait on slow portals. The probe records reachability and page signals only; it does not create job records or infer that a vacancy is open.

**Next integration rule:** only add a dedicated collector when the portal exposes a stable public vacancy index or official circular feed with parseable dates and canonical links. Login pages, application forms and inaccessible pages remain reference links, not scraped sources. Do not bypass CAPTCHA, login, bot protection or access controls.



## 7. Expanded private-sector discovery research (2026-12-19)

The following public job boards were found during a wider search. They materially improve the manual discovery coverage, but **are not automatically scraped** until their robots rules, terms and a stable public feed/API have been checked. Public search indexing is not permission to crawl or republish listings.

| Source | Public jobs page | What it offers | Current use |
|---|---|---|---|
| Job Bangla | https://jobbangla.bd/en/jobs | Bangla/English private, government and NGO listings; filters for location, category, job type and experience; claims pre-publication review | Manual discovery candidate; verify each listing on employer's own page |
| Worklybd | https://www.worklybd.com/jobs | Large Bangladesh job board including employer postings and company career-page openings; public listing timestamps | Manual discovery candidate; prefer employer's original application link |
| Chakrie | https://chakrie.com/jobs/jobs-in-bangladesh/ | Live-job search with company, location, deadline and application information | Manual discovery candidate; check employer and deadline |
| Circular BD (circularbd.net) | https://circularbd.net/ | Bangladesh government/private circular headlines, including dated recent posts | Manual discovery candidate; verify source circular and exact deadline |
| CircularBD (circularbd.com) | https://www.circularbd.com/alljobs | Government/private/NGO categories and deadline filters | Manual discovery candidate; older records can appear in the list, so enforce date checks |
| Bikroy Jobs | https://bikroy.com/jobs | Broad classifieds-style job listings across Bangladesh | Low-priority manual lead only; employer identity and legitimacy need strong verification |
| Careerjet Bangladesh | https://www.careerjet.com.bd/ | Job search aggregator; offers a publisher search API | Not suitable for scheduled storage: its free API terms prohibit storing job links/data and full descriptions; paid Job Data API is outside the no-cost requirement |

### Integration decision

- Do not scrape the new portals merely because search engines can read them. The new probe checks their `robots.txt` policies and records the result in `data/job_source_health.json`.
- If a portal explicitly permits automated indexing and its terms permit reuse, a future parser may collect only title, employer, location, posting/deadline dates and a canonical link. Re-check the employer's own career page before showing an item as verified.
- If permission is unclear, blocked, or disallowed, keep the source as a user-clickable discovery link. This avoids bot-block bypasses, account scraping and copyright/terms issues.
- Do not use Careerjet's free publisher API to cache jobs: its own FAQ says storing job links and job data is not allowed. The paid data API is excluded.
- Bikroy is a classifieds marketplace, not a curated circular archive. Treat it as a weak lead and never publish unverified posts as formal job circulars.

### Private-sector collection status

There is still no compliant, verified free automated private-sector feed configured. The website should continue to expose a clearly labelled **Private Jobs – Browse Sources** list until an approved feed or employer-authorised integration is available. This is more accurate than showing an empty “live private jobs” count or inventing circulars.


## 8. Additional private and NGO job discovery research (2026-12-19)

A wider review identified additional active Bangladesh job portals. These are now exposed in the website's Private Jobs portal list as **manual discovery links**. Their public listings are useful for finding leads, but automated collection is not enabled until each site's robots policy, terms and data-reuse permission are confirmed.

| Source | Public listing page | Observed coverage / useful fields | Integration decision |
|---|---|---|---|
| MyJobs | https://myjobs.com.bd/posted-jobs | Public job index with category, division and deadline filters; page advertises thousands of jobs and vacancies | Manual discovery; inspect robots/terms and employer link before considering a parser |
| Shomvob | https://app.shomvob.co/all-jobs/ | Public listings include employer, location, job type, salary where supplied, experience, vacancies, deadline and posted age | Manual discovery; confirm employer and circular before publication |
| Chakrie | https://chakrie.com/jobs/jobs-in-bangladesh/ | Public listings include company, location, qualification, experience and deadline; portal says expired jobs are removed | Manual discovery; no automated reuse permission established |
| Job.com.bd | https://job.com.bd/ | Public private-sector categories include accounting, IT, sales, garments, medical, NGO and education | Manual discovery; no verified public feed/API or reuse permission |
| Job Bangla | https://jobbangla.bd/en/jobs | Public private, government and NGO job discovery with filters | Manual discovery; verify employer's own application page |
| Worklybd | https://www.worklybd.com/jobs | Private job listings and company career-page leads | Manual discovery; verify source and permissions |
| Skill Jobs | https://skill.jobs/ | Skills-based hiring and job discovery across sectors | Manual discovery; verify original employer vacancy |
| JagoJobs | https://jagojobs.com/ | Bangladesh job circular discovery | Manual discovery; verify each circular |
| Youth Opportunities | https://www.youthop.com/bd/ | Internships, fellowships, scholarships, competitions and early-career opportunities | Separate opportunity discovery; not a general private-job feed |
| Circular BD | https://circularbd.net/ | Government and private circular headlines | Manual discovery; verify dates and source circular |
| LinkedIn Jobs | https://www.linkedin.com/jobs/ | Employer-published vacancies and recruiter listings | User-opened discovery only; no login scraping or automated collection |

### Evidence and constraints

- Bdjobs' current public page advertises thousands of live jobs, but this project must not crawl it while the recorded robots policy disallows general crawlers. The public site remains a manual link.
- SearchAPI's Bdjobs endpoint requires an API key; Apify's scraper is usage-priced. Both conflict with the project's no-paid-API/no-token requirement.
- Careerjet's free publisher API is not suitable for this site's cached job database: its FAQ says the free API does not allow storing job links or job data. Its paid Job Data API is outside the project requirement.
- Public page availability or search-engine indexing is not permission to scrape or republish. Do not bypass login, CAPTCHA, bot checks or access restrictions.
- When a user discovers a vacancy on any portal, publish it only after checking the employer's own career page or official circular. Store the employer's application/circular URL, the exact deadline and a clear source label.
- The website's Private Jobs panel now provides a wider set of direct browse links. This is a functional fallback, **not** a claim that private-sector jobs are automatically collected.

### Updated implementation status

- Government jobs: Teletalk official live-list collector remains automated; additional official agency portals remain monitored or linked until a stable official vacancy index can be parsed safely.
- Private jobs: expanded discovery portal links are available in the website. Automated private collection remains disabled because no compliant, verified free feed has yet been established.
- Do not label the private sector "live collected" or report an automated private-job count until a permitted feed is implemented and its output is verified.


## 8. Additional private-sector and government discovery research (2026-12-19)

A further public-web review identified several additional sources with current job listings. Search-engine visibility and public HTML do not by themselves grant permission to bulk scrape or republish. These sources are added as discovery references, not enabled vacancy collectors.

| Source | Public page | Observed value | Integration decision |
|---|---|---|---|
| Job Bangla | https://jobbangla.bd/en/jobs | Searchable private, NGO and government listings; page advertises 2,500+ jobs, filters and reviewed listings | Strong manual discovery candidate. No documented public feed/API or verified reuse permission established in this review; do not scrape yet |
| Worklybd | https://www.worklybd.com/jobs | Large searchable Bangladesh listing page with posting timestamps, employer, location and job type | Strong manual discovery candidate. Verify employer/source URL and terms/robots before automation |
| MyJobs.com.bd | https://myjobs.com.bd/posted-jobs | Searchable job listings, categories, location, posting and deadline filters | Manual discovery candidate; no documented open feed/API verified |
| Niyog | https://jobs.niyog.co/ | Aggregates jobs from portals, social media, direct company websites and newspapers; provides original source links | Useful lead-discovery page; verify every item at original source; no permitted public bulk feed verified |
| JagoJobs | https://www.jagojobs.com/ | Government, bank, NGO, female and other categories | Manual discovery candidate; confirm employer and deadline at original circular |
| JobShathi | https://jobshathi.com/sources | Tracks 254 government offices; says it checks official sources nightly and links each circular to the original PDF/source | High-value government discovery/reference source. Not an official government service and no public data API/feed or reuse permission established; use as a human lead, verify original official PDF |
| Chakri.site | https://www.chakri.site/about | Free job search site; says it normalizes/deduplicates company ATS postings and exposes CLI/HTTP API | Potential technical reference, but API requires an API key; not a no-token integration for this project |
| CircularBD | https://www.circularbd.com/alljobs | Government/private/NGO list and deadline filters | Page currently identifies itself as under construction; do not rely on as a live automated source |
| Careerjet Bangladesh | https://www.careerjet.com.bd/partners/api/terms-and-conditions | Free publisher search API exists | Not suitable for this project's independent stored job database: its terms prohibit bulk collection and maintaining an independent job index; paid data API excluded |

### Research conclusions

- The most useful additional private-sector lead sources are Job Bangla, Worklybd, MyJobs and Niyog. They improve manual discovery but are not yet approved automated feeds.
- JobShathi materially expands government-office coverage (254 tracked authorities according to its own source page), but it is a private service. Treat its entries as leads and confirm against the original agency notice/PDF.
- Chakri.site's advertised API is not anonymous/no-token; its own documentation says API access requires an API key. Do not build a token-dependent integration against the user's stated requirement.
- Careerjet's free publisher API is contractually unsuitable for storing listings in this project's own database. Do not use it as a workaround.
- Do not scrape Bdjobs while its robots policy disallows general crawlers, and do not automate other third-party portals until their robots rules, terms and reuse permissions have been checked.
- The website should distinguish **Live verified jobs** (only records checked against the employer/official source and a current deadline) from **Browse job sources** (external discovery links). This avoids presenting a source's advertised total as the project's own verified live-job count.

### Remaining blocker

As of this review, the repository has a working official Teletalk collection path, but no compliant, verified, free, no-token automated feed for broad private-sector jobs has been established. This is a genuine source-permission/data-access limitation, not a parser bug. Keep private-sector source links visible and do not fabricate an automated count. Part 3 is not complete until an authorised feed or employer-approved source integration is available and end-to-end publication is verified.


## 9. Humanitarian and development-sector job source

**ReliefWeb Jobs** (https://reliefweb.int/jobs) is added as a separate NGO / humanitarian job discovery link. ReliefWeb also provides a documented read/search API at https://api.reliefweb.int/v2/jobs. Its records can include Bangladesh as a country, job title, source organisation, creation and closing dates, application instructions and canonical listing URL.

API integration is technically promising but not yet enabled: every request now requires a pre-approved, unique `appname`, which must be requested from ReliefWeb and approved. The API terms also require compliance with reuse limits and the rights of the original posting organisations. Do not hard-code an unapproved appname or treat the endpoint as unrestricted public-domain content. Once an approved appname exists, a Bangladesh-country query can be evaluated for a no-token read-only collector; each posting must still be checked against its publisher's conditions and deadline.

Reference documentation:
- https://apidoc.reliefweb.int/
- https://apidoc.reliefweb.int/read/resources/jobs/
- https://response.reliefweb.int/terms


## 10. Jobbar discovery (2026-12-19)

**Jobbar / Jobbar Bhai** (https://jobbar.ai/ — confirm the live canonical URL before adding a production link) was reported by The Business Standard on 19 December 2026 as a new Dhaka University Mirai Lab job-search platform. The report says its job notices are gathered from BPSC, Teletalk, Bangladesh Bank, NTRCA, Bdjobs, LinkedIn and national newspapers; it sorts by deadline and highlights vacancies closing within 72 hours. It is a promising cross-source discovery tool, but it is not an official government source and no public API/feed or data-reuse licence was established in this review. Use it as a manual lead only and verify each vacancy against the original employer/official circular.

Source: https://www.tbsnews.net/bangladesh/education/du-team-develops-ai-powered-jobbar-bhai-help-jobseekers-1637236


### Jobbar live-source verification update

The canonical platform URL is **https://jobbar.labmirai.org/jobs** (not the unverified jobbar.ai guess). On 19 December 2026, its public indexed pages showed 14,987 total notices and 7,678 marked open; a closing-soon filter showed 1,146 notices. These are the platform's own live counters, not independently verified vacancy totals for this project. The page states that listings come from government and private sources and warns applicants to check original circular PDFs because deadlines may change. This makes Jobbar the strongest additional manual discovery portal found in this review. No public API, feed, or reuse licence was found; do not bulk copy its listings into this project's database without permission.

- Jobbar all jobs: https://jobbar.labmirai.org/jobs
- Jobbar closing soon: https://jobbar.labmirai.org/jobs?status=closing
- Platform homepage: https://jobbar.labmirai.org/
- Independent launch coverage: https://www.tbsnews.net/bangladesh/education/du-team-develops-ai-powered-jobbar-bhai-help-jobseekers-1637236


## 11. Runtime robots-probe update (2026-12-20)

The published source-health probe completed at **2026-12-20T00:02:29Z**. It reported 28 of 41 endpoints reachable. The following results are limited to HTTP reachability and the tested path's wildcard robots rules; they are not terms-of-service approval or permission to republish vacancy data.

| Source | Robots endpoint | Tested jobs path | HTTP | Wildcard crawler allowed | Decision |
|---|---|---|---:|---:|---|
| Bdjobs | https://bdjobs.com/robots.txt | https://bdjobs.com/h/jobs/ | 200 | No | Keep manual-only; no automated collection |
| DhakaCareers | https://dhakacareers.com/robots.txt | https://dhakacareers.com/jobs/ | 200 | Yes | Robots does not block the tested path, but terms/data-reuse permission and stable structured parsing remain unverified; no automated collection |
| Chakrie | https://chakrie.com/robots.txt | https://chakrie.com/jobs/jobs-in-bangladesh/ | 200 | Yes | Robots does not block the tested path, but terms/data-reuse permission and stable structured parsing remain unverified; no automated collection |

This corrects an overly broad reading of the earlier source notes: DhakaCareers and Chakrie are **not disallowed by the tested wildcard robots rules**. They are still not approved automated sources because robots permission alone does not grant a licence to copy, store or republish job data. The current scheduled workflow therefore correctly retains manual discovery links and does not create private job records from these portals.

The latest published `data/store.json` still reports the DhakaCareers private collector as `error`, with zero active private records and `changed=false`. The workflow's source-health report is the evidence for the robots result; `collectorStatus` alone is not treated as proof of a vacancy or publication.

## 8. Fresh private-source permission review (2026-12-24)

- **Chakrie**: its public Terms & Conditions state that users must not scrape the platform without authorization. Its robots policy allowing access to the public jobs path is not sufficient permission to extract and republish vacancy data. Keep Chakrie as a human-reviewed discovery link only unless the site owner gives written authorization or documents an approved API/feed. Terms: https://chakrie.com/terms/ . Current example detail pages expose employer, title, deadline, location, salary, eligibility and an employer-site apply action, but this does not override the Terms.
- **Bdjobs**: the current probe reports the general jobs path disallowed in its robots policy. Do not automate collection without an approved API/feed or written permission. Search-engine indexed job-detail pages may be used for human research, not as authorization for scheduled crawling.
- **The CV Guy**: public detail pages can expose employer, title, salary, location, deadline and a direct employer/ATS application route. The source's automation/reuse terms have not yet been confirmed. Keep it as manual discovery only until permission is established; do not treat a robots allow result alone as a reuse license.
- A source page being publicly readable, searchable, or robots-allowed is not enough to publish a recurring scraper. Any future collector must use a documented feed/API or written permission, retain the original employer application URL, and validate the employer's own notice and deadline.


## 12. Shomvob and latest published-data audit (2026-12-27)

### Shomvob private-job discovery

- Public listing index: https://app.shomvob.co/all-jobs/
- Public category examples: https://app.shomvob.co/all-jobs/?job_type=299 (software/IT category), https://app.shomvob.co/all-jobs/?job_type=331 (retail sales), and https://app.shomvob.co/all-jobs/?job_type=336 (customer-service category).
- The public index exposes employer, title, location, employment type, salary where supplied, experience, vacancy count and deadline. Current search-indexed examples include Lead Soft IT BD (Merchant Officer, deadline 29 Dec 2026), AR Travel Agency (Executive Officer, deadline 28 Dec 2026), and Omega Foods (Telesales Executive, deadline 15 Jan 2027). These are discovery leads only; verify each detail page, employer and application route before any publication.
- Terms: https://shomvob.com/terms-of-service . The reviewed terms explain job-posting responsibility and user-content licensing, but do not provide a clear public licence for bulk extraction/republication of employer job advertisements. No documented public jobs API/feed or explicit reuse permission was established in this review.
- Decision: add/retain Shomvob as a manual Private Jobs discovery link only. Do not build a scheduled scraper or copy its listing content until Shomvob confirms an authorised feed/API or grants written permission. Contact: https://shomvob.com/contact .

### Published government-job quality audit

The latest successful priority run on 2026-12-27 published a Teletalk group containing 81 source records. Of these, 20 were marked open and 61 not-listed; no expired record was marked open on the publication date. This is a status snapshot, not proof that all 81 notices have complete circular details.

A field audit of those 81 source records found:
- 81 salary values were absent or represented as zero by the source API.
- 54 records had no separate circular PDF URL (the official application portal URL was still present).
- Employer and post title were present for all 81 records, and all had an end date.
- The source API note explicitly directs applicants to the linked official circular for grade, eligibility, fees and final instructions. Therefore those fields must not be invented or represented as independently verified by the collector.

The collector should continue to publish only source-provided values, preserve the official application portal, and attach a separate circular URL only when the official notice is discoverable. Missing salary/eligibility/circular fields should remain visibly unavailable rather than be guessed. The next safe enrichment step is to resolve official circular PDFs for currently open Teletalk employers, in bounded batches, and extract post-specific grade/pay scale and eligibility from those PDFs without changing unrelated records.

### Current publication snapshot

- Priority workflow: https://github.com/Tanin2001/current-affairs-bd/actions/runs/52039151963 (run 361, scheduled, success).
- Publication commit: a9017629ed54175b0bd8a4011011620690ded90a.
- Published data timestamp: 2026-12-27T07:39:05+06:00.
- Curated archive: 91 records (2024: 11; 2025: 27; 2026: 53), exactly the two English categories Bangladesh Affairs and International Affairs, 99 bilingual MCQs.
- 13 curated records still have empty facts arrays; structural validation currently permits this and editorial enrichment remains unfinished.
- Private collector status: no verifiable current private listings with source-reported deadlines; zero private records published. This is preferable to publishing deadline-free listings as active.
- Pages deployment: https://github.com/Tanin2001/current-affairs-bd/actions/runs/52039252059 (success). The canonical GitHub Pages URL is https://tanin2001.github.io/current-affairs-bd/; independent browser verification was not completed in this run.


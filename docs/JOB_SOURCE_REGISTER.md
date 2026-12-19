# Bangladesh Job Circular Source Register

Last reviewed: 2026-12-19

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
| CV Bazar | https://cvbazar.com/jobs/ | Private, NGO, bank, fresher and district-filtered listings | Manual discovery candidate; do not automate until its robots policy and permission for reuse are confirmed |\n| CircularBD | https://www.circularbd.com/alljobs | Government, private and NGO circular discovery | Manual discovery candidate only; its public page currently flags the site as under construction |\n| Probdjobs | https://probdjobs.com/ | Government and private job circular discovery | Manual link only; its Terms prohibit bulk scraping and automated bots without prior written permission |\n| DhakaCareers | https://dhakacareers.com/jobs/ | Aggregated private listings | Secondary manual discovery link; no reliable automated parser is currently enabled |
| The CV Guy | https://thecvguy.net/jobs-and-careertips/ | Curated MNC, bank, NGO and corporate roles | Secondary discovery candidate only. Check each employer's own career page and verify deadline before publishing; page freshness/automated access needs runtime testing |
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

## 4. Current implementation status

- Government: the existing Teletalk live-jobs collector remains the automated vacancy feed. The source probe also checks the official portals listed above, but a reachable website is not the same as an automatically parsed vacancy feed.
- Private: `scripts/bdjobs_collector.py` is wired into the scheduled GitHub Actions workflow. It stores only public structured listing metadata (title, employer, location, posting/deadline dates and source URL); it does not copy full job descriptions.
- Bdjobs has no public official API identified for this free project. The collector uses public pages only and fails safely if structured vacancy data is unavailable; it does not bypass login or bot controls.
- DhakaCareers remains a registered secondary discovery link. Its legacy parser is not treated as a verified live feed unless a run successfully parses current listings.
- `scripts/job_source_probe.py` records reachability and basic page signals for official and private portals in `data/job_source_health.json`. This is a source-health report, not proof that a vacancy is open or that every circular has been collected.
- The workflow validates job records and JSON before publishing. A successful workflow run confirms code execution and validation; the Bdjobs health status and non-zero active listing count must be checked separately before describing private collection as operational.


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


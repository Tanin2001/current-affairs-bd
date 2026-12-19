# Current Affairs Source Register

Last reviewed: 2026-12-19

This register documents the RSS inputs used by `scripts/live_collector.py`.
RSS headlines are discovery leads only. They are not automatically treated as
verified exam facts. Curated records must retain an original source URL and
receive editorial/date verification before being promoted to
`data/current_affairs.json`.

## Integrated Bangladesh sources

| Publisher | Feed | Language | Role | Evidence / caveat |
|---|---|---:|---|---|
| Bangla Tribune | https://www.banglatribune.com/feed/ | Bangla | General Bangladesh news | Feed monitor reported active and recent posts on 2026-12-19. |
| Prothom Alo | https://www.prothomalo.com/stories.rss | Bangla | General Bangladesh and international news | Feed monitor reported active and recent posts on 2026-12-19. |
| bdnews24 | https://prod-qt-images.s3.amazonaws.com/production/bdnews24-english/feed.xml | English | National and international news | Feed monitor reported active and recent posts on 2026-12-19. |
| The Business Standard | https://www.tbsnews.net/top-news/rss.xml | English | Economy, policy and national news | Feed monitor reported active and recent posts on 2026-12-19. |
| The Daily Star | https://www.thedailystar.net/frontpage/rss.xml | English | Front-page Bangladesh and world news | Listed as a standard publisher RSS endpoint; must be checked by each collector run. |
| Dhaka Tribune | https://www.dhakatribune.com/feed/ | English | Bangladesh, politics and business | RSS endpoint listed by feed directories; must be checked by each collector run. |
| Jago News 24 | https://www.jagonews24.com/rss/rss.xml | Bangla | Bangladesh news | Candidate endpoint; runtime check required. |

## Integrated international sources

| Publisher | Feed | Language | Role | Evidence / caveat |
|---|---|---:|---|---|
| BBC World | https://feeds.bbci.co.uk/news/world/rss.xml | English | International developments | Existing collector source; monitor freshness and parser output. |
| UN News | https://news.un.org/feed/subscribe/en/news/all/rss.xml | English | UN, diplomacy and global affairs | Existing collector source; recent parseable items were absent in one prior check, so monitor closely. |

## Sources removed from the active list

- Bangla News 24: previous collector check showed HTTP 404 / stale content.
- New Age: previous collector check showed HTTP 403.

These are not blacklisted permanently. They may be reconsidered if their publishers restore stable, permitted feeds.

## Editorial and technical rules

1. Fetch each feed independently with bounded retries and timeouts.
2. A failure from one publisher must not stop other feeds or job collection.
3. Record per-feed status, item count and error message.
4. Filter for exam-relevant topics; exclude routine crime, accidents,
   entertainment and low-value local incidents.
5. Preserve publisher, canonical URL, publication date and source language.
6. Treat all feed items as unverified leads (`verified: false`).
7. Cross-check material facts against primary/official sources before
   promotion into the curated archive.
8. Publish short original summaries and link back to the publisher; do not
   republish full copyrighted articles.
9. Do not claim a feed is live merely because its URL is listed. Runtime
   collector status is the operational source of truth.

## Research references

- Bangladesh feed registry: https://inklinenews.com/feeds/bangladesh/
- Bangladesh RSS directory: https://github.com/plenaryapp/awesome-rss-feeds
- Feeder's current Bangla Tribune feed listing: https://feeder.co/discover/4e490c9ed0/banglatribune-com
- Feeder's current Prothom Alo feed listing: https://feeder.co/discover/932b5db7c0/prothomalo-com
- Feeder's current bdnews24 feed listing: https://feeder.co/discover/cf504de908/bdnews24-com
- Feeder's current TBS feed listing: https://feeder.co/discover/4d1a2ca21a/tbsnews-net

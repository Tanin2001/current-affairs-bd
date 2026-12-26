#!/usr/bin/env python3
"""Offline regression tests for bilingual enrichment and feed deduplication."""
import unittest
from unittest.mock import patch

import live_collector as collector
import current_affairs_watch as watch


class CollectorQualityTests(unittest.TestCase):
    def test_alljobs_normalizer_preserves_employer_salary_location_and_dates(self):
        item = collector._normalize_alljobs_record({
            "job_primary_id": "test-1",
            "job_title": "Assistant Officer",
            "job_title_bn": "সহকারী কর্মকর্তা",
            "org_name": "Example Public Authority",
            "org_name_bn": "উদাহরণ কর্তৃপক্ষ",
            "published_date": "2026-12-20",
            "application_start_date": "2026-12-22",
            "deadline_date": "2027-01-10",
            "salary": "Tk. 22,000-53,060",
            "job_location": "Dhaka",
            "job_type": "Full Time",
            "application_site_url": "https://example.teletalk.com.bd/",
            "vacancy": "5",
        }, "government", {})
        self.assertEqual(item["org_en"], "Example Public Authority")
        self.assertEqual(item["title_en"], "Assistant Officer")
        self.assertEqual(item["salary"], "Tk. 22,000-53,060")
        self.assertEqual(item["location"], "Dhaka")
        self.assertEqual(item["publishedAt"], "2026-12-20")
        self.assertEqual(item["jobType"], "Full Time")
        self.assertEqual(item["end"], "2027-01-10")

    def test_alljobs_normalizer_rejects_rows_without_employer_or_title(self):
        base = {"job_primary_id": "test-2", "job_title": "Assistant", "deadline_date": "2027-01-10"}
        self.assertIsNone(collector._normalize_alljobs_record(base, "government", {}))
        base["org_name"] = "Example Authority"
        base["job_title"] = ""
        self.assertIsNone(collector._normalize_alljobs_record(base, "government", {}))

    def test_private_alljobs_listing_requires_a_future_deadline(self):
        base = {
            "job_primary_id": "private-test-1",
            "job_title": "Accounts Officer",
            "org_name": "Example Ltd",
        }
        self.assertIsNone(collector._normalize_alljobs_record(base, "private", {}))
        base["deadline_date"] = "2027-01-10"
        item = collector._normalize_alljobs_record(base, "private", {})
        self.assertEqual(item["end"], "2027-01-10")

    def test_private_alljobs_listing_rejects_expired_deadline(self):
        base = {
            "job_primary_id": "private-test-2",
            "job_title": "Accounts Officer",
            "org_name": "Example Ltd",
            "deadline_date": "2026-12-25",
        }
        self.assertIsNone(collector._normalize_alljobs_record(base, "private", {}))

    def test_priority_job_retention_requires_a_valid_future_deadline(self):
        import priority_refresh
        today = collector.TODAY
        self.assertTrue(priority_refresh.is_current_job_record(
            {"sector": "government", "end": (today + __import__("datetime").timedelta(days=1)).isoformat()}, today
        ))
        self.assertFalse(priority_refresh.is_current_job_record({"sector": "private"}, today))
        self.assertFalse(priority_refresh.is_current_job_record(
            {"sector": "government", "end": (today - __import__("datetime").timedelta(days=1)).isoformat()}, today
        ))
    def test_jagojobs_home_parser_keeps_only_private_employers(self):
        page = """
        <a href="/company-jobs/358">RFL Group</a>
        <a href="/sales-marketing/211377">Sales Representative (SR)</a>
        <a href="/sales-marketing/211376">Sales Executive (Showroom/ Retail Chain)</a>
        <a href="/company-jobs/358">view all Jobs</a>
        <a href="/company-jobs/88">Bangladesh Bureau of Statistics</a>
        <a href="/government/220001">Office Support Staff</a>
        """
        parser = collector.JagoJobsHomepageParser()
        parser.feed(page)
        self.assertEqual([x["id"] for x in parser.entries], ["211377", "211376"])
        self.assertEqual(parser.entries[0]["company"], "RFL Group")

    def test_jagojobs_deadline_and_published_dates_are_parsed(self):
        published, deadline = collector.parse_jagojobs_detail_dates(
            "<html><div>Published 28 November 2026</div><div>Deadline : 30 Dec 2026</div></html>"
        )
        self.assertEqual(published, "2026-11-28")
        self.assertEqual(deadline, "2026-12-30")

    def test_jagojobs_dates_support_jsonld_iso_and_bangla_formats(self):
        published, deadline = collector.parse_jagojobs_detail_dates(
            '<script type="application/ld+json">{"@type":"JobPosting","datePosted":"2026-12-20","validThrough":"2026-12-23T23:59:00+06:00"}</script>'
        )
        self.assertEqual(published, "2026-12-20")
        self.assertEqual(deadline, "2026-12-23")

        published, deadline = collector.parse_jagojobs_detail_dates(
            "<div>প্রকাশিত: ২০ ডিসেম্বর ২০২৬</div><div>আবেদনের শেষ তারিখ: ২৩ ডিসেম্বর ২০২৬</div>"
        )
        self.assertEqual(published, "2026-12-20")
        self.assertEqual(deadline, "2026-12-23")

    def test_jagojobs_requires_deadline_or_recent_publication_date(self):
        today = collector.dt.date(2026, 12, 22)
        self.assertFalse(collector.jagojobs_listing_is_current("", "", today))
        self.assertFalse(collector.jagojobs_listing_is_current("2026-10-01", "", today))
        self.assertTrue(collector.jagojobs_listing_is_current("2026-12-01", "", today))
        self.assertTrue(collector.jagojobs_listing_is_current("", "2026-12-23", today))
        self.assertFalse(collector.jagojobs_listing_is_current("", "2026-12-21", today))
        self.assertFalse(collector.jagojobs_listing_is_current("not-a-date", "", today))

    def test_jagojobs_cached_records_reject_blog_and_details_links(self):
        self.assertFalse(collector.is_valid_jagojobs_job_record({
            "title_en": "বিস্তারিত",
            "link": "https://jagojobs.com/blog/bn/68",
        }))
        self.assertTrue(collector.is_valid_jagojobs_job_record({
            "title_en": "Sales Representative (SR)",
            "link": "https://jagojobs.com/sales-marketing/211377",
        }))

    def test_jagojobs_homepage_ignores_employer_blog_links(self):
        parser = collector.JagoJobsHomepageParser()
        parser.feed(
            '<a href="/company-jobs/18">RFL Group</a>'
            '<a href="/sales-marketing/211377">Sales Representative (SR)</a>'
            '<a href="/blog/bn/68">বিস্তারিত পড়ুন</a>'
        )
        self.assertEqual(len(parser.entries), 1)
        self.assertEqual(parser.entries[0]["title"], "Sales Representative (SR)")
        self.assertIn("/sales-marketing/211377", parser.entries[0]["url"])

    def test_jagojobs_private_employer_filter_excludes_government_offices(self):
        self.assertTrue(collector.is_private_jagojobs_employer("PRAN Group"))
        self.assertTrue(collector.is_private_jagojobs_employer("RFL Group"))
        self.assertFalse(collector.is_private_jagojobs_employer("Bangladesh Bureau of Statistics"))
        self.assertFalse(collector.is_private_jagojobs_employer("Ministry of Education"))

    def test_canonical_url_removes_tracking_and_fragment(self):
        self.assertEqual(
            collector.canonical_url("HTTPS://Example.com/news/story/?utm_source=rss&fbclid=abc#top"),
            "https://example.com/news/story",
        )

    def test_cross_feed_deduplication_keeps_newest_canonical_article(self):
        entries = [
            {"url": "https://example.com/story?utm_source=feed-a", "publishedAt": "2026-12-19T08:00:00Z", "title": "Older copy"},
            {"url": "https://example.com/story?utm_source=feed-b", "publishedAt": "2026-12-19T09:00:00Z", "title": "Newest copy"},
            {"url": "https://example.com/another?id=2", "publishedAt": "2026-12-19T07:00:00Z", "title": "Separate story"},
        ]
        result = collector.deduplicate_feed_entries(entries)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["title"], "Newest copy")
        self.assertEqual({x["title"] for x in result}, {"Newest copy", "Separate story"})

    def test_teletalk_job_title_does_not_invent_a_post_name(self):
        en, bn = collector.teletalk_titles("Department of Public Health Engineering", "জনস্বাস্থ্য প্রকৌশল অধিদপ্তর")
        self.assertEqual(en, "Recruitment circular — Department of Public Health Engineering")
        self.assertEqual(bn, "নিয়োগ বিজ্ঞপ্তি — জনস্বাস্থ্য প্রকৌশল অধিদপ্তর")

    def test_active_teletalk_employers_have_bangla_names(self):
        for code in ("RNPL", "ERLB", "LGED", "BITAC", "DCNOAKHALI",
                     "BRRI", "DCKUSHTIA", "SBC", "DCSHARIATPUR"):
            with self.subTest(code=code):
                self.assertTrue(collector.JOB_BN.get(code))

    def test_canonical_url_preserves_meaningful_query(self):
        self.assertEqual(
            collector.canonical_url("https://example.com/job?id=42&utm_medium=email"),
            "https://example.com/job?id=42",
        )

    def test_bangla_story_gets_english_title_and_detail_when_translation_available(self):
        item = {
            "language": "bn",
            "bn": "বাংলাদেশে নতুন নীতি ঘোষণা",
            "en": "",
            "d_bn": "সরকার আজ নতুন নীতি ঘোষণা করেছে।",
            "d_en": "",
            "url": "https://example.com/story",
            "publishedAt": "2026-12-19T10:00:00Z",
        }
        with patch.object(collector, "fetch", return_value=b"<html></html>"), \
             patch.object(collector, "translate_to_english", side_effect=[
                 "New policy announced in Bangladesh",
                 "The government announced a new policy today.",
             ]):
            changed = collector.enrich_rss_item(item)
        self.assertTrue(changed)
        self.assertEqual(item["en"], "New policy announced in Bangladesh")
        self.assertEqual(item["d_en"], "The government announced a new policy today.")
        self.assertEqual(item["translationStatus"], "translated")
        self.assertFalse(item["verified"])

    def test_bangla_story_does_not_publish_placeholder_as_english_when_translation_fails(self):
        item = {
            "language": "bn",
            "bn": "বাংলাদেশে নতুন নীতি ঘোষণা",
            "en": "Original Bangla headline: বাংলাদেশে নতুন নীতি ঘোষণা",
            "d_bn": "সরকার আজ নতুন নীতি ঘোষণা করেছে।",
            "d_en": "Original Bengali-source description: সরকার আজ নতুন নীতি ঘোষণা করেছে।",
            "url": "https://example.com/story",
            "publishedAt": "2026-12-19T10:00:00Z",
        }
        with (
            patch.object(collector, "fetch", return_value=b"<html></html>"),
            patch.object(collector, "translate_to_english", return_value=""),
        ):
            changed = collector.enrich_rss_item(item)
        self.assertTrue(changed)
        self.assertEqual(item["en"], "")
        self.assertEqual(item["d_en"], "")
        self.assertEqual(item["translationStatus"], "source-language-only")
        self.assertEqual(item["translationAttemptedAt"], collector.TODAY.isoformat())
        self.assertFalse(item["verified"])

    def test_english_story_keeps_original_when_translation_unavailable(self):
        item = {
            "language": "en",
            "en": "A new policy was announced",
            "bn": "",
            "d_en": "The government announced a new policy today.",
            "d_bn": "",
            "url": "https://example.com/story",
            "publishedAt": "2026-12-19T10:00:00Z",
        }
        with patch.object(collector, "fetch", return_value=b"<html></html>"), \
             patch.object(collector, "translate_to_bangla", return_value=""):
            changed = collector.enrich_rss_item(item)
        self.assertTrue(changed)
        self.assertEqual(item["en"], "A new policy was announced")
        self.assertEqual(item["bn"], "")
        self.assertEqual(item["translationStatus"], "source-language-only")
        self.assertFalse(item["verified"])

    def test_translation_falls_back_to_alternate_public_endpoint(self):
        payload = '{"sentences":[{"trans":"বাংলাদেশে নতুন নীতি"}],"src":"en"}'.encode("utf-8")
        with patch.object(collector, "fetch", side_effect=[
            RuntimeError("HTTP Error 429"),
            RuntimeError("HTTP Error 429"),
            payload,
        ]) as mocked:
            translated = collector.translate_text("A new policy in Bangladesh", "en", "bn")
        self.assertEqual(translated, "বাংলাদেশে নতুন নীতি")
        self.assertEqual(mocked.call_count, 3)

    def test_legacy_placeholder_migration_removes_fake_translations(self):
        store = {
            "editions": [{
                "top": [{"en": "Original Bangla headline: শিরোনাম", "bn": "শিরোনাম"}],
                "sections": [{"items": [{
                    "language": "bn",
                    "en": "Original Bangla headline: শিরোনাম",
                    "bn": "শিরোনাম",
                    "d_en": "Original Bengali-source description: বিবরণ",
                    "d_bn": "বিবরণ",
                }]}],
            }],
            "months": [],
            "years": [],
            "digest": [{"topics": [
                {"title_en": "Original Bangla headline: শিরোনাম", "title_bn": "শিরোনাম"},
                {"title_en": "", "title_bn": "শুধু বাংলা শিরোনাম"},
            ]}],
        }
        changed = collector.migrate_legacy_language_placeholders(store)
        item = store["editions"][0]["sections"][0]["items"][0]
        self.assertGreaterEqual(changed, 4)
        self.assertEqual(item["en"], "")
        self.assertEqual(item["d_en"], "")
        self.assertEqual(item["sourceLanguage"], "bn")
        self.assertEqual(item["translationStatus"], "source-language-only")
        self.assertEqual(store["editions"][0]["top"][0]["en"], "")
        self.assertEqual(store["digest"][0]["topics"][0]["title_en"], "শিরোনাম")
        source_only_topic = store["digest"][0]["topics"][1]
        self.assertEqual(source_only_topic["sourceLanguage"], "bn")
        self.assertEqual(source_only_topic["translationStatus"], "source-language-only")

    def test_bangla_feed_classifies_international_story_as_international(self):
        self.assertEqual(
            watch.category_for("BBC News বাংলা", "bn", "ইরানে নতুন সিদ্ধান্ত", ""),
            "intl",
        )
        self.assertEqual(
            watch.category_for("BBC News বাংলা", "bn", "বাংলাদেশে নতুন সিদ্ধান্ত", ""),
            "bd",
        )

    def test_watch_filter_excludes_low_value_sports_entertainment_and_incident_leads(self):
        self.assertFalse(watch.watch_relevance("Cash crisis as Brazil, Uruguay and Panama friendlies leave India with unpaid dues", ""))
        self.assertFalse(watch.watch_relevance("Vance calls out hecklers at key conservative event", "The vice president spoke at an event."))
        self.assertFalse(watch.watch_relevance("রায়হান রাফীর সিনেমার শুটিং শুরু", ""))
        self.assertFalse(watch.watch_relevance("বৈরুতে হিজবুল্লাহর বড় বিক্ষোভ, গুলিতে নিহত ১", ""))
        self.assertFalse(watch.watch_relevance("আজকের বিনিময় হার", ""))
        self.assertFalse(watch.watch_relevance("'I feel unsafe': Cox's Bazar Bar president alleges assault, abduction attempt", "Lawyers announce a two-hour work stoppage."))
        self.assertFalse(watch.watch_relevance("'Could he bowl slow?': Rubel sees no brakes", ""))
        self.assertFalse(watch.watch_relevance("DSE approves transfer of 8.2 lakh shares in Navana CNG", ""))
        self.assertFalse(watch.watch_relevance("JS body recommends affordable Ramadan prices", "রমজানে পণ্যের দাম সাশ্রয়ী রাখার সুপারিশ"))
        self.assertFalse(watch.watch_relevance("Historical feature", "জারাশ নগরী: নবীজির দুই বাণিজ্য সফরের খোঁজে"))
        self.assertFalse(watch.watch_relevance("স্থানীয় সরকার নির্বাচন অবাধ, সুষ্ঠু ও উৎসবমুখর করার আহ্বান রাষ্ট্রপতির", ""))
        self.assertTrue(watch.watch_relevance("Bangladesh's export growth stalls at 1%", ""))
        self.assertTrue(watch.watch_relevance("World Bank allocates funds for secondary education", ""))

    def test_malaysia_government_story_is_classified_as_international(self):
        self.assertEqual(
            watch.category_for("The Business Standard", "en", "Malaysia's Barisan Nasional coalition withdraws support for PM", ""),
            "intl",
        )

    def test_local_and_global_institution_markers_override_local_publisher_default(self):
        self.assertEqual(
            watch.category_for("The Business Standard", "en", "G20 government debt-to-GDP ratios: IMF projections", ""),
            "intl",
        )
        self.assertEqual(
            watch.category_for("The Business Standard", "en", "Padma Bridge remains open despite closure rumours", ""),
            "bd",
        )

    def test_archive_rejects_incident_and_low_value_price_headlines(self):
        self.assertFalse(watch.archive_rules.exam_relevance("কক্সবাজারে ডিসি কার্যালয়ের সামনে ককটেল বিস্ফোরণ", ""))
        self.assertFalse(watch.archive_rules.exam_relevance("Gold becomes cheaper by Tk3,150 per bhori", ""))
        self.assertFalse(watch.archive_rules.exam_relevance("Criminals cannot hide behind political identities: IGP", ""))
        self.assertTrue(watch.archive_rules.exam_relevance("Bangladesh signs a new bilateral trade agreement", ""))

    def test_archive_category_uses_story_subject_not_publisher_language(self):
        self.assertEqual(watch.archive_rules.archive_category_id("ইসরায়েলকে অস্ত্র দিচ্ছে যুক্তরাষ্ট্র", "bn", "Prothom Alo"), "world")
        self.assertEqual(watch.archive_rules.archive_category_id("পদ্মা সেতুতে নতুন উদ্যোগ", "bn", "Prothom Alo"), "bangladesh")

    def test_routine_personality_and_ceremonial_headlines_are_excluded(self):
        self.assertFalse(watch.archive_rules.exam_relevance(
            "অসুস্থ হেফাজত আমিরকে দেখতে হাসপাতালে নেতারা", ""
        ))
        self.assertFalse(watch.archive_rules.exam_relevance(
            "স্লোগানে প্রবাসী দিবস পালন", ""
        ))
        self.assertFalse(watch.archive_rules.exam_relevance(
            "Leaders visited the hospital to see an ill party chief", ""
        ))
        self.assertTrue(watch.archive_rules.exam_relevance(
            "Bangladesh signs a new bilateral trade agreement", ""
        ))


if __name__ == "__main__":
    unittest.main(verbosity=2)

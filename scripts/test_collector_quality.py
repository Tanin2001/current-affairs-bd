#!/usr/bin/env python3
"""Offline regression tests for bilingual enrichment and feed deduplication."""
import unittest
from unittest.mock import patch

import live_collector as collector


class CollectorQualityTests(unittest.TestCase):
    def test_canonical_url_removes_tracking_and_fragment(self):
        self.assertEqual(
            collector.canonical_url("HTTPS://Example.com/news/story/?utm_source=rss&fbclid=abc#top"),
            "https://example.com/news/story",
        )

    def test_canonical_url_preserves_meaningful_query(self):
        self.assertEqual(
            collector.canonical_url("https://example.com/job?id=42&utm_medium=email"),
            "https://example.com/job?id=42",
        )

    def test_bangla_story_gets_english_title_and_detail_when_translation_available(self):
        item = {
            "language": "bn",
            "bn": "বাংলাদেশে নতুন নীতি ঘোষণা",
            "en": "Original Bangla headline: বাংলাদেশে নতুন নীতি ঘোষণা",
            "d_bn": "সরকার আজ নতুন নীতি ঘোষণা করেছে।",
            "d_en": "Original Bengali-source description: সরকার আজ নতুন নীতি ঘোষণা করেছে।",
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


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Unit and live-lookup verification tests for RAN-NEETI."""

import unittest

from ran_neeti_core import (
    DEFAULT_GEMINI_MODEL,
    SPORTS,
    anime_search,
    build_demo_report,
    build_prompt,
    format_report_html,
    format_report_markdown,
    parse_metrics_from_report,
    resolve_entity_candidates,
    resolve_gemini_config,
    test_gemini_connection,
    wiki_search,
)


class TestRanNeetiCore(unittest.TestCase):
    def test_sports_count(self):
        self.assertGreaterEqual(len(SPORTS), 70)

    def test_resolve_gemini_config_normalizes_bad_model_and_quotes(self):
        cfg = resolve_gemini_config(
            secrets_obj={"GEMINI_API_KEY": ' "AIzaFakeKey123" ', "GEMINI_MODEL": "gemini-3.8-flash"},
            session_key="",
            session_model="",
        )
        self.assertEqual(cfg["api_key"], "AIzaFakeKey123")
        self.assertEqual(cfg["key_source"], "Streamlit Secrets")
        self.assertEqual(cfg["model"], DEFAULT_GEMINI_MODEL)
        self.assertIn("not in the verified list", cfg["warning"])

    def test_parse_metrics_normalizes_and_strips_block(self):
        sample = (
            "```ran_neeti_metrics\n"
            '{"side_a_prob": 60, "draw_prob": 20, "side_b_prob": 40, '
            '"favored_side": "Arsenal", "confidence": "Medium", '
            '"basis_label": "Qualitative AI Estimate", "key_edges": ["Pressing", "Set pieces"]}\n'
            "```\n\n## 1. Selected Matchup\nArsenal vs Liverpool"
        )
        metrics, clean = parse_metrics_from_report(sample, "Arsenal", "Liverpool", supports_draw=True)
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics["side_a_prob"] + metrics["draw_prob"] + metrics["side_b_prob"], 100.0, places=1)
        self.assertTrue(clean.startswith("## 1. Selected Matchup"))
        self.assertNotIn("ran_neeti_metrics", clean)

    def test_build_prompt_domains(self):
        sp_prompt = build_prompt("sports", "Tennis", "Alcaraz", "Sinner", "ATP Final", "Best-of series", "Indoor")
        self.assertIn("draw_prob = 0", sp_prompt)
        fic_prompt = build_prompt("fiction", "Anime / manga fight", "Naruto", "Sasuke", "Final Valley", "", "")
        self.assertIn("Character Versions & Continuity", fic_prompt)

    def test_demo_report_and_exports(self):
        rep = build_demo_report("sports", "Football / Soccer", "Arsenal", "Liverpool")
        self.assertEqual(rep["metrics"]["draw_prob"], 24.0)
        md = format_report_markdown(
            {
                "type": "Sports",
                "title": "Arsenal vs Liverpool",
                "sport": "Football / Soccer",
                "text": rep["text"],
                "sources": [{"title": "Example", "url": "https://example.com"}],
                "time": "2026-12-11 12:00",
            }
        )
        self.assertIn("## Sources", md)
        html_out = format_report_html(
            {
                "type": "Sports",
                "title": "Arsenal vs Liverpool",
                "sport": "Football / Soccer",
                "text": rep["text"],
                "sources": [],
                "time": "2026-12-11 12:00",
            }
        )
        self.assertIn("<!DOCTYPE html>", html_out)

    def test_missing_api_key_connection_check(self):
        res = test_gemini_connection("", model=DEFAULT_GEMINI_MODEL)
        self.assertFalse(res["ok"])
        self.assertEqual(res["status_code"], 0)

    def test_live_public_lookups(self):
        jikan_hits = anime_search("Naruto Uzumaki", limit=3)
        self.assertGreater(len(jikan_hits), 0, "Expected Jikan to return Naruto Uzumaki")
        self.assertTrue(jikan_hits[0]["image_url"])

        wiki_hits = wiki_search("Arsenal", sport_hint="Football / Soccer", limit=3)
        self.assertGreater(len(wiki_hits), 0, "Expected Wikipedia to return Arsenal")

        mixed = resolve_entity_candidates("Spider-Man", "fiction", limit=3)
        self.assertGreater(len(mixed), 0, "Expected fallback lookup for non-anime fictional character")


if __name__ == "__main__":
    unittest.main(verbosity=2)

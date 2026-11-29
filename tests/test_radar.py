import datetime as dt
import unittest
from scripts.generate_radar import render


class RadarTest(unittest.TestCase):
    def setUp(self):
        self.eu = [{"id": "EUVD-2026-1", "aliases": "CVE-2026-1234", "baseScore": 9.1}]
        self.kev = {"vulnerabilities": [{"cveID": "CVE-2026-1234", "dateAdded": "2026-11-28", "product": "A|B"}, {"cveID": "CVE-2025-1234", "dateAdded": "2026-11-01"}]}

    def test_filters_and_escapes(self):
        result = render(self.eu, self.kev, dt.date(2026, 11, 29))
        self.assertIn("CVE-2026-1234", result)
        self.assertNotIn("CVE-2025-1234", result)
        self.assertIn("A\\|B", result)

    def test_rejects_incomplete_feeds(self):
        with self.assertRaises(ValueError):
            render([], self.kev, dt.date(2026, 11, 29))

    def test_rejects_bad_id(self):
        self.eu[0]["id"] = "bad"
        with self.assertRaises(ValueError):
            render(self.eu, self.kev, dt.date(2026, 11, 29))

    def test_untrusted_markup_is_escaped(self):
        self.kev["vulnerabilities"][0]["product"] = "<script>[click](https://example.com)</script>"
        result = render(self.eu, self.kev, dt.date(2026, 11, 29))
        self.assertIn("&lt;script&gt;", result)
        self.assertIn(r"\[click\]", result)

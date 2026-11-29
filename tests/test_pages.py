import os
import tempfile
import unittest
from pathlib import Path
from scripts.build_pages import main


class PagesTest(unittest.TestCase):
    def test_index_and_html_digest(self):
        old = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path("radar").mkdir()
                Path("radar/2026-W48.md").write_text('# Digest\n\n[Source](https://example.org/path)\n<script>alert(1)</script>\n', encoding='utf-8')
                main()
                index = Path('_site/index.html').read_text(encoding='utf-8')
                report = Path('_site/radar/2026-W48.html').read_text(encoding='utf-8')
                self.assertIn('radar/2026-W48.html', index)
                self.assertIn('<title>Digest</title>', report)
                self.assertIn('<a href="https://example.org/path">Source</a>', report)
                self.assertIn('&lt;script&gt;', report)
                self.assertNotIn('<script>', report)
            finally:
                os.chdir(old)

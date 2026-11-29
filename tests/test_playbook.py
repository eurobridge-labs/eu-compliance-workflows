import unittest
from pathlib import Path
from scripts.publish_playbook import article, duplicate


class PlaybookTest(unittest.TestCase):
    def test_title_and_canonical_dedup(self):
        item = {'title': 'Example', 'canonical_url': 'https://example.org/a'}
        self.assertTrue(duplicate(item, [{'title': ' example '}]))
        self.assertTrue(duplicate(item, [{'canonical_url': 'https://example.org/a'}]))
        self.assertFalse(duplicate(item, [{'title': 'Other'}]))

    def test_article_payload(self):
        item = article(Path('articles/launch-eu-compliance-mcp-suite.md'))
        self.assertEqual(item['title'], 'Four MCP servers for EU compliance evidence in your tools')
        self.assertTrue(item['published'])
        self.assertTrue(item['body_markdown'].startswith('# '))
        self.assertLessEqual(len(item['tags']), 4)

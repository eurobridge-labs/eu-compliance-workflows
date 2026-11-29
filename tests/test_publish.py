import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import publish_devto


class PublishTest(unittest.TestCase):
    def test_existing_reservation_prevents_post(self):
        old = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path("digest.md").write_bytes(b"# Digest\n")
                url = "https://example.github.io/radar/week.md"
                marker = Path(".devto-reservations") / (hashlib.sha256(url.encode()).hexdigest() + ".json")
                marker.parent.mkdir()
                marker.write_text("{}")
                with patch.object(publish_devto.sys, "argv", ["publish", "digest.md", url, "digest.md"]), patch.object(publish_devto, "request", return_value=b"# Digest\n") as request:
                    publish_devto.main()
                    self.assertEqual(request.call_count, 1)
            finally:
                os.chdir(old)

    def test_nonmatching_canonical_refuses_to_post(self):
        old = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path("digest.md").write_bytes(b"# Digest\n")
                with patch.object(publish_devto.sys, "argv", ["publish", "digest.md", "https://example.github.io/radar/week.html", "digest.md"]), patch.object(publish_devto, "request", return_value=b"different") as request:
                    with self.assertRaises(SystemExit):
                        publish_devto.main()
                    self.assertEqual(request.call_count, 1)
            finally:
                os.chdir(old)

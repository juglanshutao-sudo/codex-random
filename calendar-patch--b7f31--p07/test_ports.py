import json
from pathlib import Path
import tempfile
import unittest

from test_cli import cli


def feed_with_url(path, address):
    path.write_text(
        '<rss version="2.0"><channel><item><title>港湾</title>'
        f'<enclosure url="{address}"/></item></channel></rss>', encoding="utf-8")


class PortTests(unittest.TestCase):
    def test_invalid_ports_are_reviewed_and_original_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "feed.rss")
            for address in ("https://radio.example:wrong/1.mp3", "https://radio.example:65536/1.mp3",
                            "https://radio.example:/1.mp3", "https://radio.example:0/1.mp3", "https://[2001:db8::1]:-1/1.mp3"):
                with self.subTest(address=address):
                    feed_with_url(path, address)
                    result = cli(path, path, "--json", "--check")
                    self.assertEqual(result.returncode, 1)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["counts"], {"review": 2})
                    for item in report["episodes"].values():
                        self.assertEqual(item["rejected_enclosures"], [address])
                        self.assertEqual(item["enclosures"], [])

    def test_valid_ports_and_ipv6_preserve_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "feed.rss")
            for address in ("https://radio.example:8443/1.mp3", "https://[2001:db8::1]/1.mp3",
                            "https://[2001:db8::1]:65535/1.mp3"):
                with self.subTest(address=address):
                    feed_with_url(path, address)
                    result = cli(path, path, "--json")
                    self.assertEqual(result.returncode, 0)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["counts"], {"unchanged": 1})
                    self.assertEqual(report["groups"][0]["evidence"][0]["value"], address)

import json
from pathlib import Path
import tempfile
import unittest

from test_cli import cli


def rss(path, inside):
    path.write_text('<rss version="2.0"><channel><item><title>Pulse</title>' + inside
                    + '</item></channel></rss>', encoding='utf-8')


class MigrationDecisionTests(unittest.TestCase):
    def compare(self, left, right, json_output=True):
        with tempfile.TemporaryDirectory() as tmp:
            before, after = Path(tmp, 'before.rss'), Path(tmp, 'after.rss')
            rss(before, left)
            rss(after, right)
            result = cli(before, after, '--check', *(['--json'] if json_output else []))
            return result.returncode, json.loads(result.stdout) if json_output else result.stdout

    def test_missing_guid_keeps_url_match_visible(self):
        media = '<enclosure url="https://radio.example/1.mp3"/>'
        code, report = self.compare(media, media)
        self.assertEqual(code, 1)
        group = report['groups'][0]
        self.assertEqual(group['match_basis'], 'enclosure')
        self.assertEqual(group['missing_identity'], {'old:1':['guid'], 'new:1':['guid']})
        self.assertEqual(group['status'], 'unchanged')
        self.assertEqual(report['attention'], 1)
        _, output = self.compare(media, media, False)
        self.assertIn('缺少 GUID', output)
        self.assertIn('old:1', output)

    def test_guid_only_media_missing(self):
        code, report = self.compare('<guid>a</guid>', '<guid>a</guid>')
        self.assertEqual(code, 1)
        group = report['groups'][0]
        self.assertEqual(group['match_basis'], 'guid')
        self.assertEqual(group['missing_identity']['new:1'], ['enclosure'])

    def test_media_length_and_type_changes_on_stable_url(self):
        old = '<guid>id</guid><enclosure url="https://radio.example/1" length="123" type="audio/mpeg"/>'
        new = old.replace('123', '345').replace('audio/mpeg', 'audio/aac')
        code, report = self.compare(old, new)
        self.assertEqual(code, 1)
        group = report['groups'][0]
        self.assertEqual(group['status'], 'media-attributes-changed')
        self.assertEqual(group['match_basis'], 'guid+enclosure')
        self.assertEqual(group['changes']['length'], ['123', '345'])
        self.assertEqual(group['changes']['type'], ['audio/mpeg', 'audio/aac'])
        self.assertFalse(group['missing_identity'])

    def test_presence_records_side_and_does_not_duplicate_alerts(self):
        url = '<enclosure url="https://radio.example/1"/>'
        code, report = self.compare('<guid>a</guid>' + url, url)
        self.assertEqual((code, report['attention']), (1, 1))
        group = report['groups'][0]
        self.assertEqual(group['status'], 'guid-changed')
        self.assertEqual(group['missing_identity'], {'new:1':['guid']})

    def test_media_attributes_do_not_create_identity(self):
        old = '<guid>old</guid><enclosure url="https://radio.example/1" length="123" type="audio/mpeg"/>'
        new = old.replace('old', 'new').replace('/1"', '/2"')
        _, report = self.compare(old, new)
        self.assertEqual(report['counts'], {'old-only':1,'new-only':1})
        self.assertEqual([g['match_basis'] for g in report['groups']], ['unpaired', 'unpaired'])

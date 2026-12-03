"""HTTP failures can carry two precisely scoped OAI recovery transitions."""
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import capture
from recover import recover
from turnback import audit, InputError

ROOT=Path(__file__).parent
Z=ROOT/'demo/zenodo'
BASE='https://zenodo.org/oai2d'
OLD=Z/'one-second.json'
URL=BASE+'?verb=ListRecords&metadataPrefix=oai_dc&from=2024-12-13T02%3A04%3A54Z&until=2024-12-13T02%3A04%3A55Z'
EMPTY=(Z/'empty.xml').read_bytes()
def failure(code, data):
    return HTTPError(URL,code,'server response',{},BytesIO(data))

class Ok(BytesIO):
    status=200

class Transport(unittest.TestCase):
    def setUp(self):
        self.scratch=TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.dir=Path(self.scratch.name)

    def test_supported_400_and_422_error_envelopes(self):
        for code in (400,422):
            for params,body in [(URL,EMPTY),(BASE+'?verb=ListRecords&resumptionToken=A%2BB',
                       EMPTY.replace(b'noRecordsMatch',b'badResumptionToken'))]:
                with self.subTest(code=code,url=params), patch('capture.urlopen',side_effect=failure(code,body)):
                    target=self.dir/'page.xml'
                    self.assertEqual(capture.get(params,target,BASE),code)
                    self.assertEqual(target.read_bytes(),body)

    def test_wrong_http_status_fails_even_with_plausible_oai_xml(self):
        for code in [401,403,404,407,429,500,502,503]:
            with self.subTest(code=code), patch('capture.urlopen',side_effect=failure(code,EMPTY)):
                output=self.dir/'out.zip'
                with self.assertRaises(HTTPError):
                    recover(OLD,output,next_until='2024-12-13T02:04:55Z')
                self.assertFalse(output.exists())

    def test_mixed_invalid_unrelated_and_success_bodies_fail_on_422(self):
        samples=[b'<html>service unavailable</html>',b'not XML',
                 EMPTY.replace(b'noRecordsMatch',b'badArgument'),
                 EMPTY.replace(b'noRecordsMatch',b'badResumptionToken'),
                 EMPTY.replace(b'https://zenodo.org/oai2d',b'https://proxy.example/oai'),
                 EMPTY.replace(b'<request>',b'<request verb="Identify">'),
                 EMPTY.replace(b'2026-12-02T18:47:54Z',b'2026-12-02'),
                 EMPTY.replace(b'</OAI-PMH>',b'<ListRecords/></OAI-PMH>'),
                 EMPTY.replace(b'</OAI-PMH>',b'<error code="noRecordsMatch"/></OAI-PMH>'),
                 (Z/'one-second.xml').read_bytes()]
        target=self.dir/'raw.xml'
        target.write_bytes(b'prior bytes')
        for body in samples:
            with self.subTest(body=body[:80]), patch('capture.urlopen',side_effect=failure(422,body)):
                with self.assertRaises((InputError,ET.ParseError)):
                    capture.get(URL,target,BASE)
                self.assertEqual(target.read_bytes(),b'prior bytes')
        with patch('capture.urlopen',side_effect=failure(422,EMPTY)),self.assertRaises(HTTPError):
            capture.get(BASE+'?verb=Identify',target)
        with patch('capture.urlopen',side_effect=failure(422,EMPTY)),self.assertRaisesRegex(InputError,'protocol error'):
            capture.get(BASE+'?verb=ListRecords&resumptionToken=current',target,BASE)

    def test_recovery_keeps_status_and_audits_it_on_reentry(self):
        out=self.dir/'bundle.zip'
        with patch('capture.urlopen',side_effect=failure(422,EMPTY)):
            x=recover(OLD,out,next_until='2024-12-13T02:04:55Z')
        self.assertEqual((x['page']['http_status'],x['state']),(422,'empty'))
        with ZipFile(out) as z:
            z.extractall(self.dir)
        journal=self.dir/'journal.json'
        obj=json.loads(journal.read_text())
        obj['windows'][-1]['pages'][0]['http_status']=503
        journal.write_text(json.dumps(obj))
        with self.assertRaisesRegex(InputError,'HTTP status 503'):
            audit(journal,x['decision_time'])

    def test_capture_preserves_first_page_on_later_transport_failure(self):
        journal=ROOT/'demo/interruption/incomplete.json'
        f=journal.parent
        destination=self.dir/'capture'
        args=['capture.py','https://catalog.example.org/oai',str(destination),'--set','maps',
              '--from','2026-09-01','--until','2026-09-02','--pages','2']
        events=[Ok((f/'identify.xml').read_bytes()),Ok((f/'first.xml').read_bytes()),failure(503,EMPTY)]
        with patch.object(sys,'argv',args),patch('capture.urlopen',side_effect=events),redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as exited:
                capture.main()
        self.assertEqual(exited.exception.code,2)
        saved=json.loads((destination/'journal.json').read_text())
        self.assertEqual(len(saved['windows'][0]['pages']),1)
        self.assertEqual(saved['windows'][0]['pages'][0]['http_status'],200)
        self.assertFalse((destination/'page-2.xml').exists())
        r=audit(destination/'journal.json','2026-09-09T10:13:00Z')
        self.assertEqual(r['windows'][0]['state'],'continue')
        self.assertIsNone(r['checkpoint'])

    def test_proxy_html_on_success_never_creates_page(self):
        with patch('capture.urlopen',return_value=Ok(b'<html>login</html>')), self.assertRaises(InputError):
            capture.get(URL,self.dir/'page.xml',BASE)
        self.assertFalse((self.dir/'page.xml').exists())

"""Run the pre-implementation token round-trip experiment on a saved full page."""
import json
import sys
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlencode, urlsplit

ns = '{http://www.openarchives.org/OAI/2.0/}'
root = ET.parse(sys.argv[1]).getroot()
page = root.find(ns + 'ListRecords')
token = page.find(ns + 'resumptionToken').text
for value in (token, 'frag+/=% &:雪'):
    query = urlencode({'verb': 'ListRecords', 'resumptionToken': value})
    assert parse_qs(urlsplit('https://example.org/oai?' + query).query)['resumptionToken'] == [value]
print(json.dumps({'records': len(page.findall(ns + 'record')), 'token_length': len(token),
                  'roundtrips': 2, 'coverage_complete': False}, indent=2))

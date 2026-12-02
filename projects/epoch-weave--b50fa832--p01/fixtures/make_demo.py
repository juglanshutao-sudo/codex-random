"""Rebuild the invented on/off-grid instrument changes and int16 sample ramp."""
from datetime import datetime, timedelta
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

D = Path(__file__).resolve().parent
NS = 'http://www.fdsn.org/xml/station/1'
ET.register_namespace('', NS)
BASE = datetime(2024, 1, 1)


def packet(factor=10, mult=1, count=100, order='>', rate100=None, correction=0, flags=0):
    raw = bytearray(512)
    raw[:20] = b'000001D DEMO   BHZXX'
    struct.pack_into(order+'HHBBBBHHhhBBBBiHH', raw, 20,
                     2024, 1, 0, 0, 0, 0, 0, count, factor, mult, flags, 0, 0,
                     1 if rate100 is None else 2, correction, 80, 48)
    struct.pack_into(order+'HHBBBB', raw, 48, 1000, 0 if rate100 is None else 56,
                     1, int(order == '>'), 9, 0)
    if rate100 is not None:
        struct.pack_into(order+'HHfBBBB', raw, 56, 100, 0, rate100, 0, 0, 0, 0)
    for i in range(count):
        struct.pack_into(order+'h', raw, 80+2*i, i)
    return bytes(raw)


def xml():
    def node(parent, name, value=None, **attrs):
        el = ET.SubElement(parent, '{'+NS+'}'+name, attrs)
        if value is not None:
            el.text = str(value)
        return el
    def t(s):
        return (BASE+timedelta(seconds=s)).isoformat(timespec='milliseconds')+'Z'
    root = ET.Element('{'+NS+'}FDSNStationXML', schemaVersion='1.2')
    node(root, 'Source', 'EpochWeave synthetic tutorial')
    node(root, 'Created', t(0))
    net = node(root, 'Network', code='XX', startDate=t(0), endDate=t(8.9))

    def station(start, end=None):
        attrs = {} if end is None else {'endDate':t(end)}
        sta = node(net, 'Station', code='DEMO', startDate=t(start), **attrs)
        for k in ('Latitude','Longitude','Elevation'):
            node(sta, k, 0)
        node(node(sta, 'Site'), 'Name', 'Invented sample clock')
        return sta

    def channel(sta, a, b, hz=10, response=True):
        attrs = {} if b is None else {'endDate': t(b)}
        ch = node(sta, 'Channel', code='BHZ', locationCode='', startDate=t(a), **attrs)
        for k in ('Latitude','Longitude','Elevation','Depth'):
            node(ch, k, 0)
        node(ch, 'SampleRate', hz)
        if response:
            sens = node(node(ch, 'Response'), 'InstrumentSensitivity')
            node(sens,'Value',1)
            node(sens,'Frequency',1)
            node(node(sens,'InputUnits'), 'Name','M/S')
            node(node(sens,'OutputUnits'), 'Name','COUNTS')

    old = station(0, 3.5)
    channel(old, 0, 1.03)
    channel(old, 1.03, 2)
    channel(old, 2, None)
    channel(old, 3, 3.2)
    new = station(4)
    channel(new, 0, 4.7, response=False)
    channel(new, 5, 6.5, hz=20)
    channel(new, 7.1, None)
    ET.indent(root, '  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)+b'\n'


if __name__ == '__main__':
    (D/'handover.xml').write_bytes(xml())
    (D/'handover.mseed').write_bytes(packet())

"""Generate the entirely fictional XML and publisher manifest. No network I/O."""
from pathlib import Path
import csv
import json
import xml.etree.ElementTree as ET

base = Path(__file__).resolve().parents[1]
out = base / 'examples'
root = ET.Element('ISBNRangeMessage')
def child(parent, tag, value):
    node = ET.SubElement(parent, tag)
    node.text = str(value)
    return node

child(root, 'MessageSource', '自制教学快照 · 岸线编辑室')
child(root, 'MessageSerialNumber', 'DEMO-042')
child(root, 'MessageDate', '2026-12-02')
def table(name, tag, entries):
    parent = ET.SubElement(root, name)
    for prefix, rules in entries.items():
        row = ET.SubElement(parent, tag)
        child(row,'Prefix',prefix)
        child(row,'Agency','虚构测试机构')
        branch = ET.SubElement(row, 'Rules')
        for interval, length in rules:
            rule = ET.SubElement(branch, 'Rule')
            child(rule,'Range',interval)
            child(rule,'Length',length)

table('EAN.UCCPrefixes','EAN.UCC',{
    '978':[('0000000-0999999',1),('1000000-1299999',2),('1300000-1999999',0)],
    '979':[('7000000-7999999',3)]
})
table('RegistrationGroups','Group',{
    '978-0':[('0000000-2499999',2),('2500000-2999999',3),('3000000-3999999',0),('8000000-8999999',4)],
    '978-12':[('0000000-9999999',2)],
    '979-712':[('0000000-9999999',3)]
})
ET.indent(root, space='  ')
xml = ET.tostring(root, encoding='unicode') + '\n'
(out/'teaching-ranges.xml').write_text(xml, encoding='utf-8')
def ean(body):
    return body + str(-sum(int(c) * (1, 3)[i%2] for i, c in enumerate(body)) % 10)
a,b,c,d,e,f = [ean(x) for x in ('978012340101','978012340102','979712123456','978039444440','978120100222','978025700151')]
def fmt(s,*sizes):
    parts = []
    for n in sizes:
        parts.append(s[:n]); s = s[n:]
    return '-'.join(parts+[s])
rows = [
    ('COAST-HB','海岸线手记','精装',a,fmt(a,3,1,2,6),b,'53900'),
    ('COAST-PB','海岸线手记','平装',b,fmt(b,3,1,2,6),a,'51900'),
    ('FIELD-01','田野测绘簿','线装',c,fmt(c,3,3,3,3),c,''),
    ('ISLE-HB','群岛来信','精装',d,d,d,'90000'),
    ('TIDE-PB','潮汐观测录','平装',e,fmt(e,3,2,2,5),'',''),
    ('SAND-02','砂石标本册','平装',f,fmt(f,3,1,3,5),f[:-1]+str((int(f[-1])+1)%10),''),
    ('LIGHT-01','灯塔索引','精装','0-8044-2957-X','978-0-8044-2957-3','9780804429573','')
]
with (out/'editions.csv').open('w',encoding='utf-8',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow('sku title binding registered_isbn cover_isbn scan_ean price_addon'.split())
    writer.writerows(rows)
sample={'xml':xml,'csv':(out/'editions.csv').read_text(encoding='utf-8')}
(base/'sample.js').write_text('const teachingSample = ' + json.dumps(sample,ensure_ascii=False) + ';\n',encoding='utf-8')

# Second press proof: the designer regenerated both Coast EANs after the first audit.
with (out/'editions.csv').open(encoding='utf-8',newline='') as src:
    revised=list(csv.DictReader(src))
for row in revised[:2]:
    row['scan_ean']=row['registered_isbn']
with (out/'editions-revised.csv').open('w',encoding='utf-8',newline='') as dst:
    export=csv.DictWriter(dst,fieldnames=list(revised[0]),lineterminator='\n')
    export.writeheader()
    export.writerows(revised)

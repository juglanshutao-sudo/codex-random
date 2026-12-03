"""Rebuild both editorial fixtures from the distributed print plate."""
from pathlib import Path
import xml.etree.ElementTree as ET

here=Path(__file__).resolve().parent
src=here.parents[1]/'demo/ink/plate.svg'
ns='{http://www.w3.org/2000/svg}'
ET.register_namespace('',ns[1:-1])

def fixture(name):
    tree=ET.parse(src)
    group=tree.find(f".//{ns}g[@id='ruler-C']")
    labels={n.text:n for n in group.findall(ns+'text')}
    if name=='swapped':
        a,b=labels['20'],labels['30']
        y=a.get('y')
        a.set('y',b.get('y'))
        b.set('y',y)
    else:
        # Move the complete centre ruler down 0.75 mm and regroup the artwork
        # as an illustrator may do. Remove both private tick annotations.
        for node in group:
            fields=('y1','y2') if node.tag==ns+'line' else ('y',)
            for field in fields:
                node.set(field,str(float(node.get(field))+.75))
            node.attrib.pop('data-value',None)
            node.attrib.pop('data-labeled',None)
        all_children=list(group)
        group[:]=[]
        for tag in ('text','line'):
            layer=ET.SubElement(group,ns+'g')
            layer.extend(reversed([n for n in all_children if n.tag==ns+tag]))
    ET.indent(tree,space='  ')
    tree.write(here/(name+'.svg'),encoding='utf-8',xml_declaration=True)

if __name__=='__main__':
    fixture('swapped')
    fixture('shifted')

"""V0 feasibility check for representing the same spanning code across segments."""
from xml.etree.ElementTree import fromstring


def events(markup):
    result = []

    def visit(node, part):
        if node.tag == 'segment':
            part = node.get('id')
        if node.tag in ('pc', 'sc'):
            result.append(('open', node.get('id'), part))
        if node.tag == 'ec':
            result.append(('close', node.get('startRef'), part))
        for child in node:
            visit(child, part)
        if node.tag == 'pc':
            result.append(('close', node.get('id'), part))

    visit(fromstring(markup), None)
    return result


source = events('<unit><segment id="a"><pc id="b">one</pc></segment></unit>')
target = events('<unit><segment id="a"><sc id="b"/>un</segment>'
                '<segment id="b2">deux<ec startRef="b"/></segment></unit>')
print('source events:', source)
print('target events:', target)
assert [x[:2] for x in source] == [x[:2] for x in target]
print('Same logical pair; translated end now belongs to segment b2.')

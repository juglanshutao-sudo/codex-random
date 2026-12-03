"""Independent mixed-content experiment using ElementTree, not the product parser."""
from xml.etree import ElementTree as ET

XML = '<ab><lb n="2"/><w><supplied>diui</supplied></w> <name><supplied>Tra</supplied>iani</name>!</ab>'
tree = ET.fromstring(XML)
events = []


def walk(node, path, restored=False):
    restored = restored or node.tag == "supplied"
    if node.text:
        events.append((path, restored, node.text))
    for index, child in enumerate(node, 1):
        walk(child, f"{path}/{child.tag}#{index}", restored)
        if child.tail:
            events.append((path, restored, child.tail))


walk(tree, "ab")
stone = "".join(text for _, restored, text in events if not restored).strip()
assert stone == "iani!"
assert len({path for path, restored, _ in events if restored}) == 2
print("naive_itertext", "".join(tree.itertext()), sep="\t")
print("physical_letters", stone, sep="\t")
print("source_path\trestored\ttext_repr")
for path, restored, text in events:
    print(path, int(restored), repr(text), sep="\t")

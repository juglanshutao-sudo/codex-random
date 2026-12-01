"""V0. Can a TU with embedded format codes be read without corrupting the pair?"""
import xml.etree.ElementTree as ET

sample = '<tu><tuv xml:lang="en"><seg>Un<bpt i="1">&lt;b&gt;</bpt>lock<ept i="1">&lt;/b&gt;</ept> door.</seg></tuv><tuv xml:lang="fr"><seg>Déverrouiller.</seg></tuv></tu>'
segments = ET.fromstring(sample).findall('tuv/seg')
naive = ''.join(segments[0].itertext())
plain = (segments[0].text or '') + ''.join(child.tail or '' for child in segments[0])
assert naive == 'Un<b>lock</b> door.'
assert plain == 'Unlock door.'
assert segments[1].text == 'Déverrouiller.'
print(f"unfiltered={naive}\nvisible={plain}\ntarget={segments[1].text}")

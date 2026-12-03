"""Rebuild the shared seed and two independent hand-written return packets."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.relay import baseline, deal


def stanza(packet, section, lines):
    for n, line in enumerate(lines.strip().splitlines(), 1):
        packet['entries'][f'{section}.{n}'] = line


def save(name, obj):
    (Path(__file__).parent / (name + '.json')).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


b = baseline('Inventory at Low Water', 'gong mud glass rope salt light'.split(), 'FB-DA-EC', 'Nell Ward')
b['fields'].update({'I.1': 'The ticket clerk sets down the old brass gong.',
                    'I.2': 'Its paper bottom darkens in the mud.',
                    'VII.1': 'The light goes down behind a bank of mud.'})
nell = deal(b, 'Nell Ward', ['plan', 'I', 'III', 'V', 'VII'])
kit = deal(b, 'Kit Vale', ['plan', 'I', 'II', 'IV', 'VI', 'VII'])
nell['entries'].update({'word.A': 'bell', 'envoi.profile': 'BE-DC-FA'})
kit['entries'].update({'word.A': 'horn', 'envoi.profile': 'AB-CD-EF'})
stanza(nell, 'I', """
They give me a box for the ferry bell.
Its paper bottom darkens in the mud.
My mother rubs a circle in the glass
and watches men unshoulder the wet rope.
Her open coat is stippled white with salt.
The ticket drawer comes last into the light.
""")
kit['entries']['I.1'] = 'They bring a padded case for the fog horn.'
stanza(kit, 'II', """
A ticket to the east bank weighs so light
it used to lift whenever she rang the horn.
I lick one corner. Paste has kept its salt.
The clerk puts down one boot in silver mud
and writes One length, condition poor, of rope.
He blows a little mist across his glass.
""")
stanza(nell, 'III', """
Beneath the office counter, jars of glass
hold buttons sorted into dark and light.
A wedding ring is threaded on the rope
that used to tug the clapper of the bell.
My mother works it free of dried black mud.
The little hoop has grown a beard of salt.
""")
stanza(kit, 'IV', """
In town the museum has no use for salt.
A guard unlatches one long case of glass.
We set the brass down. From its lip the mud
falls in a coast the colour of weak light.
A schoolgirl reads the printed label, Horn,
then feels behind the case to find its rope.
""")
stanza(nell, 'V', """
She asks my mother, Did you pull the rope
for fog as well? A thumbprint blooms in salt
where Mother cups the shoulder of the bell.
I used a spoon. You couldn't see the glass
ahead of you, let alone the landing light.
The girl digs both her heels in, as in mud.
""")
stanza(kit, 'VI', """
That night the empty slip fills up with mud.
A fisher knots his lantern to our rope.
The kitchen spoon goes pink with stove-top light.
My mother lays two eggs upon the salt
and slips her wedding ring inside a glass.
She taps it once. I turn towards the horn.
""")
stanza(nell, 'VII', """
One boot of mud. One thumbprint made of salt.
One hitch of rope. One ring inside a glass.
One spoon held to the light. One working bell.
""")
kit['entries']['VII.1'] = 'The horn takes one small sounding of the mud.'
save('baseline', b)
save('nell', nell)
save('kit', kit)

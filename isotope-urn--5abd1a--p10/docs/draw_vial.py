"""Generate original plate artwork. Python standard library; deterministic."""
from pathlib import Path
import random
r = random.Random(173)
parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 264" fill="none">
<defs>
<pattern id="engrave" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 5l5-5" stroke="#f3ebcb" opacity=".37" stroke-width=".65"/></pattern>
<pattern id="grid" width="26" height="26" patternUnits="userSpaceOnUse"><path d="M26 0H0V26" stroke="#c1bca6" opacity=".07"/></pattern>
<pattern id="etch" width="4" height="6" patternUnits="userSpaceOnUse"><path d="M1 0l0 6" stroke="#fff3cf" opacity=".45"/></pattern>
<linearGradient id="body"><stop stop-color="#9aa29b" stop-opacity=".45"/><stop offset=".09" stop-color="#a4a59a" stop-opacity=".09"/><stop offset=".22" stop-color="#d8ddce" stop-opacity=".28"/><stop offset=".42" stop-color="#394440" stop-opacity=".17"/><stop offset=".76" stop-color="#7e8b83" stop-opacity=".10"/><stop offset="1" stop-color="#cdd4be" stop-opacity=".37"/></linearGradient>
<clipPath id="inside"><path d="M-48 -73 Q-67 -57 -64 -40L-62 74 Q-62 91 -50 95 Q0 104 50 95 Q62 91 62 74L64 -40 Q67 -57 48 -73Z"/></clipPath>
</defs><path fill="url(#grid)" d="M0 0h640v264H0z"/>
<g stroke="#a8b4a6" opacity=".28" stroke-width=".7"><path d="M50 24v12m-6-6h12M600 228v12m-6-6h12"/><circle cx="340" cy="118" r="94" stroke-dasharray="1 6"/><path d="M198 118h36m208 0h43M340 19v10m0 178v12"/></g>
<g transform="translate(349 127) rotate(15)">
<path d="M-38 -94L-38 -80Q-68 -67 -68 -45L-66 78Q-66 97 -52 100Q0 112 52 100Q66 97 66 78L68 -45Q68 -67 38 -80L38 -94Z" fill="url(#body)" stroke="#c4c9b9" stroke-width="1.6"/>
<path d="M-34 -90V-78Q-61 -62 -62 -45L-60 79Q-59 91 -49 94Q0 104 49 94Q60 91 60 79L62 -45Q61 -62 34 -78V-90" stroke="#a1aca4" stroke-width=".8"/>
<g clip-path="url(#inside)">
<path d="M-80 16Q-43 -8 -16 6T34 -3T80 1V110H-80Z" fill="#a67240"/>
<path d="M-75 35Q-26 10 5 21T73 6V110H-75Z" fill="#d99a56"/>
<path d="M-71 55Q-47 28 -10 43T72 25V110H-71Z" fill="#86653c"/>
<path d="M-71 74Q-29 52 -1 61T71 47V110H-71Z" fill="#d8ae72"/>
''']
for _ in range(1450):
    x,y=r.uniform(-69,69),r.uniform(0,106)
    if y < 4+6*__import__('math').sin(x*.11): continue
    stroke=r.choice(['#372f2b','#f5d59c','#895c33','#eac08a','#514339'])
    parts.append(f'<path d="M{x:.1f} {y:.1f}l{r.uniform(.3,2):.1f} -1" stroke="{stroke}" opacity=".8" stroke-width="{r.uniform(.6,1.6):.1f}"/>')
parts.append('''</g><path d="M-60 -43L-57 78M-54 -38L-52 72M49 -49L48 80" stroke="#f4edd3" opacity=".56" stroke-width="1.6"/><path d="M-56 -58Q-48 -71 -36 -74M-57 87Q-10 101 45 90" stroke="#f3e8c6" opacity=".6"/>
<g fill="#b98d5d" stroke="#ddbb85"><path d="M-38 -100Q0 -108 38 -100L36 -84Q0 -78 -36 -84Z"/><ellipse cy="-100" rx="38" ry="6"/><path d="M-38 -99Q0 -91 38 -99V-85Q0 -78 -38 -85Z" fill="url(#etch)"/></g>
<path d="M-42 -87Q0 -79 42 -87L42 -78Q0 -70 -42 -78Z" fill="#525d54" stroke="#c8c7b1"/>
<path d="M-13 -101L5 -102L8 -63L0 -66L-8 -62Z" fill="#6c8ab4" stroke="#c0cce1"/><path d="M-8 -98l9 28m-2-29l4 23" stroke="#a7bad8" opacity=".6"/>
<g transform="translate(29 -39)"><path d="M0 0h16m-8 7h8m-12 7h12m-8 7h8m-16 7h16m-8 7h8" stroke="#efe5c8" opacity=".7"/></g></g>
<g stroke="#b4b9a9" opacity=".6" stroke-width=".65"><path d="M410 46h38l14-14h44M270 165h-51l-15-16h-25"/><circle cx="410" cy="46" r="2"/><circle cx="270" cy="165" r="2"/></g></svg>''')
Path(__file__).resolve().parents[1].joinpath("vial.svg").write_text("".join(parts))

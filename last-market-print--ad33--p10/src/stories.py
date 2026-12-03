"""Four successive market actions drawn into one block.

A bay is flat until its ground has received its final ink.  Everything inside
that bay then emerges from reserved ground, even if adjoining bays stay flat.
"""
from xml.sax.saxutils import quoteattr


def market_strip(values):
    chunks=[]
    def path(d, k):
        chunks.append(f'<path d={quoteattr(d)} fill="{values[k]}"/>')
    def line(d, k, width):
        chunks.append(f'<path d={quoteattr(d)} fill="none" stroke="{values[k]}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')
    def dot(x,y,r,k):
        chunks.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{values[k]}"/>')
    def begin(x, ground):
        chunks.append(f'<g transform="translate({x},349)">')
        path('M0 0 L222 0 224 211 0 213Z',ground)
    def end():
        chunks.append('</g>')
    def head(x,y,g,k,flip=False):
        # Headcloth, tied knot and profile identify the same keeper in each scene.
        transform=f'translate({x},{y})' + (' scale(-1,1)' if flip else '')
        chunks.append(f'<g transform="{transform}">')
        path('M-12 1 Q-13 -10 -3 -15 Q6 -18 14 -13 L23 -15 20 -7 12 -5 Q17 1 14 7 L10 12 10 19 0 19 -3 13 -8 12 -9 8 -14 7 -11 3Z',k)
        line('M-9 -5 Q0 -13 12 -11 M14 -10 l5 -2',g,2.8)
        dot(-6,1,1.2,g)
        chunks.append('</g>')
    def hook(x,y,k):
        line(f'M{x} {y} v13 q0 6 -5 6 q-4 0 -4 -4',k,2.8)
    def fish(x,y,scale,g,k):
        chunks.append(f'<g transform="translate({x},{y}) scale({scale})">')
        path('M-30 0 L-48 -13 -43 1 -49 13 -28 7 Q-3 29 26 8 L34 2 28 0 Q18 -15 -5 -13 L-12 -20 -18 -13 -15 -9Z',k)
        line('M-23 -1 Q-10 -10 6 -8 M9 -7 Q15 1 10 8 M-14 1 q3 4 6 0 m3 0 q3 4 6 0',g,2.2)
        dot(22,-2,2.1,g)
        chunks.append('</g>')
    def spring(x,y,k,scale=1):
        chunks.append(f'<g transform="translate({x},{y}) scale({scale})">')
        line('M-7 -8 l13 -1 M-8 -3 l16 -1 M-10 2 l19 -1 M0 -12 q-1 13 -12 21 M0 -2 q3 6 12 9 M-5 8 l11 -1 0 10 -11 1Z M-4 13 l9 -1',k,2.2)
        chunks.append('</g>')

    # Opening. Paper ground + yellow silhouettes are already legible on the first pull.
    begin(22,0)
    path('M0 7 Q76 5 125 0 L170 0 168 10 Q98 18 0 16Z',3)
    path('M0 21 L10 20 9 197 1 200Z',3)
    line('M15 19 q42 15 99 -1',3,2)
    hook(38,24,3)
    fish(49,59,.76,0,3)
    line('M39 42 l6 10',3,2)
    # Tenant opens the stall, right hand holding upright a sheet for sale, left up in greeting.
    head(145,79,0,3,True)
    path('M137 91 Q147 86 157 94 L165 110 187 102 196 83 203 86 195 112 166 125 170 161 126 164 127 133 109 123 95 113 99 103 123 115Z',3)
    path('M195 87 l-3 -8 2 -7 3 9 1 -15 3 -1 0 13 4 -14 3 1 -3 15 6 -10 2 2 -6 13 -7 7Z',3)
    path('M49 77 L99 73 108 129 57 135Z',4)
    path('M54 82 L94 79 101 124 61 129Z',0)
    spring(77,100,3,1.1)
    line('M97 103 l12 4',3,5)
    path('M18 151 L170 144 191 151 188 164 18 174Z M31 173 L42 171 40 207 30 209Z M166 162 L176 159 181 200 172 201Z',3)
    for i in range(3):
        path(f'M34 {144-i*3} l41 -3 9 3 -41 4Z',3)
    line('M130 149 l20 -2 M27 161 l65 -5',0,2)
    end()

    # Second pull. The lantern is now in the keeper's hands, visibly detached from the hook.
    begin(252,1)
    path('M0 3 Q75 0 215 2 L222 11 4 15Z',4)
    hook(105,15,4)
    line('M71 20 q18 10 29 0',3,2)
    head(152,84,1,4)
    path('M139 96 Q149 92 161 99 Q173 106 174 124 L186 173 134 184 126 154 129 132 115 121 106 95 88 80 91 75 115 89 128 110Z',4)
    # Two separated oversized hands cradle the same fish.
    path('M140 107 L125 114 117 126 94 124 78 110 73 114 88 132 118 140 143 123Z',4)
    path('M92 79 l-10 -5 -3 -5 -4 -1 0 6 11 9Z M77 113 l-7 -3 -3 -5 -3 1 2 7 8 5Z',4)
    fish(71,92,.95,1,4)
    line('M66 78 Q67 64 83 62 Q90 61 93 66',4,2.2)
    path('M139 177 L154 176 149 202 134 204Z M163 173 L177 171 184 198 169 201Z',4)
    line('M135 202 l-13 3 M177 200 l12 -1',4,5)
    line('M135 160 l35 -6 M142 170 l11 -3',1,2.4)
    path('M7 167 L75 162 77 169 8 175Z M14 174 l7 -1 -1 27 -6 1Z',3)
    end()

    # Third pull. The last sheet is wide, with an exposed curling end and two hands at the table.
    begin(482,2)
    path('M0 4 L200 0 224 3 223 12 1 15Z',4)
    hook(51,15,4)
    hook(82,13,4)
    head(128,73,2,4)
    path('M122 85 Q140 78 151 89 L167 108 177 143 164 156 130 148 129 128 104 118 90 129 81 124 99 106 121 105Z',4)
    path('M149 99 L140 109 132 122 109 129 100 139 92 137 99 124 121 114 135 98Z',4)
    path('M153 147 L169 151 175 193 161 199 152 170 144 194 128 195 133 148Z',4)
    line('M128 195 l-11 3 M163 197 l12 -1',4,5)
    # Counter and page. Reserve a wide shallow fold, then spiral the paper at its leading edge.
    path('M7 153 L142 143 169 152 169 163 8 176Z M20 175 l9 -1 -2 34 -7 1Z M153 161 l8 -1 7 41 -8 1Z',4)
    path('M22 134 Q28 126 37 129 L95 123 108 142 49 151 Q35 160 25 151 Q17 145 22 134Z',4)
    path('M37 133 L91 128 102 139 47 147 Q48 137 37 133Z',2)
    line('M38 135 Q26 130 25 140 Q24 149 31 150 Q40 151 41 143 Q41 138 35 138 Q30 138 31 143',2,2.4)
    line('M60 133 l10 9 M66 132 l9 9',4,2.5)
    line('M99 129 l-7 6 M84 125 l-9 5',4,4)
    line('M15 162 l47 -5',2,2)
    end()

    # Last pull. The keeper leaves with a basket after drawing the two shutter leaves together.
    begin(712,3)
    path('M1 4 L219 0 222 12 0 17Z',4)
    path('M7 23 L118 17 119 167 8 177Z',4)
    for i in range(9):
        line(f'M15 {33+i*14} l94 -7',3,4)
    line('M62 23 l0 143',3,3.8)
    # Blocked latch, padlock and turned sign 休 on the closed stall.
    path('M39 106 L82 94 87 100 43 113Z',3)
    line('M58 109 q-1 -10 4 -11 q5 0 5 9',3,2.6)
    path('M56 106 l15 -2 0 13 -15 3Z',3)
    dot(64,111,1.8,4)
    path('M25 36 L55 33 59 62 29 67Z',3)
    line('M36 42 l-5 10 m4 -6 2 12 M41 46 l11 -2 M46 39 l2 18 M46 46 l-6 9 M47 46 l8 6',4,2.1)
    # Walking toward the lane, a tied parcel under the opposite arm.
    head(161,74,3,4,True)
    path('M151 87 Q165 81 177 93 L187 116 200 125 197 132 180 127 171 117 175 147 145 153 136 140 137 119 125 133 117 130 133 104Z',4)
    path('M145 150 L157 146 151 168 137 194 124 190 136 165Z M160 146 L172 145 177 163 195 177 189 187 167 176 159 167Z',4)
    line('M126 192 l-11 1 M191 185 l12 -4',4,5)
    line('M146 126 l21 -2 M149 131 l10 -1',3,2.6)
    # Handle connects directly to the lower hand.
    line('M97 148 q7 -24 18 -22 q13 0 15 19',4,4)
    path('M91 147 L136 141 135 161 98 172Z',4)
    for i in range(5):line(f'M{98+i*7} 150 l5 12',3,1.8)
    line('M99 158 l31 -7',3,2)
    end()
    return ''.join(chunks)

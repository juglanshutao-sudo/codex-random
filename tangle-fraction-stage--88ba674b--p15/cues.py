"""Print diagrams for a caller who has no record of the initial dance."""
# The swap diagram reads from before to after horizontally. Its strokes denote
# the moving end positions in this one move; neutral inks reveal no rope history.
SWAP = """
<svg role="img" aria-label="右侧换位顺序图" viewBox="0 0 260 100" xmlns="http://www.w3.org/2000/svg">
<title>右上从上方越过右下，最后右上到右下、右下到右上</title>
<g fill="#243e3c" font-family="sans-serif" font-size="12">
<text x="24" y="14">起步</text><text x="206" y="14">落位</text>
<text x="6" y="43">NE</text><text x="6" y="81">SE</text>
<text x="233" y="43">NE</text><text x="233" y="81">SE</text></g>
<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path d="M32 77 H73 L120 61 M140 54 L188 38 H224 M218 34 L224 38 218 42"
 stroke="#686d66" stroke-width="3"/>
<path d="M32 38 H73 L188 77 H224 M218 73 L224 77 218 81"
 stroke="#1d3939" stroke-width="4"/></g>
</svg>"""

ROTATE = """
<svg role="img" aria-label="全场逆时针站位图" viewBox="0 0 260 112" xmlns="http://www.w3.org/2000/svg">
<title>NE 到 NW，NW 到 SW，SW 到 SE，SE 到 NE</title>
<g fill="#243e3c" font-family="sans-serif" font-size="13" text-anchor="middle">
<text x="49" y="22">NW</text><text x="211" y="22">NE</text>
<text x="49" y="82">SW</text><text x="211" y="82">SE</text>
<text x="130" y="54">逆时针 90°</text><text x="130" y="106">↑ 南侧指挥面朝北</text></g>
<g fill="none" stroke="#1d3939" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
<path d="M185 18 H77 M84 13 L77 18 84 23"/>
<path d="M49 30 V64 M44 57 L49 64 54 57"/>
<path d="M77 78 H184 M177 73 L184 78 177 83"/>
<path d="M211 65 V32 M206 39 L211 32 216 39"/></g>
</svg>"""

STOP_DIAGRAM = """
<svg role="img" aria-label="停止后水平理绳的参照" viewBox="0 0 162 85" xmlns="http://www.w3.org/2000/svg">
<title>固定四个当下的持绳者。整理后两根水平绳分别连接西北与东北、西南与东南。</title>
<g font-family="sans-serif" font-size="13" fill="#243e3c">
<text x="3" y="22">NW</text><text x="138" y="22">NE</text>
<text x="3" y="67">SW</text><text x="138" y="67">SE</text></g>
<g stroke="#263d39" stroke-width="3" stroke-linecap="round">
<path d="M33 18 H130 M33 63 H130"/></g></svg>"""

ACTION_DIAGRAMS = (
    '<div class="two"><div class="cue"><strong>S · SWAP　东边两人换位</strong>'
    + SWAP + '只看右侧两人。NE 举绳上跨 SE，移到 SE；SE 低身从下穿过，到 NE。'
    '图中的断口标出下穿处。</div>'
    '<div class="cue"><strong>R · ROTATE　全体逆时针转位</strong>'
    + ROTATE + '四人握住原绳端，沿箭头一起走一角，带动两绳整体转动。'
    '指挥站在场外原位。</div></div>'
)

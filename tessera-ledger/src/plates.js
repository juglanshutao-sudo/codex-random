// Hand-drawn plates, in a common 400 × 260 specimen frame.
const Plates = (() => {
  const mirror = 'translate(400 0) scale(-1 1)';
  const fixed = n => Number(n.toFixed(2));

  function path(d, fill, stroke = 'none', width = 1, extra = '') {
    return `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`;
  }

  function gradient(id, colors, x1, y1, x2, y2) {
    const stops = colors.map(([offset, color]) => `<stop offset="${offset}%" stop-color="${color}"/>`).join('');
    return `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}">${stops}</linearGradient>`;
  }

  // Tapered washes along the underside of a rib, with a fine bright upper edge.
  function ribs(paths, ink, light, width = 0.7) {
    const combined = paths.join(' ');
    return path(combined, 'none', ink, width + 1.7, 'opacity=".16" transform="translate(0 1)"')
      + path(combined, 'none', light, width + 0.3, 'opacity=".9" transform="translate(0 -.6)"')
      + path(combined, 'none', ink, width);
  }

  function patterns(p) {
    return `<pattern id="${p}-scale" width="13.8" height="9.2" patternUnits="userSpaceOnUse" patternTransform="rotate(-16)">
      <g fill="none" stroke-linecap="round">
        <path d="M.4 1.9q1.2-.8 2.4-.8M4.7 4.7l1.9-.5M.1 7.4l.8-.2M10 1.3l.7-.2M9.1 6.7l1.3-.3M12.6 3.6l.45-.1" stroke="#31392c" stroke-width=".43" opacity=".63"/>
        <path d="M.9 2.4l1.2-.3M4.5 5.1l1.5-.3M9.9 7.2l.7-.2M8.2 2.9l.6-.2" stroke="#fffae3" stroke-width=".44" opacity=".7"/>
      </g></pattern>
      <pattern id="${p}-hatch" width="4.8" height="4.2" patternUnits="userSpaceOnUse" patternTransform="rotate(9)">
        <path d="M-.8 4.3Q1.8 3.1 4.9 2.6M.1 1.4l1.9-.5" fill="none" stroke="#3c3028" stroke-width=".46" opacity=".64" stroke-linecap="round"/>
      </pattern>`;
  }

  // Engraved strokes follow the direction of growth from the wing base.
  function fan(x, y, firstAngle, lastAngle, count, length, color, opacity) {
    let marks = '';
    for (let i=0;i<count;i++) {
      const t=i/(count-1);
      const angle=(firstAngle+(lastAngle-firstAngle)*t)*Math.PI/180;
      const start=5+6*(.5+.5*Math.sin(i*3.19));
      const end=length*(.64+.36*Math.sin(t*Math.PI))*(.7+.3*Math.sin(i*2.51));
      const dx=Math.cos(angle), dy=Math.sin(angle);
      const px=fixed(x+dx*start), py=fixed(y+dy*start);
      marks+=`M${px} ${py}q${fixed(dx*end*.52)} ${fixed(dy*end*.64+1.3)} ${fixed(dx*end)} ${fixed(dy*end)}`;
    }
    return path(marks,'none',color,.44,`opacity="${opacity}"`);
  }

  function fringe(d) {
    return path(d,'none','#624e3d',2.5,'stroke-dasharray=".38 1.4 .62 1.15 .46 1.32" opacity=".52"');
  }

  function eye(x, y, scale, kind) {
    const poly = kind === 'poly';
    // Imperfect ovals follow the crossvein and tilt slightly relative to the costa.
    const base = 'M-11 -.4C-11-7.3-6.6-11.4-.6-11.2 5.7-11 11.1-5.4 11.6.4 12 7.2 7.3 11.8.5 11.7-5.8 11.6-10.7 7-11-.4Z';
    const ring = (factor, color, tx = 0, ty = 0) =>
      path(base, color, 'none', 0, `transform="translate(${tx} ${ty}) scale(${factor})"`);
    return `<g transform="translate(${x} ${y}) rotate(${poly ? -20 : -24}) scale(${scale})">
      ${ring(1.05, poly ? '#92795b' : '#a29465')}
      ${ring(.97, poly ? '#e3c783' : '#cfb87d')}
      ${ring(.81, poly ? '#373239' : '#715749', .5, -.05)}
      ${poly ? ring(.63, '#697a85', .1, -.8) + ring(.48, '#282c32', .4, .1) : ring(.63, '#b7a579', 0, -.2)}
      ${ring(poly ? .28 : .49, poly ? '#ead7a0' : '#dacf99', .3, -.8)}
      ${path(poly ? 'M-3.7-.8Q-2.8-4.6.4-4.7 2-4.8 2.1-3.4 1.9-.8.8 1.7-.5 3.4-2.6 1.9Z' : 'M-4.8.1Q-4.4-3.1-2.4-4.3.3-6.5 3.1-5.5 1.6-3.4 1.4-.5.9 2.9-1.8 3.4-4.2 3.6-4.8.1Z', '#f2eaca')}
      ${path('M-10-2l.5-1M-9.1-5l.7-.9M-7.4-6.9l.8-.8M6.8 6.2l.6-.8M4.5 7.9l.8-.5','none',poly?'#e0c79c':'#b8a070',.68)}
      ${path('M-7.5 4.8Q-4.2 10.4 2.8 9.2M3.8-8.1Q7-6.6 8.1-3.6','none','#f4e2b2',.57)}
      </g>`;
  }

  function luna(p) {
    const fore = 'M201 87C217 73 237 62 265 55 298 46 327 30 360 24 372 22 380 21 389 22 384 34 374 45 369 57 361 75 350 89 337 98 328 104 315 106 303 109 276 116 239 120 207 114Z';
    const hind = 'M202 100C219 82 253 79 278 86 305 93 326 111 328 130 329 139 324 150 316 156 313 162 307 166 301 168 296 173 296 180 298 190 303 211 318 223 317 237 317 245 311 249 303 251 309 244 310 239 305 232 300 225 290 219 284 209 277 200 275 184 266 177 261 174 257 175 252 172 244 173 237 170 232 166 222 163 217 156 211 149 203 138 201 122 202 100Z';
    const foreRibs = [
      'M205 92Q266 57 382 26','M207 95Q239 82 274 81Q317 58 379 31',
      'M274 81Q326 73 372 44','M274 81Q326 87 365 58',
      'M210 100Q239 90 272 89Q314 97 355 79','M272 89Q301 102 341 95',
      'M209 106Q238 103 265 98Q286 107 317 105','M210 109Q238 111 264 104Q277 111 298 111',
      'M270 80Q266 85 270 91','M325 55Q348 40 374 30'
    ];
    const hindRibs = [
      'M207 106Q246 114 282 122Q307 125 327 122','M209 108Q250 124 284 127Q304 135 325 139',
      'M210 110Q246 133 276 133Q298 146 316 155','M208 111Q243 142 270 140Q284 154 302 166',
      'M207 111Q234 148 260 150Q280 166 289 187T310 230','M207 113Q220 149 240 160Q249 168 254 172',
      'M207 115Q212 144 223 159','M262 148Q271 152 275 164','M282 122Q276 126 278 134'
    ];
    const defs = gradient(p+'-fore', [[0,'#68785e'],[19,'#91a781'],[47,'#c5d7a6'],[70,'#c3d8ac'],[88,'#a7c8a3'],[100,'#d4d9ae']], 211,119,365,17)
      + gradient(p+'-hind', [[0,'#7d9a79'],[30,'#bfcea0'],[54,'#b2c598'],[72,'#94ad89'],[90,'#8b9e7a'],[100,'#b0af88']], 202,109,328,168)
      + gradient(p+'-rim', [[0,'#53483d'],[35,'#79614f'],[67,'#98756f'],[100,'#b89c8c']], 204,93,390,24)
      + `<clipPath id="${p}-foreClip">${path(fore,'black')}</clipPath><clipPath id="${p}-hindClip">${path(hind,'black')}</clipPath>`;
    const wing = path(hind,`url(#${p}-hind)`,'#56664d',1.3)
      + `<g clip-path="url(#${p}-hindClip)">`
      + path('M229 164Q245 174 258 167 266 165 278 179 284 184 290 195 298 215 313 220 321 231 311 244L307 255 325 248 329 225 310 190 303 170Q291 176 281 161 274 154 265 158 248 167 229 160Z','#d6d4a5')
      + path('M214 144Q239 171 255 166 268 159 282 180 287 188 295 205 301 217 309 224Q319 237 308 248','none','#8e7465',2.1)
      + path('M218 146Q239 164 252 162 264 157 273 166 286 179 291 192M292 199Q304 222 310 223','none','#eee4b9',1.1)
      + path('M206 122Q225 146 249 144 272 142 289 155 308 161 327 139L335 151 313 178 287 186Q274 160 250 158 230 161 211 139Z',`url(#${p}-hatch)`,'none',0,'opacity=".51"')
      + ribs(hindRibs,'#798b64','#e1e3b6',.67)
      + path(hind,`url(#${p}-scale)`,'none',0,'opacity=".76"')
      + fan(203,105,17,70,46,60,'#475f4d',.68) + fringe(hind) + eye(264,133,1.17,'luna') + '</g>'
      + path(fore,`url(#${p}-fore)`,'#54644c',1.4)
      + `<g clip-path="url(#${p}-foreClip)">`
      + path('M204 102Q233 74 269 67 294 64 317 52 348 35 382 29L390 17 338 20 251 45 202 75Z','#809979', 'none',0,'opacity=".47"')
      + path('M237 104Q271 92 298 98 334 106 375 57 365 78 351 93 329 106 307 108 266 116 236 111Z','#e2dfb2','none',0,'opacity=".8"')
      + path('M211 109Q241 110 263 105T298 104Q338 112 368 63 348 97 327 103T267 113 207 117Z',`url(#${p}-hatch)`,'none',0,'opacity=".66"')
      + ribs(foreRibs,'#7b8c6c','#e7e8bd',.7)
      + path('M201 87Q235 60 269 53 291 48 325 34 357 21 390 20L386 27Q361 26 327 40 290 54 269 59 234 66 208 93Z',`url(#${p}-rim)`)
      + path('M208 90Q237 67 270 59 296 52 329 39 358 27 381 26','none','#e2cfaa',1.35)
      + path('M212 84Q235 67 261 59M278 54Q295 50 311 42M347 30l22-6','none','#c6a7a0',.72)
      + path('M321 104Q348 99 367 66T386 28','none','#ada689',2.3)
      + path(fore,`url(#${p}-scale)`,'none',0,'opacity=".78"')
      + fan(202,102,-30,12,48,75,'#405d4d',.67) + fringe(fore) + eye(276,81,.91,'luna') + '</g>';
    return { defs, wing, body:'silk' };
  }

  function hawk(p) {
    const fore = 'M201 88Q225 69 258 57C296 44 341 29 390 20 380 34 371 51 358 67 341 87 322 98 299 106 273 115 239 123 207 128Z';
    const hind = 'M205 107Q234 91 258 97 280 104 294 124 309 141 311 153 303 168 280 175 263 182 244 178 226 170 216 155 207 135 205 107Z';
    const defs = gradient(p+'-fore', [[0,'#596749'],[25,'#8a9c6b'],[50,'#99aa7e'],[75,'#bcc4a1'],[100,'#8b9c75']],201,112,385,23)
      + gradient(p+'-hind',[[0,'#62564b'],[44,'#8a7967'],[80,'#b19581'],[100,'#d0af96']],206,110,306,163)
      + `<clipPath id="${p}-foreClip">${path(fore,'black')}</clipPath><clipPath id="${p}-hindClip">${path(hind,'black')}</clipPath>`;
    const wing = path(hind,`url(#${p}-hind)`,'#544e41',1.5)
      + `<g clip-path="url(#${p}-hindClip)">`
      + path('M207 117Q236 106 261 113 286 121 300 139 277 128 263 130 242 132 227 156 213 147 207 117Z','#5d6252')
      + path('M213 127Q235 126 248 133T278 141Q297 144 308 151 291 151 277 153 257 154 242 166T222 153Z','#b68e89')
      + path('M227 161Q239 171 254 170 269 161 282 159 298 158 309 151','none','#e4c7ae',3.9)
      + ribs(['M208 114Q246 129 301 149','M210 117Q242 144 279 173','M208 116Q224 146 250 177','M210 114Q256 120 304 142'],'#817461','#d4beaa',.68)
      + fan(205,114,11,69,36,71,'#514f41',.57) + fringe(hind) + path(hind,`url(#${p}-scale)`,'none',0,'opacity=".9"') + '</g>'
      + path(fore,`url(#${p}-fore)`,'#44523f',1.5)
      + `<g clip-path="url(#${p}-foreClip)">`
      + path('M202 91Q244 65 276 58 264 70 253 71 236 71 225 90 217 102 205 104Z','#3e5140')
      + path('M209 112C221 100 229 85 244 80 256 75 274 76 286 62 299 49 315 44 334 41 306 54 306 69 285 76 265 83 257 88 251 100 242 117 228 120 209 126Z','#d4c9ac')
      + path('M207 122Q222 115 228 104 242 81 258 81 278 80 290 67 306 50 319 47 302 59 300 69 296 80 281 83 259 85 252 105 242 125 211 134Z','#8c8b70')
      + path('M211 131Q241 120 252 102 260 90 276 88 259 96 261 108 265 118 251 125Z','#4e634a')
      + path('M244 63Q276 42 292 46 286 52 276 56 264 61 260 68 250 72 238 73Z','#647951')
      + path('M277 100Q289 93 289 83 290 74 303 68 312 63 318 53 327 42 346 39 336 45 334 53 331 64 316 70 304 75 306 84T297 99Q285 103 277 100Z','#627b58')
      + path('M282 101Q298 98 301 87 304 73 317 69 330 65 338 52 354 35 378 27 361 43 356 56 349 66 336 68 322 70 318 79 311 95 299 102Z','#bd9b99')
      + path('M300 98Q309 94 315 83 325 65 338 65 355 62 367 40','none','#eee0bd',2.2)
      + path('M315 91Q327 74 337 73 347 71 353 65 341 89 315 96Z','#455e49')
      + path('M305 55Q322 34 346 30T386 20Q365 29 353 37 331 46 323 55Z','#486147')
      + path('M369 24Q378 21 392 18L384 31 373 43Q375 35 369 34 362 34 357 36Z','#d3c6ad')
      + path('M207 111Q250 74 271 76Q289 73 299 63M263 108Q295 96 330 78M213 126Q241 117 258 111','none','#f0ddbc',.84)
      + ribs(['M204 91Q287 53 383 24','M208 105Q256 83 283 74Q332 63 381 34','M279 75Q321 78 358 63','M208 120Q250 108 275 93Q309 90 342 84'],'#696e55','#d8d4b3',.48)
      + fan(205,106,-31,6,39,83,'#455441',.63) + fringe(fore) + path(fore,`url(#${p}-scale)`,'none',0,'opacity=".87"') + '</g>';
    return { defs, wing, body:'hawk' };
  }

  function polyphemus(p) {
    const fore='M201 92C222 66 253 47 283 39 312 32 344 25 376 24 385 23 389 26 388 32 385 53 380 70 370 85 355 105 332 115 305 120 274 125 238 130 207 122Z';
    const hind='M204 110Q230 93 256 95C284 97 310 110 327 133 341 153 340 174 329 185 323 191 316 192 311 195 305 200 296 200 290 202 279 207 268 203 260 202 245 202 234 195 226 185 210 167 204 142 204 110Z';
    const defs=gradient(p+'-fore',[[0,'#755340'],[24,'#a67b51'],[51,'#c29563'],[75,'#d0aa75'],[100,'#ab896a']],205,117,380,34)
      +gradient(p+'-hind',[[0,'#826447'],[28,'#ad885c'],[52,'#be9a69'],[75,'#b5926d'],[100,'#a17f5e']],209,110,329,190)
      +`<clipPath id="${p}-foreClip">${path(fore,'black')}</clipPath><clipPath id="${p}-hindClip">${path(hind,'black')}</clipPath>`;
    const hindRibs=['M209 114Q257 126 326 135','M209 118Q267 142 336 153','M208 122Q258 152 334 172','M208 123Q249 159 313 194','M209 126Q243 175 287 201','M210 130Q229 176 263 200','M210 136Q219 172 235 191'];
    const foreRibs=['M206 93Q267 52 384 29','M208 98Q252 70 282 73Q337 53 385 35','M281 73Q339 68 382 47','M281 74Q330 83 379 62','M208 105Q249 87 280 83Q331 97 372 79','M280 83Q316 105 356 96','M208 115Q247 109 267 97Q286 112 331 112','M212 120Q247 121 261 110Q277 119 302 121'];
    const wing=path(hind,`url(#${p}-hind)`,'#564733',1.5)
      +`<g clip-path="url(#${p}-hindClip)">`
      +path('M207 126Q223 173 255 186 268 192 281 189 298 187 310 180 327 169 337 147L344 158Q333 187 317 196 297 211 267 211 220 202 207 161Z','#a38979')
      +path('M215 145Q231 178 255 185 268 191 280 187 317 185 336 153','none','#574f4a',3)
      +path('M216 145Q236 177 257 182 279 193 308 176 326 163 334 150','none','#e2c899',2)
      +path('M219 153Q230 183 255 194 273 200 290 196 323 190 338 163','none','#d2af85',2.6)
      +ribs(hindRibs,'#907251','#d9bc87',.72)
      +path('M237 131C249 121 266 114 287 116 307 119 319 131 315 146 312 160 296 171 278 170 255 170 246 155 237 131Z','#7e7363')
      +path('M243 131C254 124 270 118 286 119 301 119 315 127 313 141 312 156 297 167 278 167 259 167 249 153 243 131Z','#484044')
      +path('M251 130Q273 117 292 124 307 130 302 144 295 161 275 161 254 158 251 130Z','#647278')
      +path('M251 137Q266 122 286 126 306 129 302 144 292 133 280 137 266 142 263 153Q254 147 251 137Z','#41444a')
      +fan(205,115,6,68,49,72,'#775a40',.64)+fringe(hind)+eye(278,142,1.45,'poly')
      +path(hind,`url(#${p}-scale)`,'none',0,'opacity=".84"')+'</g>'
      +path(fore,`url(#${p}-fore)`,'#614b3a',1.5)
      +`<g clip-path="url(#${p}-foreClip)">`
      +path('M205 95Q223 65 251 52 263 52 274 50 257 56 253 67 248 80 232 89Q218 99 208 113Z','#956e50')
      +path('M204 104Q237 98 250 77T274 51Q254 59 245 76 236 91 205 98Z','#cba074')
      +path('M204 103Q234 95 248 75 254 59 268 54','none','#755843',2)
      +path('M386 21C368 38 359 53 349 69 335 93 306 110 279 124L323 128Q382 106 399 58Z','#a98d79')
      +path('M388 24C369 40 357 58 346 74 331 94 307 110 282 122','none','#594d48',3.1)
      +path('M387 23C366 39 355 57 344 73 329 92 304 109 279 122','none','#ead5b2',2.2)
      +path('M389 32Q378 52 370 65T344 94Q329 108 309 117','none','#c8a688',5)
      +path('M389 31Q380 48 369 59L375 44Q381 32 375 31Z','#76605b')
      +path('M376 36Q369 41 364 45L368 35 376 29Z','#b9aaa3')
      +ribs(foreRibs,'#987950','#e1c18b',.67)
      +path(fore,`url(#${p}-scale)`,'none',0,'opacity=".94"')
      +fan(203,107,-36,11,53,90,'#775a40',.72)+fringe(fore)+eye(279,77,.79,'poly')+'</g>';
    return {defs,wing,body:'silkBrown'};
  }

  function antennaCurve(scale, ink, gold) {
    // Each pair of branches grows out of a curved rachis.
    let branches='',glints='';
    for (let i=1;i<25;i++) {
      const t=i/25;
      const x=198-31*t-8*t*t, y=83-47*t+14*t*t;
      const depth=(1.15+6.8*Math.sin(Math.PI*t)**.75)*scale;
      branches+=`M${fixed(x)} ${fixed(y)}q${fixed(-depth*.57)} ${fixed(-depth*.62)} ${fixed(-depth*.72)} ${fixed(-depth*1.61)}m${fixed(depth*.72)} ${fixed(depth*1.61)}q${fixed(-depth*.98)} ${fixed(-depth*.28)} ${fixed(-depth*1.68)} ${fixed(-depth*1.07)}`;
      if (i%2) glints+=`M${fixed(x-.65)} ${fixed(y-.15)}l${fixed(-depth*.95)} ${fixed(-depth*.56)}`;
    }
    return path(branches,'none',ink,.85)+path(glints,'none',gold,.38)+path('M198 83Q182.5 59.5 159 50','none',ink,1.35)+path('M193 75Q179 59 159 50','none',gold,.48);
  }

  function body(type,p) {
    const hawk=type==='hawk';
    const brown=type==='silkBrown';
    const ink=hawk?'#3e4939':brown?'#614e37':'#796d4b';
    const fur=hawk?'#81926d':brown?'#b38b5a':'#cbca9a';
    const gold=hawk?'#c7c9a3':brown?'#dbc494':'#f0e5b6';
    const penumbra=hawk?'#57674f':brown?'#937347':'#a09c72';
    const abdomen=hawk?'M194 105C184 129 190 159 197 184L200 194 204 183C211 158 214 127 206 105Z':'M194 112Q186 128 194 154 196 163 200 170 207 160 210 143 213 128 206 113Z';
    const antenna=hawk
      ? path('M196 86Q185 68 164 58 158 54 154 48 163 53 168 54 189 65 198 82Z',ink)+path('M195 81Q179 62 161 55','none',gold,.7)
      : antennaCurve(brown?1.08:.9,ink,fur);
    let lines='';
    for(let i=0;i<7;i++){
      const y=125+i*(hawk?7.8:5.55), w=(hawk?10:9.2)-i*.83;
      lines+=path(`M${fixed(200-w)} ${fixed(y)}q${fixed(w)} 4.8 ${fixed(2*w)} 0`,'none',ink,.9,'opacity=".85"')
        +path(`M${fixed(201-w)} ${fixed(y+1.4)}q${fixed(w-1)} 3.8 ${fixed(2*w-2)} 0`,'none',gold,.8);
    }
    let hairs='';
    for(let row=0;row<11;row++){
      for(let col=0;col<13;col++){
        const x=(col-6)*1.75+Math.sin(col*2+row)*.8, y=82+row*3.25+Math.sin(row*4+col)*1.9;
        const span=Math.sqrt(Math.max(0,1-((y-97)/18)**2))*12;
        if(Math.abs(x)>span) continue;
        hairs+=path(`M${fixed(200+x)} ${fixed(y)}q${fixed(x*.17)} 2 ${fixed(x*.35)} ${fixed(3.1+Math.cos(row+col)*1.7)}`,'none',(col+row)%4===0?ink:(col+row)%3?gold:penumbra,(row+col)%3?.45:.7,'opacity=".9"');
      }
    }
    const thorax='M200 76C196 76 191 80 190 85L187 88 189 90 185 95 187 96 185 103 187 103 187 110 190 109 191 117 194 115 196 120 200 118 204 121 207 115 209 116 211 109 214 110 213 102 215 101 212 94 214 93 211 87 209 87Q207 78 200 76Z';
    const furDef=gradient(p+'-fur',[[0,ink],[19,penumbra],[40,fur],[54,gold],[74,fur],[100,ink]],185,96,215,96);
    const bodyDef=gradient(p+'-body',[[0,ink],[27,penumbra],[47,fur],[70,penumbra],[100,ink]],189,129,211,129);
    return `<defs>${furDef}${bodyDef}</defs>`+antenna+`<g transform="${mirror}">${antenna}</g>`
      +path(abdomen,`url(#${p}-body)`,ink,1.05)
      +`<g clip-path="url(#${p}-abdomen)">${lines}</g>`
      +path(thorax,`url(#${p}-fur)`,ink,.75)
      +(hawk?path('M190 86Q191 82 195 80 199 87 196 97 194 105 193 110 188 101 190 86ZM210 86Q209 82 205 80 201 87 204 97 206 105 207 110 212 101 210 86Z',ink):'')
      +hairs
      +path('M190 86l-2.5 4M188 91l-2.2 5M187 98l-1.9 5.1M189 101l-1.8 5.6M188.5 106l-.6 5.1M191 107l-.3 6.7M192.4 111l.4 4M194 115l1 4M209.5 87l2.3 3.6M211 92l2.4 5M211.6 98l2.5 5M212 104l1.2 5M209.7 107l.4 5.9M207 112l-.4 4.5M204.6 114l-.6 4.6','none',fur,.8)
      +path('M194 80Q191 74 195 71 200 68 205 72 209 76 206 81Q200 85 194 80Z',fur,ink,1)
      +path('M193 74Q191 76 193 79 195 82 196 78 196 75 193 74ZM207 74Q209 76 207 79 205 82 204 78 204 75 207 74Z','#484537')
      +path('M196 74l1-3m1 4 1-4m2 4 1-4m1 5 1-3','none',gold,.65);
  }

  function moth(id,p) {
    const art=({luna,hawk,polyphemus})[id](p);
    const abdomen=art.body==='hawk'?'M194 105C184 129 190 159 197 184L200 194 204 183C211 158 214 127 206 105Z':'M194 112Q186 128 194 154 196 163 200 170 207 160 210 143 213 128 206 113Z';
    const offset=id==='hawk'?18:id==='polyphemus'?9:0;
    return `<defs>${patterns(p)}${art.defs}<clipPath id="${p}-abdomen">${path(abdomen,'black')}</clipPath><g id="${p}-right">${art.wing}</g></defs>
      <g transform="translate(0 ${offset})"><use href="#${p}-right"/><use href="#${p}-right" transform="${mirror}"/>${body(art.body,p)}</g>`;
  }

  function draw(id, prefix='spec') {
    // Encode punctuation so prefixes supplied by callers are safe inside SVG markup.
    const p='plate-'+String(prefix).replace(/[^A-Za-z0-9_-]/g, c=>'_'+c.codePointAt(0).toString(16)+'_');
    if (id==='luna'||id==='hawk'||id==='polyphemus') return moth(id,p);
    return '';
  }

  return {draw};
})();

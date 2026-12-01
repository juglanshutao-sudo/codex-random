/* The scenery and moving parts share one drawing. Only the cam and follower
   transforms change during playback, so the engraved marks travel with them. */
(function () {
  'use strict';

  const axisX = 387;
  const axisY = 383;
  const scale = 1.68;
  const shoeBottom = axisY - 25 * scale;
  let serial = 0;

  // Humpback seen from the port side, with the far fluke tipped toward us.
  const body = `M82 160 Q83 155 89 151 Q91 146 99 145 Q102 139 112 137
    C143 113 186 99 230 95 C278 89 316 91 358 100 C385 105 407 114 423 114
    Q436 114 445 106 Q451 98 458 99 Q460 100 455 107 Q450 117 458 118
    C500 125 548 109 573 85 Q584 73 588 64
    C573 64 565 60 557 56 Q554 55 552 56 Q548 54 548 51 Q542 50 541 47
    Q529 42 521 30 Q536 34 546 35 Q565 34 581 44 Q592 50 600 56 Q606 53 612 47
    Q619 35 632 32 Q640 31 654 24 Q650 34 644 39 Q643 43 639 47
    Q639 50 634 53 Q633 57 627 60 Q629 61 624 64 Q620 65 619 68 Q605 72 600 86
    C580 134 550 162 505 180 C462 199 417 211 373 219
    C306 230 237 232 181 220 Q120 209 91 185 Q77 174 79 167 Q78 164 82 160 Z`;

  const throat = `M80 166 C113 168 153 160 198 157 C219 155 235 156 250 164
    C267 174 283 192 304 201 Q336 216 381 217 Q313 235 222 229
    Q128 224 88 185 Q79 176 80 166 Z`;

  function randomSource(seed) {
    let value = seed;
    return () => {
      value = (Math.imul(value, 1664525) + 1013904223) >>> 0;
      return value / 4294967296;
    };
  }

  // Small tapered cuts build up like the marks in a two-colour linocut.
  function skinMarks() {
    const random = randomSource(72103);
    let fine = '', pale = '', marks = '';
    for (let i = 0; i < 1880; i++) {
      const x = 76 + random() * 580;
      const y = 27 + random() * 207;
      const rake = (x - 330) * 0.0016;
      const width = 0.25 + random() ** 2 * 1.9;
      const nib = 0.22 + random() * 0.77;
      const cut = `M${x.toFixed(1)} ${y.toFixed(1)}q${width.toFixed(1)} ${(rake * width - nib).toFixed(1)} ${(width * 1.8).toFixed(1)} ${(rake * width * 1.8).toFixed(1)}q${(-width * 0.9).toFixed(1)} ${nib.toFixed(1)} ${(-width * 1.8).toFixed(1)} ${(-rake * width * 1.8).toFixed(1)}z`;
      // Concentrate irregular white mottling on the rostrum, back and peduncle.
      if (random() < 0.095 + 0.31 * Math.exp(-((x - 137) ** 2 / 1700 + (y - 141) ** 2 / 280))) pale += cut;
      else if (random() < 0.4) fine += cut;
      else marks += cut;
    }
    return `<path d="${marks}" fill="#467888"/><path d="${fine}" fill="#75949b"/><path d="${pale}" fill="#d2d5b6"/>`;
  }

  function pleats() {
    let cuts = '';
    for (let i = 0; i < 24; i++) {
      const t = i / 23;
      const x = 75 + 190 * t;
      const y = 163 - 8 * Math.sin(t * Math.PI);
      const endX = 183 + 210 * t;
      const endY = 225 - 9 * t;
      cuts += `M${x.toFixed(1)} ${y.toFixed(1)} C${(x + 19 + 14 * t).toFixed(1)} ${(y + 16).toFixed(1)} ${(endX - 52).toFixed(1)} ${(endY - 8 - 12 * t).toFixed(1)} ${endX.toFixed(1)} ${endY.toFixed(1)} `;
    }
    return `<g clip-path="url(#wl-throat)"><path d="${cuts}" transform="translate(1 0)" fill="none" stroke="#f6eac8" stroke-width="2.35"/><path d="${cuts}" fill="none" stroke="#4a6870" stroke-width="1.12"/></g>`;
  }

  function whale() {
    return `<g transform="translate(0 18)">
      <use href="#wl-body" transform="translate(.9 2.2)" fill="#7a9a97"/>
      <use href="#wl-body" fill="#244b61" stroke="#203f50" stroke-width="1.7" stroke-linejoin="round"/>
      <g clip-path="url(#wl-whale)">
        <path d="M68 160 Q158 81 259 92 Q318 87 378 103 Q299 95 253 101 Q158 99 86 158 Z M365 107 Q428 124 455 104 Q450 119 464 123 Q537 129 579 82 Q558 121 512 132 Q480 143 446 135 Q422 123 365 107Z" fill="#76949c"/>
        <path d="M75 158 Q161 109 238 108 Q298 104 372 116 Q415 127 442 127 Q379 127 342 119 Q184 95 89 162Z" fill="#426b7c"/>
        <path d="M99 151 Q163 107 233 102 Q182 107 118 143 Z M218 100 Q283 90 349 105 Q286 99 232 102Z M588 61 Q575 56 558 46 Q541 40 527 33 Q541 46 556 52 Q573 62 588 61Z M605 64 Q619 54 627 43 Q638 36 650 28 Q636 33 628 37 Q616 48 605 64Z" fill="#b0bbad"/>
        <path d="M380 154 Q451 163 513 140 Q561 123 593 80 Q580 126 536 156 Q457 215 354 218 Q278 213 250 180 Q322 195 380 154 Z" fill="#193f53"/>
        <path d="M463 179 Q540 157 583 104 Q568 145 523 169 Q498 182 455 192Z" fill="#61828a"/>
        <path d="M369 214 Q486 194 549 149 Q509 187 433 208 Q388 218 359 220Z M532 38 Q559 57 585 62 Q562 62 550 52Z" fill="#c6cfb6"/>
        ${skinMarks()}
        <use href="#wl-ventral" fill="#d6dac1"/>
        ${pleats()}
        <path d="M78 165 Q109 169 157 160 Q195 153 220 154 Q242 154 257 165 Q270 173 280 177 Q265 176 250 167 Q231 157 208 159 Q168 161 132 167 Q103 171 78 168Z" fill="#1c3f4c"/>
        <path d="M85 160 Q109 155 132 149 M97 160 Q117 153 142 151 M228 149 Q243 146 254 152 M232 145 Q248 143 257 149 M260 153 Q271 154 278 161 M492 145 Q553 126 576 96 M507 148 Q549 132 566 116 M566 47 Q579 51 591 57 M627 42l-12 12" fill="none" stroke="#a1b2a9" stroke-width=".95" stroke-linecap="round"/>
        <path d="M323 201 C371 219 430 205 465 196 C421 216 368 225 319 223Z" fill="#526e78"/>
      </g>
      <path d="M87 152 q3-5 9-5 q3 1 0 3 q-5-1-9 2z M105 141 q3-5 8-5 q4 0 1 3z M126 130 q4-5 11-5 l-2 3z M148 120 q5-4 10-4 l-1 2z M167 112 q4-4 9-4 l-1 2z" fill="#c2c9ae"/>
      <g fill="#aabcb1" stroke="#385866" stroke-width=".65">
        <path d="M91 151q-.1-3.4 3.4-4.1q2.7-.2 2.5 1.5z M105 143q.7-3.4 4.1-4q2.4 0 2.6 1.3z M124 133q.7-3 4.6-4.3q2.1 0 2.4 1.3z M145 122q.8-2.7 4.2-3.4q1.9-.1 2.2 1z M107 153q1-2.7 3.7-3.1q2.3-.1 2.9 1.4z M129 145q.7-3.6 4.4-3.9q3.6.1 3.1 1.8z M150 137q.9-2.8 4.2-3.4q2.2.1 2.4 1.6z"/>
      </g>
      <path d="M538 39q17 4 31 13m-12-11 20 11m-7-6 13 7m31 2 14-15m-7 12 11-12" fill="none" stroke="#93aaa4" stroke-width=".8" stroke-linecap="round"/>
      <path d="M222 155 Q230 147 239 153 Q235 159 227 158Z" fill="#d1ceb0"/>
      <ellipse cx="231.5" cy="154.4" rx="4.1" ry="3" fill="#102d3e"/><circle cx="230.5" cy="153.6" r=".95" fill="#ede3bb"/>
      <path d="M220 155 Q228 145 239 150 M225 161 Q233 163 239 158" fill="none" stroke="#76949a" stroke-width="1.1" stroke-linecap="round"/>
      <!-- The long scalloped pectoral fin is characteristic of the humpback. -->
      <path d="M275 164 Q292 158 306 171 C324 188 340 199 359 209 C379 220 396 228 411 244 Q418 251 414 251 Q400 251 391 246 Q386 247 381 241 Q373 242 368 236 Q360 236 354 230 Q345 230 339 223 Q331 224 325 217 Q317 216 311 209 Q299 204 291 193 Q280 182 275 175" fill="#1d4255" stroke="#1c3c4d" stroke-width="1.65" stroke-linejoin="round"/>
      <path d="M277 168 Q295 162 311 180 C340 205 377 218 401 239 C363 217 326 211 303 188 Q289 173 277 172Z" fill="#587e89"/>
      <path d="M285 181 Q301 197 318 206 Q342 225 362 231 Q387 242 410 247 Q398 248 391 244 Q386 246 380 239 Q373 240 368 234 Q360 235 355 228 Q345 229 339 221 Q331 223 326 215 Q305 207 285 181Z" fill="#c1cbbb"/>
      <path d="M296 176 Q315 195 338 207 M309 180 Q327 197 349 208 M345 218 Q357 224 369 228 M367 226l14 8 M308 198l8 5 M295 186l4 3 M356 225l4 2" fill="none" stroke="#9cacaa" stroke-width="1" stroke-linecap="round"/>
    </g>`;
  }

  function seaLines() {
    const random = randomSource(40412);
    let marks = '';
    for (let row = 0; row < 23; row++) {
      const base = 177 + row * 4.2;
      for (let x = -18 + random() * 20; x < 760;) {
        const width = 6 + random() ** 1.4 * 61;
        const rise = (0.7 + row * .095) * Math.sin(x / 69 + row * .43);
        marks += `M${x.toFixed(1)} ${base.toFixed(1)}q${(width * .45).toFixed(1)} ${(rise - .8).toFixed(1)} ${width.toFixed(1)} ${rise.toFixed(1)} `;
        x += width + 4 + random() * 16;
      }
    }
    return marks;
  }

  // Each swell has its own shoreline. Engraved parallels follow that edge.
  const foreWater = `M-10 237 C17 240 37 231 58 226 Q77 221 93 227 Q109 232 133 233
    C167 239 183 230 205 225 Q226 220 241 224 Q231 222 226 228 Q253 228 270 238
    Q291 246 327 241 Q349 240 374 232 Q401 224 419 228 Q410 229 407 233
    Q430 230 452 238 C490 251 513 243 538 233 Q573 218 592 221 Q586 223 582 226
    Q598 223 612 227 Q608 228 606 230 Q635 230 650 235 Q674 244 702 237
    Q725 232 745 221 Q762 211 776 214`;
  const backWater = `M-10 209 Q17 202 41 204 Q66 207 89 199 Q108 192 124 195 Q118 198 116 200
    Q136 198 156 204 Q179 211 211 204 Q234 199 251 198 Q276 198 300 208 Q331 218 361 208
    Q389 198 420 205 Q454 213 477 206 Q499 201 521 195 Q537 190 554 192 Q547 194 544 198
    Q558 196 571 200 Q597 207 625 205 Q655 202 681 190 Q703 180 719 183 Q712 184 707 188
    Q723 185 736 190 Q752 194 770 191`;

  function makeSwell(outline, color, rim, carving, count) {
    let marks = '';
    for (let i = 1; i <= count; i++) {
      marks += `<path d="${outline}" transform="translate(${(i % 3 - 1) * 2} ${i * 3.15})" fill="none" stroke="${carving}" stroke-width="${i === 1 ? 0.95 : 0.65}" stroke-dasharray="${i % 2 ? '31 2 14 3 9 1 41 4' : '8 2 18 1 28 3'}"/>`;
    }
    return `<path d="${outline} L776 282H-10Z" fill="${color}"/><path d="${outline}" fill="none" stroke="${rim}" stroke-width="2.6" stroke-linejoin="round"/>${marks}`;
  }

  function shore() {
    return `<g>
      <path d="M0 149 Q21 149 42 144 L65 138 79 139 99 134 115 135 130 126 141 126 154 116 165 113 185 118 194 124 207 126 222 135 242 138 267 150 290 153 310 162 335 164 354 171 0 177Z" fill="#9bacaa"/>
      <path d="M0 134 L14 133 26 129 42 131 57 127 76 131 90 135 105 136 123 143 150 146 174 154 209 159 225 166 259 170 0 176Z" fill="#718f95"/>
      <path d="M0 151 Q23 148 43 152 L61 151 77 155 89 155 97 159 123 161 126 164 155 166 169 170 0 175Z" fill="#486b79"/>
      <path d="M0 160 Q52 153 100 163 M12 165l37-2 51 3 M25 169l88-1 M110 163l25 1 M1 147l28-2 M43 139l21 1" stroke="#b9c7b9" stroke-width="1" fill="none"/>
      <path d="M521 171 Q546 165 559 165 L579 158 595 156 616 146 628 145 642 136 650 133 662 134 677 128 686 132 697 130 708 135 724 132 736 136 746 135 760 140 V175Z" fill="#a3b5ad"/>
      <path d="M601 172 Q622 167 639 166 L655 160 666 161 686 151 703 147 710 143 722 143 735 139 746 140 760 136 V174Z" fill="#7f9b9d"/>
      <g fill="#e7dfbd" stroke="#4d6870" stroke-width=".85"><path d="M38 150l1.6-17h3.4l2.1 17z"/><path d="M39 133v-4.1h4.5v4.1z"/><path d="M36.9 150h9v2.4h-9z"/></g>
      <path d="M38.2 130l3-3.6 3.7 3.6z M39.2 139h4.7l.2 2.6h-5.2z" fill="#ac604b"/>
      <path d="M41.5 126v-2.2 M37.6 133.4h7.6 M41 146v3 M48 150h9l4 3H47z" fill="none" stroke="#496675" stroke-width=".9"/>
      <path d="M0 171 Q127 167 242 171 T473 171 T760 169 V284H0Z" fill="#b0c8bb"/>
      <path d="M0 171 Q118 168 241 171 T473 171 T760 169" stroke="#e7e5c8" stroke-width="1.6" fill="none"/>
      <path d="${seaLines()}" fill="none" stroke="#6f9295" stroke-width=".8"/>
      ${makeSwell(backWater, '#78a1a0', '#e2e1bc', '#afc3af', 10)}
      <g fill="#f3e5c2" stroke="#375b6a" stroke-width=".7"><path d="M682 177l.3-14-6.5 13.3z"/><path d="M684 176.8l-.7-9.1 4.7 9.1z"/><path d="M673.5 178h15.8l-2 1.7h-11.5z" fill="#496678"/></g>
    </g>`;
  }

  function paperGrain() {
    const random = randomSource(9322);
    let cuts = '';
    for (let i = 0; i < 196; i++) {
      const x = (random() * 83).toFixed(1);
      const y = (random() * 79).toFixed(1);
      const w = (.35 + random() ** 2 * 1.5).toFixed(1);
      cuts += `M${x} ${y}l${w} -.35 .4 .6 -${w} .2z`;
    }
    return cuts;
  }

  function definitions() {
    return `<defs>
      <path id="wl-body" d="${body}"/><clipPath id="wl-whale"><use href="#wl-body"/></clipPath>
      <path id="wl-ventral" d="${throat}"/><clipPath id="wl-throat"><use href="#wl-ventral"/></clipPath>
      <clipPath id="wl-water"><path d="M0 150h760v117H0z"/></clipPath>
      <pattern id="wl-grain" patternUnits="userSpaceOnUse" width="83" height="79"><path d="${paperGrain()}" fill="#29464b"/></pattern>
      <pattern id="wl-dots" width="11" height="11" patternUnits="userSpaceOnUse"><circle cx="2" cy="3" r=".63" fill="#738b83"/></pattern>
      <pattern id="wl-wood" width="6" height="7" patternUnits="userSpaceOnUse"><path d="m-1 2 3-3m-3 9 8-8m-2 9 3-3" stroke="#547774" stroke-width=".72"/></pattern>
      <pattern id="wl-brass" width="3.5" height="5" patternUnits="userSpaceOnUse"><path d="m0 1 1.5-1m0 5 2-1.3" stroke="#d9c09b" stroke-width=".53"/></pattern>
      <linearGradient id="wl-sky" x2=".12" y2="1"><stop stop-color="#d9e2cc"/><stop offset=".74" stop-color="#e6e6cb"/><stop offset="1" stop-color="#efe7c9"/></linearGradient>
      <linearGradient id="wl-bed" x2="0" y2="1"><stop stop-color="#d9dfc9"/><stop offset="1" stop-color="#e9e6d2"/></linearGradient>
      <linearGradient id="wl-stem"><stop stop-color="#577b7b"/><stop offset=".32" stop-color="#e2d9b5"/><stop offset=".66" stop-color="#d0d2b4"/><stop offset="1" stop-color="#78958b"/></linearGradient>
      <linearGradient id="wl-copper" x2=".72" y2="1"><stop stop-color="#d78251"/><stop offset=".64" stop-color="#c76c44"/><stop offset="1" stop-color="#af573b"/></linearGradient>
      <g id="wl-screw"><circle r="3.8" fill="#b3bbaa" stroke="#617774" stroke-width=".9"/><path d="m-1.7 1.4 3.4-2.8" fill="none" stroke="#5c716e" stroke-width=".95"/></g>
    </defs>`;
  }

  function sky() {
    return `<rect width="760" height="270" fill="url(#wl-sky)"/>
      <g stroke="#edead4" fill="none" stroke-linecap="round">
        <path d="M-12 66q40-1 50-5q12-4 21-4q11 0 20 4q12-2 23 2q27 1 50 1m-151 6 128-1m-105 4h58 M118 37q12 0 21-3q7-4 13-2q8 4 27 3h16m-55 4h30 M402 61q29 0 39-4q13-5 22-1q9 3 20 2q11 4 35 3m-97 3h72" stroke-width="1.7"/>
        <path d="M25 63q19-2 28-5q7-2 12 0q11 4 23 3m51-26 15-3 10 2m276 25q14-5 23-2l12 2" stroke-width="3.5"/>
      </g>
      <circle cx="670" cy="59" r="32" fill="#cb7652"/><circle cx="670" cy="59" r="29.3" fill="none" stroke="#e29b6d" stroke-width=".7" stroke-dasharray="47 12 9 110" transform="rotate(-28 670 59)"/>
      <path d="M638 72q21 .5 34 0m-31 3h15m20-37h14" stroke="#e2a77b" stroke-width=".9" fill="none"/>
      <g fill="#54737a"><path d="M221 45q5-2 9 2q3-4 8-4q-4 2-7 6q-5-3-10-4z M245 39q3-1 6 1q2-3 6-3l-5 5q-3-2-7-3z M202 56q3-1 5 1q2-2 5-2l-4 4z"/></g>`;
  }

  function bed() {
    let ticks = '';
    for (let i = 0; i < 72; i++) {
      const y2 = i % 9 === 0 ? -78 : (i % 3 === 0 ? -75 : -73);
      ticks += `<path d="M0 -71V${y2}" transform="rotate(${5 * i})"/>`;
    }
    return `<rect y="266" width="760" height="204" fill="url(#wl-bed)"/>
      <rect y="270" width="760" height="200" fill="url(#wl-dots)" opacity=".33"/>
      <path d="M0 267H760v7H0z" fill="#91a89a"/><path d="M0 268H760v5H0z" fill="url(#wl-wood)"/>
      <path d="M0 267H760 M0 274H760" fill="none" stroke="#406365" stroke-width="1.15"/>
      <g fill="none" stroke="#a4b5a4" stroke-width=".8"><path d="M0 282H241m-152 2.6h88m361-2.6h222M0 459h229m294 0h237 M287 383h200"/>
        <path d="M387 279v181" stroke-dasharray="9 3 1 3"/>
        <circle cx="387" cy="383" r="69"/><circle cx="387" cy="383" r="73.4" stroke-dasharray="29 5 5 4" opacity=".68"/>
        <g transform="translate(387 383)" stroke="#849d92">${ticks}</g></g>
      <g stroke="#607d78" stroke-linejoin="round">
        <!-- A fixed cast bearing, sectioned to show its mounting and guide. -->
        <path d="M330 455l17-5 23-63q2-17 17-17t17 17l23 63 17 5v5H330z" fill="#aebbad" stroke-width="1.7"/>
        <path d="M335 454l15-3 23-62q2-12 13-14m17 15 23 63 13 1 M331 456h112" fill="none" stroke="#e4dfc4" stroke-width="1.15"/>
        <path d="M350 450l19-49-12 49z M405 399l18 51h-5z" fill="url(#wl-wood)" stroke-width=".8"/>
        <path d="M323 460h128v5H323z" fill="#879e93" stroke-width="1.3"/>
        <path d="M310 465h154m-137 3h117" fill="none" stroke-width=".9"/>
      </g>
      <g fill="#6c837b" stroke="#506d69" stroke-width=".7"><path d="M338 456v-4h6v4zm92 0v-4h6v4z"/></g>
      <g><use href="#wl-screw" x="13" y="282"/><use href="#wl-screw" x="747" y="282"/><use href="#wl-screw" x="13" y="458"/><use href="#wl-screw" x="747" y="458"/></g>`;
  }

  function wheel() {
    return `<g transform="translate(${axisX} ${axisY})"><g data-wheel>
      <path data-outline fill="url(#wl-copper)" stroke="#743f36" stroke-width="1.85" stroke-linejoin="round"/>
      <path data-bevel fill="none" stroke="#eba77a" stroke-width="1.1" transform="scale(.943)"/>
      <path data-face fill="url(#wl-brass)" opacity=".48" transform="scale(.929)"/>
      <circle r="24" fill="none" stroke="#9c523b" stroke-width=".85" stroke-dasharray="19 3 2 3"/>
      <path d="M0-15v-15m-3.2 4L0-30l3.2 4" fill="none" stroke="#f1c296" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/>
      <circle r="13.8" fill="#c38962" stroke="#764f43" stroke-width="1.7"/><circle r="11.2" fill="#e5c09a" stroke="#a66d4d"/>
      <circle r="7.4" fill="#45666a" stroke="#36535a" stroke-width="1.2"/><path d="M-5 .2a5.4 5.4 0 0 1 7-5.3" fill="none" stroke="#aab8a1" stroke-width="1.3"/>
      <path d="m-2.7 2.7 5.4-5.4" stroke="#213f49" stroke-width="2.2" stroke-linecap="round"/>
    </g></g>`;
  }

  function rod() {
    // The shoe extends 40 mm either side of the axis. Its underside is the
    // contact plane; its stroke is kept inside the nominal metal face.
    const half = 40 * scale;
    return `<g data-follower transform="translate(0 0)">
      <rect x="382" y="218" width="10" height="119" fill="url(#wl-stem)" stroke="#48686c" stroke-width="1.5"/>
      <path d="M385 223v107" stroke="#f6e7c4" stroke-width="1.15"/>
      <path d="M374 331l5-3 3-7h10l3 7 5 3z" fill="#a6b3a3" stroke="#526e6d" stroke-width="1.2" stroke-linejoin="round"/>
      <g transform="translate(${axisX} ${shoeBottom})"><path d="M${-half} 0v-6l3-3H${half - 3}l3 3v6z" fill="#345b61"/>
        <path d="M${-half + 2} -2v-4l2-1.5h${2 * half - 8}l2 1.5v4z" fill="#aab6a0"/>
        <path d="M${-half + 5} -6.4H${half - 5}" fill="none" stroke="#ece4c4" stroke-width="1.1"/>
      </g></g>`;
  }

  function guide() {
    return `<g stroke="#46676a" stroke-linejoin="round">
      <path d="M353 272h68v7h-15l-4 6h-30l-4-6h-15z" fill="#a6b6a5" stroke-width="1.5"/>
      <path d="M371 276h32v20l-4 4h-24l-4-4z" fill="#819e94" stroke-width="1.45"/>
      <path d="M375 278h24v17h-24z" fill="url(#wl-wood)" stroke="none"/>
      <path d="M369 274h36v5h-36z M369 294h36v5h-36z" fill="#c2c8ae" stroke-width="1.3"/>
      <path d="M372 276h29m-29 20.1h29" fill="none" stroke="#eeE4c3" stroke-width=".85"/>
      <use href="#wl-screw" x="360" y="275" transform="translate(72 55) scale(.8)"/><use href="#wl-screw" x="414" y="275" transform="translate(82.8 55) scale(.8)"/>
    </g>`;
  }

  function annotations() {
    return `<g class="stage-annotations" font-family="system-ui, sans-serif" fill="#4c6969" font-size="11" letter-spacing="1.4">
      <path d="M217 385h47l37 22h53" stroke="#7d9086" stroke-width=".85" fill="none"/><circle cx="354" cy="407" r="2" fill="#83968c"/>
      <text x="211" y="389" text-anchor="end">凸轮片</text>
      <path d="M410 287h42l13 17h48" stroke="#7d9086" stroke-width=".85" fill="none"/><circle cx="410" cy="287" r="2" fill="#83968c"/>
      <text x="520" y="308">导向套</text>
    </g>`;
  }

  function mount(container) {
    const prefix = `whale-plate-${++serial}-`;
    const art = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 470" width="760" height="470" aria-hidden="true" style="width:100%;height:auto;display:block">
      ${definitions()}${sky()}${shore()}${bed()}${wheel()}${rod()}
      <g data-whale>${whale()}</g>
      <g clip-path="url(#wl-water)">${makeSwell(foreWater, '#486f76', '#e1dfbc', '#9db7ab', 16)}
        <g fill="none" stroke="#dfdfbd" stroke-width="1.4" stroke-linecap="round"><path d="M35 233q17-10 34-8m-14 5 13-3m141-.5q10-4 20-3m169 5 10-1m151 0q10-5 21-5m149-1q10-6 20-7"/></g>
        <g fill="#e0dfbd"><ellipse cx="67" cy="223" rx="2.3" ry=".8"/><ellipse cx="202" cy="225" rx="2" ry=".7"/><ellipse cx="572" cy="221" rx="2" ry=".8"/><ellipse cx="566" cy="223" rx="1.4" ry=".65"/></g>
      </g>${guide()}${annotations()}
      <rect width="760" height="470" fill="url(#wl-grain)" opacity=".115" pointer-events="none"/>
    </svg>`;
    container.innerHTML = art.replaceAll('wl-', prefix);
    const movingCam = container.querySelector('[data-wheel]');
    const movingRod = container.querySelector('[data-follower]');
    const movingWhale = container.querySelector('[data-whale]');
    const faces = container.querySelectorAll('[data-outline], [data-bevel], [data-face]');
    function setProfile(solution) {
      const path = solution.points.map(({ x, y }, index) =>
        `${index ? 'L' : 'M'}${x * scale} ${y * scale}`).join(' ') + 'Z';
      for (const face of faces) face.setAttribute('d', path);
    }
    function pose(degrees, actualLift) {
      const translation = `translate(0 ${-actualLift * scale})`;
      movingCam.setAttribute('transform', `rotate(${degrees})`);
      movingRod.setAttribute('transform', translation);
      movingWhale.setAttribute('transform', translation);
    }
    return { setProfile, pose };
  }

  globalThis.WhaleStage = { mount };
})();

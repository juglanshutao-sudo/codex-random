(function () {
  'use strict';

  const paperWidth = 600;
  const paperHeight = 760;
  const imageBox = { x: 24, y: 35, width: 552, height: 598 };
  const inkScale = imageBox.width / 600;
  const titles = {
    koi: ['锦鲤洄游', 'Koi in Current'],
    ridge: ['月下山脊', 'Lunar Ridge'],
    ginkgo: ['银杏标本', 'Ginkgo Study']
  };
  const stock = '#f6eedc';
  const letterpressInk = '#333729';
  const serif = '"Noto Serif CJK SC", "Songti SC", "STSong", "SimSun", serif';
  const mono = '"IBM Plex Mono", "Courier New", monospace';
  const tileSize = 256;
  let lastGeometry = null;
  let textureSet = null;

  function surface(width, height) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    return canvas;
  }

  function randomStream(seed) {
    let bits = seed >>> 0;
    return () => {
      bits = (Math.imul(bits, 1664525) + 1013904223) >>> 0;
      return bits / 4294967296;
    };
  }

  // Each tile is sampled at twice the logical print resolution. The same
  // fibers and stencil openings therefore appear on the proof and its export.
  function makeTexture(seed, plate) {
    const canvas = surface(tileSize, tileSize);
    const ctx = canvas.getContext('2d');
    const pixels = ctx.createImageData(tileSize, tileSize);
    const random = randomStream(seed * 7877 + (plate + 2) * 64601);
    const isStock = plate < 0;
    for (let i = 0; i < pixels.data.length; i += 4) {
      const tone = random();
      if (isStock) {
        const light = tone > 0.53;
        pixels.data[i] = light ? 255 : 94;
        pixels.data[i + 1] = light ? 253 : 73;
        pixels.data[i + 2] = light ? 242 : 49;
        pixels.data[i + 3] = Math.floor(random() * (light ? 75 : 33));
      } else {
        // Small variations in ink coverage, interrupted by occasional pinholes.
        pixels.data[i + 3] = tone < 0.06 ? 80 + random() * 110 : random() * 47;
      }
    }
    ctx.putImageData(pixels, 0, 0);
    if (isStock) {
      ctx.lineWidth = 0.8;
      ctx.strokeStyle = 'rgba(98, 75, 42, 0.16)';
      for (let i = 0; i < 90; i++) {
        const x = random() * tileSize;
        const y = random() * tileSize;
        const length = 1 + random() * 3.4;
        const angle = random() * Math.PI;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + Math.cos(angle) * length, y + Math.sin(angle) * length);
        ctx.stroke();
      }
    } else {
      // A sparse, repeating screen underneath the irregular stencil texture.
      // Different lattice shears keep overlapping plates from sharing dots.
      ctx.fillStyle = 'rgba(0,0,0,0.17)';
      for (let y = 0; y < tileSize; y += 8) {
        const shift = ((y / 8) * [3, -1, 1][plate]) % 8;
        for (let x = -8; x < tileSize + 8; x += 8) {
          ctx.beginPath();
          ctx.arc(x + shift + 2, y + 1, 0.7, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }
    return canvas;
  }

  function textures(seed) {
    if (!textureSet || textureSet.seed !== seed) {
      textureSet = { seed, stock: makeTexture(seed, -1), plates: [0, 1, 2].map(i => makeTexture(seed, i)) };
    }
    return textureSet;
  }

  function applyTexture(ctx, tile, opacity, width, height) {
    ctx.save();
    ctx.scale(0.5, 0.5);
    ctx.globalAlpha = opacity;
    ctx.fillStyle = ctx.createPattern(tile, 'repeat');
    ctx.fillRect(0, 0, width * 2, height * 2);
    ctx.restore();
  }

  function drawGeometry(ctx, artwork, index, seed, scale) {
    ctx.save();
    ctx.scale(scale, scale);
    artwork(ctx, index, seed);
    ctx.restore();
  }

  function drawImage(ctx, state, scale, grain, separation = null) {
    const artwork = state.motif === 'koi' ? window.KoiArtwork : window.OtherArtworks?.[state.motif];
    if (typeof artwork !== 'function') throw new Error('Missing print plates for ' + state.motif);
    const size = Math.round(imageBox.width * scale);
    const plateScale = size / 600;
    const height = Math.round(650 * plateScale);
    const cacheable = size <= 1200;
    const cacheKey = [state.motif, state.seed, size].join('/');
    if (cacheable && lastGeometry?.key !== cacheKey) lastGeometry = { key: cacheKey, plates: [] };
    const stencil = surface(size, height);
    const plate = stencil.getContext('2d');
    ctx.save();
    ctx.beginPath();
    ctx.rect(imageBox.x, imageBox.y, imageBox.width, imageBox.height);
    ctx.clip();
    ctx.globalCompositeOperation = 'multiply';
    ctx.globalAlpha = separation === null ? 0.955 : 1;
    try {
      state.inks.forEach((ink, i) => {
        if (separation === null ? !ink.visible : i !== separation) return;
        plate.setTransform(1, 0, 0, 1, 0, 0);
        plate.globalCompositeOperation = 'source-over';
        plate.clearRect(0, 0, size, height);
        if (cacheable) {
          if (!lastGeometry.plates[i]) {
            const mask = surface(size, height);
            drawGeometry(mask.getContext('2d'), artwork, i, state.seed, plateScale);
            lastGeometry.plates[i] = mask;
          }
          plate.drawImage(lastGeometry.plates[i], 0, 0);
        } else {
          // A large export reuses one stencil buffer for all three separations.
          drawGeometry(plate, artwork, i, state.seed, plateScale);
        }
        plate.globalCompositeOperation = 'source-in';
        plate.fillStyle = separation === null ? ink.color : '#000';
        plate.fillRect(0, 0, size, height);
        if (grain > 0) {
          plate.setTransform(plateScale, 0, 0, plateScale, 0, 0);
          plate.globalCompositeOperation = 'destination-out';
          applyTexture(plate, textures(state.seed).plates[i], grain, 600, 650);
        }
        ctx.drawImage(stencil, imageBox.x + ink.x * inkScale, imageBox.y + ink.y * inkScale,
          imageBox.width, imageBox.height);
      });
    } finally {
      ctx.restore();
      stencil.width = 1;
      stencil.height = 1;
    }
  }

  function tracked(ctx, text, x, y, spacing) {
    for (const char of text) {
      ctx.fillText(char, x, y);
      x += ctx.measureText(char).width + spacing;
    }
  }

  function registerMark(ctx, x, y) {
    ctx.beginPath();
    ctx.moveTo(x - 3.4, y);
    ctx.lineTo(x + 3.4, y);
    ctx.moveTo(x, y - 3.4);
    ctx.lineTo(x, y + 3.4);
    ctx.stroke();
  }

  function registration(ctx) {
    for (const x of [15, 585]) {
      for (const y of [imageBox.y, imageBox.y + imageBox.height]) registerMark(ctx, x, y);
    }
  }

  function plateDetails(ctx, state, index) {
    ctx.strokeStyle = '#000';
    ctx.lineWidth = 1.2;
    registration(ctx);
    ctx.fillStyle = '#000';
    ctx.font = 'bold 11px ' + mono;
    ctx.fillText('PLATE ' + String(index + 1).padStart(2, '0') + ' / 03', 24, 22);
    ctx.textAlign = 'right';
    ctx.fillText('INK ' + state.inks[index].color.toUpperCase(), 576, 22);
    ctx.textAlign = 'left';
    ctx.fillText(titles[state.motif][1].toUpperCase(), 24, 666);
    ctx.textAlign = 'right';
    ctx.fillText('EDITION ' + String(state.seed).padStart(4, '0'), 576, 666);
    ctx.textAlign = 'left';
  }

  function proofDetails(ctx, state) {
    ctx.fillStyle = letterpressInk;
    ctx.font = 'bold 8.5px ' + mono;
    tracked(ctx, 'OVERPRINT STUDIO', 25, 21, 1.35);
    const right = 575;
    state.inks.forEach((ink, i) => {
      ctx.beginPath();
      ctx.arc(right - (2 - i) * 10 - 2.5, 17.3, 2.65, 0, 2 * Math.PI);
      ctx.fillStyle = ink.color;
      ctx.strokeStyle = ink.visible ? ink.color : '#908b7a';
      ctx.lineWidth = 0.7;
      if (ink.visible) ctx.fill();
      else ctx.stroke();
    });
    ctx.strokeStyle = 'rgba(76, 76, 59, 0.57)';
    ctx.lineWidth = 0.65;
    registration(ctx);
    ctx.strokeStyle = '#797864';
    ctx.lineWidth = 0.85;
    ctx.beginPath();
    ctx.moveTo(25, 651.5);
    ctx.lineTo(575, 651.5);
    ctx.stroke();
    const [zh, en] = titles[state.motif];
    ctx.fillStyle = letterpressInk;
    ctx.font = '700 36px ' + serif;
    tracked(ctx, zh, 24, 701, 1.9);
    ctx.font = 'italic 17px Georgia, "Times New Roman", serif';
    ctx.fillText(en, 27, 728);
    ctx.font = 'bold 8px ' + mono;
    tracked(ctx, 'EDITION', 497, 685, 1.75);
    ctx.font = '20px Georgia, "Times New Roman", serif';
    ctx.fillText('Nº ' + String(state.seed).padStart(4, '0'), 496, 710);
  }

  function prepareSheet(canvas, width) {
    const outputWidth = Math.min(2400, Math.max(1, Math.round(Number(width) || paperWidth)));
    const outputHeight = Math.round(outputWidth * paperHeight / paperWidth);
    // Reset all context state even when a caller reuses its previous proof.
    canvas.width = outputWidth;
    canvas.height = outputHeight;
    const scale = outputWidth / paperWidth;
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    return { ctx, scale };
  }

  function normalizedGrain(state) {
    return Math.max(0, Math.min(1, Number(state.grain) / 100 || 0));
  }

  function render(canvas, state, width = paperWidth) {
    const { ctx, scale } = prepareSheet(canvas, width);
    const grain = normalizedGrain(state);
    ctx.fillStyle = stock;
    ctx.fillRect(0, 0, paperWidth, paperHeight);
    if (grain > 0) applyTexture(ctx, textures(state.seed).stock, grain, paperWidth, paperHeight);
    drawImage(ctx, state, scale, grain);
    proofDetails(ctx, state);
    return canvas;
  }

  function renderSeparation(canvas, state, index, width = 2400) {
    if (!Number.isInteger(index) || index < 0 || index > 2) throw new RangeError('Invalid plate index');
    const { ctx, scale } = prepareSheet(canvas, width);
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, paperWidth, paperHeight);
    drawImage(ctx, state, scale, normalizedGrain(state), index);
    plateDetails(ctx, state, index);
    return canvas;
  }

  window.PrintPress = { render, renderSeparation };
})();

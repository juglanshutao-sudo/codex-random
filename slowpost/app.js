/* All picture and audio processing stays in this browser. */
(() => {
  'use strict';

  function initialize() {
    const codec = window.SlowCodec;
    const postcards = window.SlowPostcards;
    const byId = id => document.getElementById(id);
    const picture = byId('picture');
    const trace = byId('trace');
    const seek = byId('seek');
    const play = byId('play');
    const playLabel = play.querySelector('[data-play-label]');
    const playIcon = play.querySelector('[data-play-icon]');
    const presets = [...document.querySelectorAll('[data-card]')];
    const names = [
      ['群山来信', 'Alpine Relay', 'SP–001'],
      ['潮汐灯塔', 'Tidal Watch', 'SP–002'],
      ['夜航天线', 'Night Array', 'SP–003']
    ];
    const presetImages = [];
    let mode = 'send';
    let sendCard;
    let receivedCard;
    let operation = 0;
    let cancelDecode;
    let working = '';
    let noticeTimer = 0;
    let context;
    let output;
    let source;
    let startTime = 0;
    let position = 0;
    let playRequest = 0;
    let frame = 0;

    function canvas(width, height) {
      const result = document.createElement('canvas');
      result.width = width;
      result.height = height;
      return result;
    }

    function currentCard() {
      return mode === 'send' ? sendCard : receivedCard;
    }

    function presetImage(index) {
      if (!presetImages[index]) {
        const art = canvas(800, 640);
        postcards.draw(art, index);
        presetImages[index] = art;
      }
      return presetImages[index];
    }

    function getSignal(card) {
      if (!card.signal) {
        const small = canvas(codec.width, codec.height);
        const ctx = small.getContext('2d', {willReadFrequently: true});
        ctx.imageSmoothingQuality = 'high';
        ctx.drawImage(card.image, 0, 0, small.width, small.height);
        const pixels = ctx.getImageData(0, 0, small.width, small.height).data;
        card.signal = {samples: codec.encode(pixels), rate: codec.sampleRate};
      }
      return card.signal;
    }

    function clock(seconds) {
      const whole = Math.max(0, Math.floor(seconds));
      return String(Math.floor(whole / 60)).padStart(2, '0') + ':' + String(whole % 60).padStart(2, '0');
    }

    function elapsed() {
      return source ? Math.min(duration(), context.currentTime - startTime) : position;
    }

    function duration() {
      const signal = currentCard()?.signal;
      return signal ? signal.samples.length / signal.rate : 0;
    }

    function announce(message = '', error = false) {
      const notice = byId('notice');
      clearTimeout(noticeTimer);
      notice.textContent = message;
      notice.hidden = !message;
      notice.dataset.kind = error ? 'error' : 'info';
      notice.classList.toggle('is-visible', Boolean(message));
      if (message && !error) noticeTimer = setTimeout(() => announce(), 5000);
    }

    function errorMessage(error, fallback) {
      return error && /[\u3400-\u9fff]/.test(error.message) ? error.message : fallback;
    }

    // Estimate the local carrier from consecutive positive-going zero crossings.
    // Each point samples a short window at its own position on the full timeline.
    function frequencies(signal) {
      if (signal.frequencies) return signal.frequencies;
      const {samples, rate} = signal;
      const bins = new Float32Array(400);
      const windowSize = Math.max(16, Math.round(rate * 0.012));
      for (let b = 0; b < bins.length; b++) {
        const middle = Math.round(b * (samples.length - 1) / (bins.length - 1));
        const from = Math.max(1, Math.min(samples.length - windowSize, middle - (windowSize >> 1)));
        const to = Math.min(samples.length, from + windowSize);
        let first = 0, last = 0, crossings = 0, peak = 0;
        for (let i = from; i < to; i++) {
          const previous = samples[i - 1], next = samples[i];
          peak = Math.max(peak, Math.abs(next));
          if (previous <= 0 && next > 0) {
            const point = i - next / (next - previous);
            if (!crossings) first = point;
            last = point;
            crossings++;
          }
        }
        bins[b] = crossings > 1 && peak > 0.0001 ? (crossings - 1) * rate / (last - first) : 0;
      }
      signal.frequencies = bins;
      return bins;
    }

    function buildPlot() {
      const box = trace.getBoundingClientRect();
      if (!box.width || !box.height) return;
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.round(box.width * ratio), h = Math.round(box.height * ratio);
      trace.width = w;
      trace.height = h;
      const ctx = trace.getContext('2d');
      const ink = getComputedStyle(trace).color;
      ctx.strokeStyle = ink;
      ctx.lineWidth = ratio * 0.65;
      ctx.globalAlpha = 0.18;
      ctx.beginPath();
      for (const level of [0.18, 0.5, 0.82]) {
        ctx.moveTo(0, h * level);
        ctx.lineTo(w, h * level);
      }
      for (let x = 0; x <= w; x += 20 * ratio) {
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
      }
      ctx.stroke();
      const signal = currentCard()?.signal;
      if (signal) {
        const values = frequencies(signal);
        ctx.beginPath();
        for (let i = 0; i < values.length; i++) {
          const x = i / (values.length - 1) * w;
          const normalized = Math.max(0, Math.min(1, (values[i] - 1050) / 1350));
          const y = h * (0.91 - 0.82 * normalized);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.globalAlpha = 0.96;
        ctx.lineWidth = ratio * 1.25;
        ctx.stroke();
        ctx.lineTo(w, h);
        ctx.lineTo(0, h);
        ctx.closePath();
        ctx.fillStyle = ink;
        ctx.globalAlpha = 0.1;
        ctx.fill();
      }
    }

    function renderTime() {
      const time = elapsed(), length = duration();
      const fraction = length ? Math.min(1, time / length) : 0;
      byId('clock').textContent = clock(time);
      byId('duration').textContent = clock(length);
      seek.value = Math.round(1000 * fraction);
      seek.setAttribute('aria-valuetext', clock(time) + ' / ' + clock(length));
      seek.style.setProperty('--progress', (fraction * 100) + '%');
      const signal = currentCard()?.signal;
      const firstLine = signal?.firstLineTime ?? codec.headerDuration;
      const lineDuration = signal?.lineDuration ?? codec.lineDuration;
      const rows = Math.max(0, Math.min(codec.height, (time - firstLine) / lineDuration));
      const complete = length > 0 && time >= length;
      const count = complete ? codec.height : Math.floor(rows);
      byId('line-count').textContent = String(count).padStart(3, '0') + ' / ' + codec.height;
      const scanning = Boolean(signal && (source || time > 0) && !complete && rows < codec.height);
      const percent = rows * 100 / codec.height;
      const line = byId('scanline'), mask = byId('scan');
      line.hidden = !scanning;
      mask.hidden = !(scanning && mode === 'receive');
      line.style.top = percent + '%';
      mask.style.top = percent + '%';
      mask.style.height = (100 - percent) + '%';
    }

    function renderControls() {
      const send = mode === 'send', card = currentCard();
      const available = Boolean(card && !working);
      play.disabled = !available;
      seek.disabled = !available;
      byId('export-audio').hidden = !send;
      byId('export-image').hidden = send;
      byId('export-audio').disabled = !available || !send;
      byId('export-image').disabled = !receivedCard || send;
      const paused = !source && position > 0 && position < duration();
      const action = send ? '试听' : '扫描';
      const ready = send ? '试听信号' : '回放扫描';
      const label = source ? '暂停' + action : paused ? '继续' + action : ready;
      playLabel.textContent = label;
      play.setAttribute('aria-label', label);
      playIcon.setAttribute('href', source ? '#icon-pause' : '#icon-play');
      const complete = duration() > 0 && position >= duration();
      byId('status').textContent = working || (
        source ? '正在' + action : paused ? '已暂停' : complete ? action + '完成' :
        send ? '待发信' : card ? '已解码' : '等待信号'
      );
      renderTime();
    }

    function renderDesk() {
      const send = mode === 'send';
      document.body.dataset.mode = mode;
      for (const [id, selected] of [['nav-send', send], ['nav-receive', !send]]) {
        byId(id).classList.toggle('is-active', selected);
        byId(id).setAttribute('aria-pressed', String(selected));
      }
      byId('page-title').textContent = send ? '发信工作台' : '收信工作台';
      byId('page-english').textContent = send ? 'Transmission desk' : 'Receiving desk';
      byId('page-desc').textContent = send ? '把一张明信片编码成声音，寄给另一双耳朵。' : '打开一段慢扫描声音，把远方的明信片还原成图像。';
      byId('send-controls').hidden = !send;
      byId('receive-controls').hidden = send;
      const card = currentCard();
      byId('picture-empty').hidden = Boolean(card);
      if (card) {
        picture.width = card.image.width;
        picture.height = card.image.height;
        picture.getContext('2d').drawImage(card.image, 0, 0);
      } else {
        picture.getContext('2d').clearRect(0, 0, picture.width, picture.height);
      }
      picture.setAttribute('aria-label', card ? card.title : '等待读取明信片');
      byId('card-cn').textContent = card?.title || '等待来信';
      byId('card-en').textContent = card?.english || 'Awaiting transmission';
      byId('card-id').textContent = card?.id || 'RX–000';
      const meta = byId('receive-meta');
      if (meta) meta.textContent = receivedCard?.fileName || '尚未载入音频';
      presets.forEach(button => {
        const selected = Number(button.dataset.card) === sendCard.index;
        button.classList.toggle('is-selected', selected);
        button.setAttribute('aria-pressed', String(selected));
      });
      buildPlot();
      renderControls();
    }

    function halt(reset) {
      const time = reset ? 0 : elapsed();
      playRequest++;
      cancelAnimationFrame(frame);
      if (source) {
        source.onended = null;
        source.stop();
        source.disconnect();
        source = null;
      }
      position = time;
    }

    function begin(label = '') {
      if (cancelDecode) cancelDecode();
      halt(true);
      announce();
      working = label;
      operation++;
      return operation;
    }

    function selectPreset(index) {
      begin();
      const [title, english, id] = names[index];
      sendCard = {
        title, english, id, index,
        image: presetImage(index), filename: id.replace('–', '-') + '-' + english.replace(/ /g, '-')
      };
      getSignal(sendCard);
      renderDesk();
    }

    function changeMode(next) {
      if (mode === next) return;
      begin();
      mode = next;
      renderDesk();
    }

    function animate() {
      renderTime();
      if (source) frame = requestAnimationFrame(animate);
    }

    function startAudio(signal) {
      if (!signal.buffer) {
        const buffer = context.createBuffer(1, signal.samples.length, signal.rate);
        buffer.copyToChannel(signal.samples, 0);
        signal.buffer = buffer;
      }
      const next = context.createBufferSource();
      next.buffer = signal.buffer;
      next.connect(output);
      next.onended = () => {
        if (source !== next) return;
        next.disconnect();
        source = null;
        position = duration();
        cancelAnimationFrame(frame);
        renderControls();
      };
      next.start(0, position);
      startTime = context.currentTime - position;
      source = next;
      renderControls();
      frame = requestAnimationFrame(animate);
    }

    async function togglePlay() {
      if (working || !currentCard()) return;
      if (source) {
        halt(false);
        renderControls();
        return;
      }
      const request = ++playRequest;
      try {
        if (!context) {
          const Audio = window.AudioContext || window.webkitAudioContext;
          if (!Audio) throw new Error('此浏览器不支持音频试听，可使用新版浏览器或音频播放器。');
          context = new Audio();
          output = context.createGain();
          output.gain.value = 0.16;
          output.connect(context.destination);
        }
        await context.resume();
        if (request !== playRequest) return;
        if (position >= duration()) position = 0;
        startAudio(getSignal(currentCard()));
      } catch (error) {
        if (request !== playRequest) return;
        halt(false);
        renderControls();
        announce(errorMessage(error, '无法启动音频。请检查浏览器的声音权限，再次点击试听。'), true);
      }
    }

    function seekTo() {
      if (working || !currentCard()) return;
      const wasPlaying = Boolean(source);
      const target = duration() * Number(seek.value) / 1000;
      halt(true);
      position = target;
      if (wasPlaying && position < duration()) {
        try {
          startAudio(getSignal(currentCard()));
        } catch (error) {
          announce(errorMessage(error, '音频跳转失败，请再次点击试听。'), true);
        }
      }
      renderControls();
    }

    function download(blob, filename) {
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    }

    function exportWav() {
      if (mode !== 'send' || working) return;
      try {
        const {samples, rate} = getSignal(sendCard);
        download(new Blob([codec.wav(samples, rate)], {type: 'audio/wav'}), sendCard.filename + '.wav');
        announce('WAV 文件已准备下载。');
      } catch (error) {
        announce(errorMessage(error, '未能生成 WAV，请重新选择图像。'), true);
      }
    }

    function exportPng() {
      if (mode !== 'receive' || !receivedCard) return;
      const card = receivedCard, ticket = operation;
      card.image.toBlob(blob => {
        if (ticket !== operation) return;
        if (!blob) {
          announce('未能生成 PNG，请重新载入音频。', true);
          return;
        }
        download(blob, card.filename + '.png');
        announce('完整的 320 × 256 PNG 明信片已准备下载。');
      }, 'image/png');
    }

    function fileStem(name) {
      return name.replace(/\.[^.]*$/, '').trim() || '本地明信片';
    }

    async function importImage(file) {
      const ticket = begin('正在读取图像');
      renderControls();
      let url;
      try {
        if (file.size > 16 * 1024 * 1024) throw new Error('图像超过 16 MiB，请选择较小的 JPG、PNG 或 WebP。');
        const header = new Uint8Array(await file.slice(0, 12).arrayBuffer());
        const signature = String.fromCharCode(...header);
        const isJpeg = header[0] === 255 && header[1] === 216 && header[2] === 255;
        const isPng = signature.startsWith('\x89PNG\r\n\x1a\n');
        const isWebp = signature.startsWith('RIFF') && signature.slice(8) === 'WEBP';
        if (!isJpeg && !isPng && !isWebp) throw new Error('请选择 JPG、PNG 或 WebP 图像。');
        if (ticket !== operation) return;
        url = URL.createObjectURL(file);
        const img = new Image();
        img.src = url;
        await img.decode();
        if (ticket !== operation) return;
        const image = canvas(800, 640);
        const ctx = image.getContext('2d');
        ctx.fillStyle = '#f7f3e6';
        ctx.fillRect(0, 0, image.width, image.height);
        ctx.imageSmoothingQuality = 'high';
        const scale = Math.max(image.width / img.naturalWidth, image.height / img.naturalHeight);
        const width = img.naturalWidth * scale, height = img.naturalHeight * scale;
        ctx.drawImage(img, (image.width - width) / 2, (image.height - height) / 2, width, height);
        const title = fileStem(file.name);
        const card = {image, title, english: 'Local postcard', id: 'SP–LOC', filename: title};
        getSignal(card);
        sendCard = card;
        announce('已载入图像，按 5:4 居中裁切。');
      } catch (error) {
        if (ticket === operation) announce(errorMessage(error, '图像读取失败，请换一张图像。'), true);
      } finally {
        if (url) URL.revokeObjectURL(url);
        if (ticket === operation) {
          working = '';
          renderDesk();
        }
      }
    }

    // Used both in the worker and when a browser blocks Blob workers.
    function decodePacket(input, implementation) {
      const {samples, rate} = implementation.readWav(input);
      const pixels = implementation.decode(samples, rate);
      return {samples, rate, pixels, firstLineTime: pixels.firstLineTime, lineDuration: pixels.measuredLineDuration};
    }

    function replyToDecode(event) {
      try {
        const packet = decodePacket(event.data, self.SlowCodec);
        self.postMessage(packet, [packet.samples.buffer, packet.pixels.buffer]);
      } catch (error) {
        self.postMessage({error: error.message});
      }
    }

    function decodeAudio(input) {
      if (!window.Worker) return decodePacket(input, codec);
      let url, worker;
      try {
        const program = '(' + codec.install.toString() + ')(globalThis);\n' +
          decodePacket.toString() + '\nself.onmessage = ' + replyToDecode.toString() + ';\nself.postMessage(null);';
        url = URL.createObjectURL(new Blob([program], {type: 'text/javascript'}));
        worker = new Worker(url);
      } catch {
        if (url) URL.revokeObjectURL(url);
        return decodePacket(input, codec);
      }
      return new Promise((resolve, reject) => {
        function dispose() {
          cancelDecode = null;
          worker.onmessage = worker.onerror = worker.onmessageerror = null;
          worker.terminate();
          URL.revokeObjectURL(url);
        }
        cancelDecode = () => { dispose(); resolve(null); };
        function workerFailed() {
          dispose();
          try {
            if (!input.byteLength) throw new Error('解码器中断，请重新载入音频。');
            resolve(decodePacket(input, codec));
          } catch (error) {
            reject(error);
          }
        }
        worker.onerror = event => { event.preventDefault(); workerFailed(); };
        worker.onmessageerror = workerFailed;
        worker.onmessage = ({data}) => {
          if (data === null) {
            // Wait until startup succeeds before transferring ownership of the WAV.
            try { worker.postMessage(input, [input]); }
            catch { workerFailed(); }
            return;
          }
          dispose();
          if (data.error) reject(new Error(data.error));
          else resolve(data);
        };
      });
    }

    async function receive(file) {
      const ticket = begin(file ? '正在读取 WAV' : '正在试收');
      renderControls();
      try {
        let input;
        if (file) {
          if (file.size > 64 * 1024 * 1024) throw new Error('音频超过 64 MiB，请选择较小的 WAV 文件。');
          input = await file.arrayBuffer();
        } else {
          // Let the status paint before encoding the postcard for the receiver.
          await new Promise(resolve => setTimeout(resolve, 16));
          if (ticket !== operation) return;
          const {samples, rate} = getSignal(sendCard);
          input = codec.wav(samples, rate).buffer;
        }
        if (ticket !== operation) return;
        working = '正在解码';
        renderControls();
        const packet = await decodeAudio(input);
        if (ticket !== operation || !packet) return;
        const {samples, rate, pixels, firstLineTime, lineDuration} = packet;
        const image = canvas(codec.width, codec.height);
        image.getContext('2d').putImageData(new ImageData(pixels, codec.width, codec.height), 0, 0);
        const title = file ? fileStem(file.name) : sendCard.title;
        receivedCard = {
          image, title, english: file ? 'Received postcard' : sendCard.english,
          id: file ? 'RX–001' : sendCard.id,
          filename: (file ? title : sendCard.filename) + '-RX',
          fileName: file ? file.name : sendCard.title + ' · 本机试收',
          signal: {samples, rate, firstLineTime, lineDuration}
        };
        announce('已从音频还原 256 行图像。');
      } catch (error) {
        if (ticket === operation) announce(errorMessage(error, '无法读取信号，请选择完整的 Martin M1 WAV 文件。'), true);
      } finally {
        if (ticket === operation) {
          working = '';
          renderDesk();
        }
      }
    }

    function connectFileInput(buttonId, inputId, load) {
      const input = byId(inputId);
      byId(buttonId).addEventListener('click', () => input.click());
      input.addEventListener('change', () => {
        const file = input.files[0];
        input.value = '';
        if (file) load(file);
      });
    }

    byId('nav-send').addEventListener('click', () => changeMode('send'));
    byId('nav-receive').addEventListener('click', () => changeMode('receive'));
    presets.forEach(button => {
      const index = Number(button.dataset.card);
      const thumb = button.querySelector('canvas');
      const ctx = thumb.getContext('2d');
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(presetImage(index), 0, 0, thumb.width, thumb.height);
      button.addEventListener('click', () => selectPreset(index));
    });
    connectFileInput('choose-image', 'image-file', importImage);
    connectFileInput('choose-wav', 'wav-file', receive);
    byId('demo-receive').addEventListener('click', () => receive(null));
    byId('export-audio').addEventListener('click', exportWav);
    byId('export-image').addEventListener('click', exportPng);
    play.addEventListener('click', togglePlay);
    seek.addEventListener('input', seekTo);
    const guide = byId('guide');
    byId('guide-open').addEventListener('click', () => guide.showModal());
    byId('guide-close').addEventListener('click', () => guide.close());
    guide.addEventListener('click', event => {
      if (event.target !== guide) return;
      const box = guide.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) guide.close();
    });
    const mobile = window.matchMedia('(max-width: 760px)');
    const tracePanel = byId('trace-panel');
    const sendControls = byId('send-controls');
    const receiveControls = byId('receive-controls');
    function arrangeConsole() {
      const compact = mobile.matches;
      const focused = document.activeElement;
      const slot = byId(compact ? 'mobile-trace-slot' : 'desktop-trace-slot');
      if (tracePanel.parentElement !== slot) slot.appendChild(tracePanel);
      // The selected print can be played straight after its preview on a phone.
      // Move the controls in the DOM so keyboard and visual order agree.
      const consolePanel = sendControls.parentElement;
      if (compact && consolePanel.lastElementChild !== sendControls) {
        consolePanel.appendChild(sendControls);
      } else if (!compact && sendControls.nextElementSibling !== receiveControls) {
        consolePanel.insertBefore(sendControls, receiveControls);
      }
      if (focused && focused !== document.activeElement && focused.isConnected) {
        focused.focus({preventScroll: true});
      }
    }
    arrangeConsole();
    if (mobile.addEventListener) mobile.addEventListener('change', arrangeConsole);
    else mobile.addListener(arrangeConsole);
    if ('ResizeObserver' in window) new ResizeObserver(buildPlot).observe(trace);
    else window.addEventListener('resize', buildPlot);
    window.addEventListener('pagehide', () => {
      begin();
      renderControls();
    });
    selectPreset(0);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, {once: true});
  else initialize();
})();

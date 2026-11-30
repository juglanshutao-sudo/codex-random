/* Local MIDI-to-paper preview. The studio only receives a score on confirmation. */
(() => {
  'use strict';

  // Create a complete two-part SMF rather than a prearranged example: the sample
  // and user files go through the same parser, transposition and quantization.
  function exampleMidi() {
    const text = value => Array.from(new TextEncoder().encode(value));
    const size = value => [value >>> 24, value >>> 16 & 255, value >>> 8 & 255, value & 255];
    function variable(value) {
      const result = [value & 127];
      for (value >>>= 7; value; value >>>= 7) result.unshift(128 | (value & 127));
      return result;
    }
    function track(name, events) {
      const title = text(name);
      const data = [0, 255, 3, ...variable(title.length), ...title];
      let tick = 0;
      for (const [at, bytes] of events.sort((a, b) => a[0] - b[0])) {
        data.push(...variable(at - tick), ...bytes);
        tick = at;
      }
      data.push(...variable(2880 - tick), 255, 47, 0);
      return [...text('MTrk'), ...size(data.length), ...data];
    }
    function part(name, channel, pitches, spacing) {
      const events = [];
      pitches.forEach((pitch, i) => {
        if (!pitch) return;
        const start = i * spacing;
        events.push([start, [144 | channel, pitch, 82]], [start + spacing - 15, [128 | channel, pitch, 0]]);
      });
      return track(name, events);
    }
    const melody = [61, 65, 68, 72, 71, 0, 66, 68, 73, 77, 75, 70, 68, 66, 65, 0,
      61, 65, 68, 74, 73, 80, 85, 0, 83, 80, 78, 77, 75, 73, 68, 0,
      66, 70, 73, 77, 78, 76, 73, 70, 68, 66, 65, 63, 61, 0, 0, 0];
    const bass = [49, 0, 56, 0, 54, 0, 56, 0, 49, 0, 53, 0, 54, 0, 56, 0, 54, 0, 58, 0, 56, 0, 49, 0];
    return new Uint8Array([...text('MThd'), 0, 0, 0, 6, 0, 1, 0, 3, 0, 120,
      ...track('速度', [[0, [255, 81, 3, 9, 137, 104]], [1920, [255, 81, 3, 10, 46, 66]]]),
      ...part('主旋律', 0, melody, 60), ...part('低音', 1, bass, 120)]);
  }

  function createPanel() {
    const dialog = document.createElement('dialog');
    dialog.id = 'midi-dialog';
    dialog.setAttribute('aria-labelledby', 'midi-heading');
    // Fixed interface markup only. Filenames, track names and results use textContent.
    dialog.innerHTML = `
      <header class="dialog-head"><div><span class="section-tag" lang="en">MIDI ARRANGER</span><h2 id="midi-heading">MIDI 转纸带</h2></div>
        <button type="button" class="icon-button" data-midi-close aria-label="关闭"><svg class="icon" aria-hidden="true"><use href="#i-close"/></svg></button></header>
      <section class="midi-input">
        <div class="midi-drop" id="midi-drop">
          <div class="midi-source-copy"><strong id="midi-file-report">选一份 MIDI，排成十五音纸带</strong><p id="midi-source-detail">文件也可拖到这里 · .mid / .midi</p></div>
          <div class="midi-source-actions"><button class="mini-action" id="midi-choose" type="button">选择 MIDI</button>
            <button id="midi-demo" type="button" class="quiet-button">试用示例曲</button></div>
        </div>
        <input type="file" accept=".midi,.mid,audio/midi,audio/x-midi" id="midi-file" hidden>
        <p id="midi-error" role="alert" hidden></p>
      </section>
      <section class="midi-result" id="midi-result" hidden>
        <div class="midi-settings">
          <label>音轨<select id="midi-track"></select></label>
          <label>移调<select id="midi-transpose"></select></label>
          <label>起始小节<input id="midi-start" type="number" min="1" step="1" inputmode="numeric" value="1"></label>
        </div>
        <figure class="midi-proof"><figcaption><b>纸带预览</b><span id="midi-window"></span></figcaption>
          <svg id="midi-preview" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 111" role="img" aria-label="转换后的纸带音孔分布"></svg></figure>
        <dl class="midi-stats">
          <div><dt>原音</dt><dd id="midi-total"></dd></div>
          <div><dt>音孔</dt><dd id="midi-output"></dd></div>
          <div><dt>移调半音</dt><dd id="midi-semitones"></dd></div>
          <div><dt>折八度</dt><dd id="midi-folded"></dd></div>
          <div><dt>吸附音</dt><dd id="midi-snapped"></dd></div>
          <div><dt>合并音</dt><dd id="midi-merged"></dd></div>
        </dl>
        <p id="midi-timing"></p>
        <div class="midi-footer"><button id="midi-listen" class="mini-action" type="button" aria-pressed="false"><svg class="icon" aria-hidden="true"><use href="#i-play"/></svg><span>试听改编</span></button><button class="mini-action" type="button" data-midi-close>取消</button>
          <button id="midi-apply" type="button" class="dark-button">加入曲目架</button></div>
      </section>
      <p id="midi-intro" class="midi-note">自动选调，将音符对齐八分音格。可预览折入音域、吸附到自然音和合并重叠孔位的数量。</p>`;
    document.body.append(dialog);
    const byId = id => dialog.querySelector('#midi-' + id);
    const picker = byId('file');
    const select = byId('track');
    const shift = byId('transpose');
    const start = byId('start');
    let parsed = null;
    let title = '';
    let arranged = null;
    let onImport = null;
    let request = 0;
    let dragDepth = 0;
    let listenStep = 0;
    const listen = byId('listen');
    const proofPlayer = window.PunchMusic.createPlayer({
      onStep(step) {
        listenStep = step;
        const marker = byId('cursor');
        if (!marker || !arranged) return;
        marker.setAttribute('visibility','visible');
        marker.setAttribute('transform','translate(' + (29 + (step + .5) * 501 / arranged.score.steps) + ')');
      },
      onEnd() { stopListening(); },
      onError() {
        stopListening();
        message('无法播放声音，可检查浏览器音频权限后重试。');
      }
    });
    function listenLabel() {
      const playing = proofPlayer.isPlaying();
      listen.setAttribute('aria-pressed', String(playing));
      listen.querySelector('span').textContent = playing ? '暂停试听' : '试听改编';
      listen.querySelector('use').setAttribute('href', playing ? '#i-pause' : '#i-play');
    }
    function stopListening() {
      proofPlayer.pause();
      listenStep = 0;
      byId('cursor')?.setAttribute('visibility','hidden');
      listenLabel();
    }
    listen.onclick = async () => {
      if (!arranged?.stats.output) return;
      if (proofPlayer.isPlaying()) {
        proofPlayer.pause();
        listenLabel();
        return;
      }
      const pending = proofPlayer.play(arranged.score,listenStep,false);
      listenLabel();
      await pending;
      listenLabel();
    };

    shift.add(new Option('自动选调', 'auto'));
    for (let n = -6; n <= 6; n++) shift.add(new Option(n ? (n > 0 ? '+' : '') + n + ' 半音' : '原调', String(n)));

    function message(text) {
      const area = byId('error');
      area.textContent = text;
      area.hidden = !text;
    }

    function resetSource() {
      stopListening();
      listen.disabled = true;
      parsed = null;
      arranged = null;
      title = '';
      byId('result').hidden = true;
      byId('intro').hidden = false;
      byId('apply').disabled = true;
      byId('file-report').textContent = '选一份 MIDI，排成十五音纸带';
      byId('source-detail').textContent = '文件也可拖到这里 · .mid / .midi';
      picker.value = '';
      select.replaceChildren();
      shift.value = 'auto';
      start.value = '1';
      start.setCustomValidity('');
      byId('preview').replaceChildren();
      message('');
    }

    function diagram(score) {
      const svg = byId('preview');
      const NS = 'http://www.w3.org/2000/svg';
      const left = 29, right = 530, top = 16, bottom = 93;
      const x = step => left + (step + 0.5) * (right - left) / score.steps;
      const y = pitch => bottom - (bottom - top) * pitch / 14;
      svg.replaceChildren();
      function shape(tag, attrs, content) {
        const node = document.createElementNS(NS, tag);
        for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
        if (content !== undefined) node.textContent = content;
        svg.append(node);
      }
      let lanes = '', bars = '', feed = '';
      for (let i = 0; i < 15; i++) lanes += 'M' + left + ' ' + y(i) + 'H' + right;
      for (let i = 0; i <= score.steps; i += 8) bars += 'M' + (left + i*(right-left)/score.steps) + ' 12v85';
      for (let i = 5; i < 534; i += 22) feed += 'M' + i + ' 5h4m-4 101h4';
      shape('path',{d:feed,stroke:'#c2b898','stroke-width':2.2});
      shape('path',{d:lanes,stroke:'#cdc3a6','stroke-width':.7});
      shape('path',{d:bars,stroke:'#a59a7b','stroke-width':.8});
      shape('text',{x:3, y:top+3, class:'midi-pitch'}, 'C6');
      shape('text',{x:3, y:bottom+3, class:'midi-pitch'}, 'C4');
      const radius = Math.min(2.35, (right-left)/score.steps * .43).toFixed(2);
      const holes = score.notes.map(note => 'M' + (x(note.step) - radius).toFixed(2) + ' ' + y(note.pitch).toFixed(2) +
        'a' + radius + ' ' + radius + ' 0 1 0 ' + 2*radius + ' 0a' + radius + ' ' + radius + ' 0 1 0 -' + 2*radius + ' 0').join('');
      shape('path',{d:holes, fill:'#3c3b2d'});
      shape('path',{id:'midi-cursor',d:'M0 12V96',stroke:'#bd402a','stroke-width':1.2,visibility:'hidden'});
    }

    function showArrangement() {
      if (!parsed) return;
      stopListening();
      listen.disabled = true;
      arranged = null;
      byId('apply').disabled = true;
      const bar = start.valueAsNumber;
      if (!Number.isInteger(bar) || bar < 1 || bar > parsed.bars) {
        start.setCustomValidity('请输入 1 至 ' + parsed.bars + ' 之间的小节数。');
        message(start.validationMessage);
        byId('preview').replaceChildren();
        return;
      }
      start.setCustomValidity('');
      message('');
      try {
        arranged = window.PunchMidi.arrange(parsed, {
          track:select.value === 'all' ? 'all' : Number(select.value),
          transpose:shift.value === 'auto' ? 'auto' : Number(shift.value),
          startBar:bar, title
        });
        const {score,stats} = arranged;
        diagram(score);
        for (const name of ['total','output','folded','snapped','merged']) byId(name).textContent = stats[name];
        byId('semitones').textContent = (stats.semitones > 0 ? '+' : '') + stats.semitones;
        byId('window').textContent = '第 ' + stats.startBar + '–' + stats.endBar + ' 小节 / 共 ' + stats.bars + ' 小节';
        const speed = stats.tempoClamped ? '原速 ' + Math.round(stats.sourceBpm) + ' BPM，限定为 ' + score.bpm : score.bpm;
        byId('timing').textContent = '按 4/4 拍排带，每次最多取 16 小节。采用起始速度 ' + speed + ' BPM' +
          (stats.tempoChanges ? '，这一段内另有 ' + stats.tempoChanges + ' 次变速。' : '。') + '鼓轨不参与排带。';
        byId('apply').disabled = !stats.output;
        listen.disabled = !stats.output;
        if (!stats.output) message('所选音轨在这一段没有音符，可换音轨或起始小节。');
      } catch (error) {
        message(error.message || '无法转换这段旋律。');
      }
    }

    function parse(bytes, name) {
      const midi = window.PunchMidi.read(bytes);
      const tracks = midi.tracks.filter(track => track.notes.length);
      if (!tracks.length) throw new Error('这份 MIDI 没有可排带的旋律音符。仅含鼓轨的乐曲可换一份试试。');
      parsed = midi;
      const stem = name.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\.midi?$/i,'').trim() || 'MIDI 改编';
      // Avoid introducing a lone high surrogate when the import title is truncated.
      title = stem.slice(0,60).replace(/[\uD800-\uDBFF]$/,'');
      select.add(new Option('合并全部旋律轨','all'));
      for (const track of tracks) select.add(new Option((track.index + 1) + ' · ' + (track.name || '未命名音轨'),String(track.index)));
      select.value = String(tracks[0].index);
      start.max = String(parsed.bars);
      byId('file-report').textContent = name;
      byId('source-detail').textContent = tracks.length + ' 条旋律轨 · ' + parsed.bars + ' 小节（按 4/4 拍计）';
      byId('result').hidden = false;
      byId('intro').hidden = true;
      showArrangement();
    }

    async function load(file) {
      const token = ++request;
      resetSource();
      try {
        if (!file || file.size > 4 * 1024 * 1024) throw new Error('请选择 4 MiB 以内的 MIDI 文件。');
        byId('file-report').textContent = '正在读取 ' + file.name;
        const buffer = await file.arrayBuffer();
        if (token !== request || !dialog.open) return;
        parse(new Uint8Array(buffer), file.name);
      } catch (error) {
        if (token !== request || !dialog.open) return;
        resetSource();
        message(error.message || '无法读取这份文件。');
      }
    }

    function open(options) {
      request++;
      resetSource();
      onImport = options.onImport;
      if (!dialog.open) dialog.showModal();
      byId('choose').focus({preventScroll:true});
    }
    select.onchange = shift.onchange = showArrangement;
    start.oninput = showArrangement;
    byId('choose').onclick = () => picker.click();
    picker.onchange = () => { if (picker.files[0]) load(picker.files[0]); };
    byId('demo').onclick = () => {
      request++;
      resetSource();
      try { parse(exampleMidi(), '弯月小步舞.mid'); }
      catch (error) { resetSource(); message(error.message || '无法载入示例。'); }
    };
    byId('apply').onclick = () => {
      if (!arranged?.stats.output || !onImport) return;
      stopListening();
      try { onImport(arranged.score); dialog.close(); }
      catch (error) { message(error.message || '无法加入曲目架。'); }
    };
    dialog.querySelectorAll('[data-midi-close]').forEach(button => button.onclick = () => dialog.close());
    dialog.addEventListener('close', () => {
      if (dialog.open) return;
      request++;
      dragDepth = 0;
      byId('drop').classList.remove('is-over');
      onImport = null;
      resetSource();
    });
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
    });
    dialog.addEventListener('dragenter', event => {
      if (!event.dataTransfer.types.includes('Files')) return;
      event.preventDefault();
      dragDepth++;
      byId('drop').classList.add('is-over');
    });
    dialog.addEventListener('dragover', event => {
      if (!event.dataTransfer.types.includes('Files')) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = 'copy';
    });
    dialog.addEventListener('dragleave', event => {
      if (!event.dataTransfer.types.includes('Files')) return;
      dragDepth = Math.max(0,dragDepth - 1);
      if (!dragDepth) byId('drop').classList.remove('is-over');
    });
    dialog.addEventListener('drop', event => {
      event.preventDefault();
      dragDepth = 0;
      byId('drop').classList.remove('is-over');
      if (event.dataTransfer.files[0]) load(event.dataTransfer.files[0]);
    });
    return {open,load};
  }

  let panel;
  window.PunchMidiUI = {
    open(options) {
      if (!panel) panel = createPanel();
      panel.open(options);
    },
    openFile(file, options) {
      if (!panel) panel = createPanel();
      panel.open(options);
      return panel.load(file);
    }
  };
})();

/* Martin M1 SSTV. All durations are in seconds, all frequencies in Hz. */
(function installSlowCodec(root) {
  'use strict'

  const width = 320
  const height = 256
  const sampleRate = 22050
  const headerDuration = 0.910
  const sync = 0.004862
  const porch = 0.000572
  const sweep = 0.146432
  const lineDuration = sync + 4 * porch + 3 * sweep
  const duration = headerDuration + height * lineDuration
  const channels = [1, 2, 0] // green, blue, red
  const tau = 2 * Math.PI

  function encode(rgba) {
    if (!rgba || rgba.length !== width * height * 4) throw new Error('图像需要 320 × 256 像素的 RGBA 数据。')
    const out = new Float32Array(Math.round(duration * sampleRate))
    let position = 0
    let phase = 0
    let nextSample = 0

    // Keep fractional sample times and phase through every pixel boundary.
    function tone(hz, seconds) {
      const end = position + seconds * sampleRate
      const until = Math.min(out.length, Math.ceil(end))
      const step = tau * hz / sampleRate
      let angle = phase + (nextSample - position) * step
      for (; nextSample < until; nextSample++) {
        out[nextSample] = 0.76 * Math.sin(angle)
        angle += step
      }
      phase = (phase + (end - position) * step) % tau
      position = end
    }

    tone(1900, 0.30)
    tone(1200, 0.01)
    tone(1900, 0.30)
    tone(1200, 0.03)
    const vis = 44
    let parity = 0
    for (let i = 0; i < 7; i++) {
      const bit = (vis >> i) & 1
      tone(bit ? 1100 : 1300, 0.03)
      parity ^= bit
    }
    tone(parity ? 1100 : 1300, 0.03)
    tone(1200, 0.03)
    for (let y = 0; y < height; y++) {
      tone(1200, sync)
      tone(1500, porch)
      for (const c of channels) {
        for (let x = 0; x < width; x++) {
          tone(1500 + rgba[4 * (y * width + x) + c] * 800 / 255, sweep / width)
        }
        tone(1500, porch)
      }
    }
    return out
  }

  function wav(samples, rate = sampleRate) {
    if (!Number.isInteger(rate) || rate < 1 || rate > 384000 || !samples || !samples.length) {
      throw new Error('生成 WAV 所需的音频参数无效。')
    }
    const bytes = new Uint8Array(44 + samples.length * 2)
    const view = new DataView(bytes.buffer)
    function tag(offset, value) {
      for (let i = 0; i < value.length; i++) bytes[offset + i] = value.charCodeAt(i)
    }
    tag(0, 'RIFF')
    view.setUint32(4, bytes.length - 8, true)
    tag(8, 'WAVE')
    tag(12, 'fmt ')
    view.setUint32(16, 16, true)
    view.setUint16(20, 1, true)
    view.setUint16(22, 1, true)
    view.setUint32(24, rate, true)
    view.setUint32(28, rate * 2, true)
    view.setUint16(32, 2, true)
    view.setUint16(34, 16, true)
    tag(36, 'data')
    view.setUint32(40, samples.length * 2, true)
    for (let i = 0; i < samples.length; i++) {
      const pcm = Math.max(-32768, Math.min(32767, Math.round(samples[i] * 32768)))
      view.setInt16(44 + i * 2, pcm, true)
    }
    return bytes
  }

  function readWav(input) {
    let view
    if (ArrayBuffer.isView(input)) view = new DataView(input.buffer, input.byteOffset, input.byteLength)
    else if (input instanceof ArrayBuffer) view = new DataView(input)
    else throw new Error('请选择 WAV 音频文件。')
    const tag = (i) => String.fromCharCode(view.getUint8(i), view.getUint8(i + 1), view.getUint8(i + 2), view.getUint8(i + 3))
    const u16 = (i) => view.getUint16(i, true)
    const u32 = (i) => view.getUint32(i, true)
    if (view.byteLength < 12 || tag(0) !== 'RIFF' || tag(8) !== 'WAVE') throw new Error('文件缺少 RIFF/WAVE 标记，请选择 WAV 音频。')
    const end = 8 + u32(4)
    if (end > view.byteLength || end < 12) throw new Error('WAV 文件不完整，请重新导入。')
    let fmt, data
    for (let at = 12; at < end;) {
      if (at + 8 > end) throw new Error('WAV 数据块不完整。')
      const name = tag(at)
      const size = u32(at + 4)
      const body = at + 8
      if (body + size > end) throw new Error('WAV 数据块已截断。')
      if (name === 'fmt ' && !fmt) {
        if (size < 16) throw new Error('WAV 格式块不完整。')
        let format = u16(body)
        const channels = u16(body + 2), rate = u32(body + 4), stride = u16(body + 12), bits = u16(body + 14)
        if (format === 0xfffe) {
          // KSDATAFORMAT_SUBTYPE_PCM and IEEE_FLOAT use the same GUID suffix.
          if (size < 40 || u16(body + 16) < 22 || u32(body + 28) !== 0x00100000 ||
              u32(body + 32) !== 0xaa000080 || u32(body + 36) !== 0x719b3800) throw new Error('不支持此 WAV 扩展格式。')
          format = u32(body + 24)
        }
        if (!(format === 1 && [8, 16, 24, 32].includes(bits)) && !(format === 3 && [32, 64].includes(bits))) {
          throw new Error('请使用 PCM 或浮点 WAV 编码。')
        }
        if (!channels || !rate || rate > 384000 || stride !== channels * bits / 8 || u32(body + 8) !== rate * stride) {
          throw new Error('WAV 音轨格式参数无效。')
        }
        fmt = { format, channels, rate, stride, bits }
      }
      if (name === 'data' && !data) data = { body, size }
      // Some writers omit the alignment byte on the final chunk.
      at = body + size
      if (at < end && (size & 1)) at++
    }
    if (!fmt || !data || !data.size || data.size % fmt.stride) throw new Error('WAV 音频数据不完整。')
    const { format, channels, rate, stride, bits } = fmt
    function value(at) {
      if (format === 3) return bits === 32 ? view.getFloat32(at, true) : view.getFloat64(at, true)
      switch (bits) {
        case 8: return (view.getUint8(at) - 128) / 128
        case 16: return view.getInt16(at, true) / 32768
        case 24: return ((u16(at) << 8) | (view.getInt8(at + 2) << 24)) / 2147483648
        case 32: return view.getInt32(at, true) / 2147483648
      }
    }
    const samples = new Float32Array(data.size / stride)
    let offset = data.body
    for (let i = 0; i < samples.length; i++) {
      let mixed = 0
      for (let c = 0; c < channels; c++, offset += bits / 8) mixed += value(offset)
      if (!Number.isFinite(mixed)) throw new Error('WAV 含有无效的浮点音频采样。')
      samples[i] = mixed / channels
    }
    return { samples, rate }
  }

  // For a sinusoid, x[n-k] + x[n+k] = 2*cos(k*omega)*x[n].
  // Fit the coefficient over a window. A larger lag improves noise rejection.
  function toneHz(samples, first, end, lag, rate, dc = 0) {
    let energy = 0, product = 0
    for (let i = Math.ceil(first) + lag; i < Math.ceil(end) - lag; i++) {
      const x = samples[i] - dc
      energy += x * x
      product += x * (samples[i - lag] + samples[i + lag] - 2 * dc)
    }
    if (!(energy > 1e-12)) return NaN
    return Math.acos(Math.max(-1, Math.min(1, product / (2 * energy)))) * rate / (tau * lag)
  }

  // A rising or falling edge is the minimum-cost boundary between two tones.
  // Fit actual audio samples so leading silence and small clock drift do not
  // change which pixels are read on the far side of the image.
  function toneEdge(samples, center, radius, fromHz, toHz, rate, dc = 0) {
    const lag = Math.max(1, Math.round(rate / 12500))
    const from = 2 * Math.cos(tau * fromHz * lag / rate)
    const to = 2 * Math.cos(tau * toHz * lag / rate)
    const left = Math.max(lag, Math.floor(center - radius))
    const right = Math.min(samples.length - lag, Math.ceil(center + radius))
    let cost = 0, bestCost = 0, bestIndex = left
    for (let i = left; i < right; i++) {
      const x = samples[i] - dc
      const neighbors = samples[i - lag] + samples[i + lag] - 2 * dc
      const beforeError = neighbors - from * x, afterError = neighbors - to * x
      cost += beforeError * beforeError - afterError * afterError
      if (cost < bestCost) {
        bestCost = cost
        bestIndex = i + 1
      }
    }
    const coarse = bestIndex - 0.5
    // The frequency discriminator has a phase-dependent bias of a few samples.
    // Intersect the fitted phases on either side to resolve fractional timing.
    function phaseAt(hz, first, end) {
      let ss = 0, cc = 0, sc = 0, xs = 0, xc = 0
      for (let i = Math.ceil(coarse + first * rate); i < coarse + end * rate; i++) {
        const angle = tau * hz * (i - coarse) / rate
        const s = Math.sin(angle), c = Math.cos(angle), x = samples[i] - dc
        ss += s * s
        cc += c * c
        sc += s * c
        xs += x * s
        xc += x * c
      }
      return Math.atan2(xc * ss - xs * sc, xs * cc - xc * sc)
    }
    const phaseDifference = phaseAt(fromHz, -0.00054, -0.00012) - phaseAt(toHz, 0.00012, 0.00046)
    const difference = Math.atan2(Math.sin(phaseDifference), Math.cos(phaseDifference))
    const adjustment = difference * rate / (tau * (toHz - fromHz))
    return Math.abs(adjustment) < rate * 0.00009 ? coarse + adjustment : coarse
  }

  function readHeader(samples, rate) {
    const lag = Math.max(1, Math.round(rate / 6800))
    const measure = (t, span) => toneHz(samples, t, t + span * rate, lag, rate)
    const near = (a, b) => Math.abs(a - b) <= 50
    const step = Math.max(1, Math.floor(0.004 * rate))
    for (let guess = Math.floor(0.606 * rate); guess + 0.30 * rate < samples.length; guess += step) {
      if (!near(measure(guess + 0.006 * rate, 0.013), 1200) || !near(measure(guess - 0.018 * rate, 0.012), 1900)) continue
      const start = toneEdge(samples, guess, 0.010 * rate, 1900, 1200, rate)
      if (!near(measure(start - 0.35 * rate, 0.025), 1900) ||
          !near(measure(start - 0.308 * rate, 0.006), 1200) ||
          !near(measure(start - 0.10 * rate, 0.025), 1900)) continue
      let vis = 0, parity = 0
      for (let bit = 0; bit < 8; bit++) {
        const hz = measure(start + (0.036 + bit * 0.03) * rate, 0.018)
        if (!near(hz, 1100) && !near(hz, 1300)) throw new Error('VIS 报头受损，无法识别模式。')
        const one = Number(hz < 1200)
        if (bit < 7) vis |= one << bit
        parity ^= one
      }
      if (parity || !near(measure(start + 0.277 * rate, 0.016), 1200)) throw new Error('VIS 报头校验失败。')
      if (vis !== 44) throw new Error('这段音频使用其他 SSTV 模式，请导入 Martin M1 信号。')
      let dc = 0
      const dcStart = Math.round(start - 0.235 * rate), count = Math.round(rate * 0.2)
      for (let i = dcStart; i < dcStart + count; i++) dc += samples[i]
      return { firstSync: start + 0.30 * rate, dc: dc / count }
    }
    throw new Error('未找到完整的 Martin M1 VIS 报头。')
  }

  function decode(samples, rate) {
    if (!samples || !Number.isInteger(rate) || rate < 8000 || rate > 384000) throw new Error('解码需要采样率至少 8 kHz 的音频。')
    const { firstSync, dc } = readHeader(samples, rate)
    const edges = new Float64Array(height)
    const nominalLine = lineDuration * rate
    const headerLag = Math.max(1, Math.round(rate / 6800))
    let expected = firstSync + sync * rate
    for (let y = 0; y < height; y++) {
      if (expected + 0.002 * rate > samples.length) throw new Error('图像信号不完整，音频可能已截断。')
      const edge = toneEdge(samples, expected, rate * 0.002, 1200, 1500, rate, dc)
      const hz = toneHz(samples, edge - rate * 0.004, edge - rate * 0.0005, headerLag, rate, dc)
      if (!(Math.abs(hz - 1200) < 55)) throw new Error('第 ' + (y + 1) + ' 行缺少同步信号。')
      edges[y] = edge
      expected = edge + nominalLine
    }
    // Average the whole frame for the last row, which has no following sync.
    const measuredRate = (edges[height - 1] - edges[0]) / ((height - 1) * lineDuration)
    const lastEnd = edges[height - 1] + (lineDuration - sync) * measuredRate
    if (lastEnd > samples.length + Math.max(3, rate * 0.00012)) throw new Error('图像信号不完整，最后一行已截断。')
    const output = new Uint8ClampedArray(width * height * 4)
    const lag = Math.max(1, Math.round(rate / 12500))
    for (let y = 0; y < height; y++) {
      const rowRate = y + 1 < height ? (edges[y + 1] - edges[y]) / lineDuration : measuredRate
      const pixel = rowRate * sweep / width
      for (let band = 0; band < channels.length; band++) {
        let missingPixels = 0
        const start = edges[y] + (porch + band * (sweep + porch)) * rowRate
        for (let x = 0; x < width; x++) {
          const i = 4 * (width * y + x)
          const hz = toneHz(samples, start + x * pixel, start + (x + 1) * pixel, lag, rate, dc)
          missingPixels = hz >= 1000 && hz <= 2800 ? 0 : missingPixels + 1
          if (missingPixels >= 12) throw new Error('第 ' + (y + 1) + ' 行图像信号中断，请导入完整音频。')
          output[i + channels[band]] = (hz - 1500) * 255 / 800
          output[i + 3] = 255
        }
      }
    }
    output.firstLineTime = (edges[0] - sync * measuredRate) / rate
    output.measuredLineDuration = lineDuration * measuredRate / rate
    return output
  }

  const api = { width, height, sampleRate, duration, lineDuration, headerDuration, encode, wav, readWav, decode }
  api.install = installSlowCodec
  root.SlowCodec = api
  if (typeof module === 'object' && module.exports) module.exports = api
})(globalThis)

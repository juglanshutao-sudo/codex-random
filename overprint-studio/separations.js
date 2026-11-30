(function () {
  'use strict';

  const crcTable = Uint32Array.from({ length: 256 }, (_, byte) => {
    let crc = byte;
    for (let bit = 0; bit < 8; bit++) {
      crc = (crc & 1 ? 0xedb88320 : 0) ^ (crc >>> 1);
    }
    return crc >>> 0;
  });

  const yieldTask = () => new Promise(resolve => setTimeout(resolve, 0));

  async function checksum(blob) {
    const chunkSize = 512 * 1024;
    let crc = 0xffffffff;
    let lastYield = performance.now();
    for (let offset = 0; offset < blob.size; offset += chunkSize) {
      const chunk = new Uint8Array(await blob.slice(offset, offset + chunkSize).arrayBuffer());
      for (let i = 0; i < chunk.length; i++) crc = crcTable[(crc ^ chunk[i]) & 255] ^ (crc >>> 8);
      if (performance.now() - lastYield >= 12) {
        await yieldTask();
        lastYield = performance.now();
      }
    }
    return (crc ^ 0xffffffff) >>> 0;
  }

  function record(size, signature) {
    const view = new DataView(new ArrayBuffer(size));
    view.setUint32(0, signature, true);
    return view;
  }

  function storedZip(files) {
    const contents = [];
    const directory = [];
    let fileOffset = 0;
    let directorySize = 0;

    for (const { name, png, crc } of files) {
      const filename = new TextEncoder().encode(name);
      const local = record(30, 0x04034b50);
      local.setUint16(4, 20, true);   // ZIP version 2.0
      local.setUint16(12, 33, true);  // January 1, 1980 (DOS epoch)
      local.setUint32(14, crc, true);
      local.setUint32(18, png.size, true);
      local.setUint32(22, png.size, true);
      local.setUint16(26, filename.length, true);
      contents.push(local.buffer, filename, png);

      const central = record(46, 0x02014b50);
      central.setUint16(4, 20, true);
      central.setUint16(6, 20, true);
      central.setUint16(14, 33, true);
      central.setUint32(16, crc, true);
      central.setUint32(20, png.size, true);
      central.setUint32(24, png.size, true);
      central.setUint16(28, filename.length, true);
      central.setUint32(42, fileOffset, true);
      directory.push(central.buffer, filename);
      fileOffset += local.byteLength + filename.length + png.size;
      directorySize += central.byteLength + filename.length;
    }

    const end = record(22, 0x06054b50);
    end.setUint16(8, files.length, true);
    end.setUint16(10, files.length, true);
    end.setUint32(12, directorySize, true);
    end.setUint32(16, fileOffset, true);
    return new Blob([...contents, ...directory, end.buffer], { type: 'application/zip' });
  }

  window.downloadSeparations = async function downloadSeparations(state) {
    // The editor can change again while the PNG encoders are running.
    const proof = { ...state, inks: state.inks.map(ink => ({ ...ink })) };
    const canvas = document.createElement('canvas');
    const files = [];
    try {
      for (const [index, ink] of proof.inks.entries()) {
        await yieldTask();
        window.PrintPress.renderSeparation(canvas, proof, index, 2400);
        const png = await new Promise((resolve, reject) => {
          canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG encoding failed')), 'image/png');
        });
        const name = String(index + 1).padStart(2, '0') + '-' + ink.color.slice(1).toLowerCase() + '.png';
        files.push({ name, png, crc: await checksum(png) });
      }
    } finally {
      canvas.width = 1;
      canvas.height = 1;
    }

    const url = URL.createObjectURL(storedZip(files));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'overprint-' + proof.motif + '-' + proof.seed + '-plates.zip';
    document.body.appendChild(link);
    try {
      link.click();
    } finally {
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    }
  };
})();

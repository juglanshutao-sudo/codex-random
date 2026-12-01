(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else if (typeof define === "function" && define.amd) {
    define([], factory);
  } else {
    root.PngCredit = factory();
  }
})(typeof globalThis === "object" ? globalThis : self, function () {
  "use strict";

  const encoder = new TextEncoder();
  const iend = Uint8Array.of(0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130);

  function crc32(bytes) {
    let crc = 0xffffffff;
    for (const byte of bytes) {
      crc ^= byte;
      for (let bit = 0; bit < 8; bit++) {
        crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
      }
    }
    return (crc ^ 0xffffffff) >>> 0;
  }

  function textChunk(keyword, value) {
    // Uncompressed iTXt with empty language and translated-keyword fields.
    const body = encoder.encode("iTXt" + keyword + "\0\0\0\0\0" + value);
    const chunk = new Uint8Array(body.length + 8);
    const view = new DataView(chunk.buffer);
    view.setUint32(0, body.length - 4);
    chunk.set(body, 4);
    view.setUint32(4 + body.length, crc32(body));
    return chunk;
  }

  async function attach(blob, record) {
    // Canvas PNGs end at IEND. Slice around it to retain every source chunk.
    const tail = new Uint8Array(await blob.slice(-12).arrayBuffer());
    if (!iend.every((byte, index) => tail[index] === byte)) {
      throw new Error("Missing PNG end chunk.");
    }
    let license = record.license;
    if (license === "CC BY-SA 3.0") {
      license += " (https://creativecommons.org/licenses/by-sa/3.0/)";
    }
    const description = [
      record.original + " — " + record.author,
      record.url,
      license,
      "Cropped and resized for Narrowframe. Exported with the seam-carving editor."
    ].join("\n");
    return new Blob([
      blob.slice(0, -12), textChunk("Title", record.original), textChunk("Author", record.author),
      textChunk("Description", description), tail
    ], { type: "image/png" });
  }

  return { attach };
});

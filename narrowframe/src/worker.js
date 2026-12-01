// The standalone page bundles Seam and Atlas before this classic worker script.
self.onmessage = function (event) {
  try {
    const { pixels, w, h, mask, maxCuts } = event.data;
    const source = pixels instanceof ArrayBuffer ? new Uint8ClampedArray(pixels) : pixels;
    const protection = mask instanceof ArrayBuffer ? new Uint8Array(mask) : mask;
    const interval = Math.max(1, Math.ceil(maxCuts / 30));
    const ranks = self.Atlas.build(source, w, h, protection, maxCuts, (done, total) => {
      if (done === 1 || done === total || done % interval === 0) {
        self.postMessage({ progress: done, total });
      }
    });
    self.postMessage({ ranks }, [ranks.buffer]);
  } catch (error) {
    self.postMessage({ error: error instanceof Error ? error.message : String(error) });
  }
};

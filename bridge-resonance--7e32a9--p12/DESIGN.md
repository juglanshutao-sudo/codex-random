# Design and iteration

## Four visual directions

| Direction | Spatial and visual choice | Trade-off |
|---|---|---|
| Instrument bench | Two vertically paired signal lanes anchored to one control rail, with warm brass and mint identities against a dark workstation | Keeps timing and stereo relationships aligned while leaving room to edit |
| Luthier diagram | Full-width horizontal strings between a bridge and two pins, with clearly marked pluck positions on cream drafting paper | Expresses string geometry well but poorly supports the phrase's timing |
| Two-channel tape machine | Symmetrical left and right meters with transport buttons and a reel-position ticker | Encourages stereo listening, but peak-only meters hide the common onset and decay |
| Sheet music | Parchment score with staff lanes and duration marks, using tighter typographic rhythm and margins | Makes phrase composition prominent, but suggests musical notation the app does not implement |

I chose the instrument bench. Both strings share a horizontal time base. The default phrase is audible with one action. String identity is redundant in color and letters, and controls use visible native focus. Desktop settings sit beside the scope. Mobile moves them below it and retains the same ordering.

Codex Designer's wish branch informed the four alternatives and separate functional and visual checks. Canvas waveforms represent actual rendered audio and there is no simulated scope animation.

## Stages

- V0 set the contract that a passive scatter preserves squared wave energy, an unexcited uncoupled string stays silent, coupling transfers audible energy, and a fixed score renders identical bytes. The test ran initially without the engine and then passed with it. See `evidence/v0-red.txt` and `evidence/v0-green.txt`.
- V1 adds native control editing, pluck audition, phrase playback, save/reopen, waveform views and stereo WAV export. The Chromium replay caught a floating-point ceiling adding an extra sample at a two-second onset. The final frame count now sums integer onset and tail frames. The browser test measures a nonzero signal on the actual audio graph, checks transport, reopens the real download and compares WAV bytes. See `evidence/browser.txt`.
- V2 addresses the timing and precision findings from independent review. See [review and regression evidence](REVIEW.md).
- V3 adds an immediate matched disconnected replay of the last plucked string, with a labeled seconds axis and full-scale waveform comparison. Only bridge coupling is changed. Chromium measured a 0.2862 B peak during the coupled A audition and an all-zero B channel during the disconnected replay. The phrase WAV remains byte-identical before and during the audition.

# Iteration record

| Stage | Change and executable evidence |
| --- | --- |
| V0 | Fixed the physical model and expected counterexamples in METHOD.md. Built an analytic fractional arrival synthesizer, whole-record DFT beam, real pairwise oracle and signed two-microphone phase check. `python probe.py` reproduces evidence/v0-probe.txt. |
| V1 | Added the scene-sheet CLI and six complete cases. Each exports unquantized pressure, multichannel PCM, a scan table, a PNG response and a JSON interpretation. Six-case curve, geometry, decoded PCM and PNG checks are recorded in evidence/v1-verification.txt. |

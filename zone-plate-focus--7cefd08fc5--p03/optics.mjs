import {sphericalField} from "./spherical.mjs";

// On-axis plane-wave Fresnel diffraction, common propagation carrier removed.
function requireRange(label, value, lower, upper, integer = false) {
  if (!Number.isFinite(value) || value < lower || value > upper ||
      (integer && !Number.isInteger(value))) {
    throw new RangeError(label + " must be " + (integer ? "an integer " : "") +
      "between " + lower + " and " + upper + ".");
  }
}
export function validate(s) {
  if (typeof s.mask !== "string" || !/^[01]{1,128}$/.test(s.mask)) {
    throw new RangeError("Mask must contain 1 to 128 binary digits.");
  }
  for (const key of ["designNm", "probeNm"]) requireRange(key, s[key], 100, 2000);
  for (const key of ["focalMm", "probeMm", "startMm", "endMm"]) requireRange(key, s[key], 0.1, 2000);
  requireRange("points", s.points, 2, 4097, true);
  if (s.startMm >= s.endMm) throw new RangeError("Scan end must exceed its start.");
}

// Exact integer and half-integer values preserve equal and opposite phasors.
function sinPi(t) {
  const r = t - 2 * Math.round(t / 2);
  if (Math.abs(r) === 1 || r === 0) return 0;
  if (Math.abs(r) === 0.5) return Math.sign(r);
  return Math.sin(Math.PI * r);
}
function evaluate(s, z, keepRings = false) {
  const q = (s.designNm / s.probeNm) * (s.focalMm / z);
  const chord = 2 * sinPi(q / 2);
  const rings = [];
  let re = 0, im = 0;
  for (let j = 0; j < s.mask.length; j++) {
    const open = s.mask[j] === "1";
    const mid = (j + 0.5) * q;
    const real = open ? chord * sinPi(mid) : 0;
    const imag = open ? -chord * sinPi(mid + 0.5) : 0;
    re += real;
    im += imag;
    if (keepRings) rings.push({zone:j+1, open, real, imag,
      outerRadiusMm:Math.sqrt((j+1) * s.designNm * 1e-6 * s.focalMm)});
  }
  return {zMm:z, real:re, imag:im, intensity:re*re+im*im, ...(keepRings ? {rings} : {})};
}
export function run(s) {
  validate(s);
  const span = s.endMm - s.startMm;
  const samples = Array.from({length:s.points}, (_, i) =>
    evaluate(s, i === s.points-1 ? s.endMm : s.startMm + span*i/(s.points-1)));
  const max = Math.max(...samples.map(p => p.intensity));
  const min = Math.min(...samples.map(p => p.intensity));
  const tolerance = 64 * Number.EPSILON * max;
  const flat = max-min <= tolerance;
  const brightest = samples.filter(p => Math.abs(p.intensity - max) <= tolerance);
  const peaks = samples.filter((p,i) => i > 0 && i < samples.length-1 &&
    p.intensity > samples[i-1].intensity && p.intensity > samples[i+1].intensity);
  const alignMm = s.focalMm * (s.designNm/s.probeNm);
  const radiusMm = Math.sqrt(s.mask.length * s.designNm * 1e-6 * s.focalMm);
  const phaseEdge = Math.PI * s.mask.length * alignMm;
  const maxStepPhaseRad = phaseEdge * (samples[1].zMm-s.startMm) /
    (s.startMm*samples[1].zMm);
  const edgeErrorAt = z => {
    const t = (radiusMm/z)**2;
    const pathErrorMm = z*t*t/(2*(1+Math.sqrt(1+t))**2);
    return 2*Math.PI*pathErrorMm/(s.probeNm*1e-6);
  };
  const edgePhaseErrorRad = edgeErrorAt(Math.min(s.startMm, s.probeMm));
  const referenceEdgePhaseErrorRad = edgeErrorAt(alignMm);
  const sphericalSamples = samples.map(p => sphericalField(s,p.zMm));
  const spherical = {probe:sphericalField(s,s.probeMm), reference:sphericalField(s,alignMm),
    samples:sphericalSamples, max:Math.max(...sphericalSamples.map(p=>p.intensity))};
  return {settings:s, radiusMm, spherical, probe:evaluate(s, s.probeMm, true),
    reference:evaluate(s, alignMm), samples, peaks:flat ? [] : peaks,
    brightest:flat ? [] : brightest, flat, max, peakTolerance:tolerance, maxStepPhaseRad, edgePhaseErrorRad, referenceEdgePhaseErrorRad};
}

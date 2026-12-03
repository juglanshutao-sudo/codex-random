// First Rayleigh–Sommerfeld solution for prescribed scalar field at z=0.
// Integrating its normal-derivative kernel in radius gives B(inner)-B(outer),
// with B=(z/R) exp(ik(R-z)); R=sqrt(z²+r²), and the common carrier is removed.
export function sphericalField(s, z) {
  const areaStep = s.designNm*1e-6*s.focalMm;
  const wavelengthMm = s.probeNm*1e-6;
  let real=0, imag=0;
  for(let j=0;j<s.mask.length;j++){
    if(s.mask[j]==="0") continue;
    const innerSquared = j*areaStep;
    const inner = Math.sqrt(z*z+innerSquared);
    const outer = Math.sqrt(z*z+(j+1)*areaStep);
    const pathChange = areaStep/(inner+outer);
    const innerPath = innerSquared/(inner+z);
    const halfPhase = Math.PI * ((pathChange/wavelengthMm) % 2);
    const midPhase = 2*Math.PI * (((innerPath+pathChange/2)/wavelengthMm) % 1);
    const ampDifference = (z/inner)*(pathChange/outer);
    const inPhase = ampDifference*Math.cos(halfPhase);
    const quadrature = -(z/inner+z/outer)*Math.sin(halfPhase);
    real += inPhase*Math.cos(midPhase)-quadrature*Math.sin(midPhase);
    imag += inPhase*Math.sin(midPhase)+quadrature*Math.cos(midPhase);
  }
  return {zMm:z,real,imag,intensity:real*real+imag*imag};
}

/* Equidistant polar chart. All angles in degrees except RA / LST in hours. */
(function (root) {
  const rad = Math.PI / 180;
  const sind = x => Math.sin(x * rad);
  const cosd = x => Math.cos(x * rad);
  const asind = x => Math.asin(Math.min(1, Math.max(-1, x))) / rad;
  const wrap = (x, cycle) => ((x % cycle) + cycle) % cycle;
  function validLatitude(lat) {
    return Number.isFinite(lat) && Math.abs(lat) >= 5 && Math.abs(lat) <= 90;
  }
  function sidereal(ms, lon) {
    const days = ms / 86400000 - 10957.5;
    const t = days / 36525;
    return wrap((280.46061837 + 360.98564736629 * days + 0.000387933*t*t - t*t*t/38710000 + lon)/15, 24);
  }
  function paperYear(year,longitude) {
    return Array.from({length:12}, (_,month)=>wrap(Math.round(
      sidereal(Date.UTC(year,month,1),longitude)*60
    ),1440));
  }
  function paperSetting(ms,monthBases) {
    const date=new Date(ms), base=monthBases[date.getUTCMonth()];
    const dayOffset=date.getUTCDate()-1;
    const utcSeconds=date.getUTCHours()*3600+date.getUTCMinutes()*60+date.getUTCSeconds();
    const hourCorrection=Math.round(utcSeconds/3600)*10;
    const seconds=wrap(base*60+dayOffset*236+utcSeconds+hourCorrection,86400);
    return {base,dayOffset,utcSeconds,hourCorrection,seconds};
  }
  function angleHours(h) { return wrap(h + 12, 24) - 12; }
  function altitude(lat, dec, ha) {
    return asind(sind(lat)*sind(dec) + cosd(lat)*cosd(dec)*cosd(ha*15));
  }
  function azimuth(lat, dec, ha) {
    const east = -cosd(dec)*sind(ha*15);
    const north = sind(dec)*cosd(lat) - cosd(dec)*cosd(ha*15)*sind(lat);
    if (Math.hypot(east,north)<1e-8) return null;
    return wrap(Math.atan2(east,north)/rad,360);
  }
  function project(lat, dec, ha) {
    const hemisphere = Math.sign(lat);
    const radius = (90 - hemisphere*dec) / (180 - Math.abs(lat));
    return [radius*sind(ha*15), hemisphere*radius*cosd(ha*15)];
  }
  function onHorizon(lat, azimuth) {
    const dec = asind(cosd(lat)*cosd(azimuth));
    const ha = Math.atan2(-sind(azimuth), -sind(lat)*cosd(azimuth)) / rad / 15;
    return project(lat, dec, ha);
  }
  function horizon(lat, samples = 720) {
    return Array.from({length:samples}, (_,i)=>onHorizon(lat, i*360/samples));
  }
  function epochStar(star, ms) {
    // Hipparcos supplies μ_alpha*cos(delta) and μ_delta in mas/year.
    // Transport the tangent vector in Cartesian space before IAU 1976 precession.
    const years = (ms / 86400000 - 10957.5)/365.25, t = years / 100;
    const ra = star.ra*15, dec = star.dec;
    const dRA = star.pmra*years*rad/3600000, dDec = star.pmdec*years*rad/3600000;
    const x = cosd(ra)*cosd(dec) - dRA*sind(ra) - dDec*cosd(ra)*sind(dec);
    const y = sind(ra)*cosd(dec) + dRA*cosd(ra) - dDec*sind(ra)*sind(dec);
    const z = sind(dec) + dDec*cosd(dec);
    const a = Math.atan2(y,x)/rad, d = Math.atan2(z, Math.hypot(x,y))/rad;
    const zeta = (2306.2181*t + 0.30188*t*t + 0.017998*t**3)/3600;
    const zz = (2306.2181*t + 1.09468*t*t + 0.018203*t**3)/3600;
    const theta = (2004.3109*t - 0.42665*t*t - 0.041833*t**3)/3600;
    const A = cosd(d)*sind(a+zeta);
    const B = cosd(theta)*cosd(d)*cosd(a+zeta) - sind(theta)*sind(d);
    const C = sind(theta)*cosd(d)*cosd(a+zeta) + cosd(theta)*sind(d);
    return {...star, ra:wrap((Math.atan2(A,B)/rad + zz)/15,24), dec:asind(C)};
  }
  const api = {validLatitude, sidereal, paperYear, paperSetting, angleHours, altitude, azimuth, project, horizon, onHorizon, epochStar, wrap};
  if (typeof module !== 'undefined') module.exports=api;
  root.Sky = api;
})(globalThis);

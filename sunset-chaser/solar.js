(() => {
  'use strict';

  const RAD = Math.PI / 180;
  const EARTH_RADIUS_KM = 6371.0088;
  const DAY_MS = 86400000;
  const MIN_MS = 60000;
  const J2000 = Date.UTC(2000, 0, 1, 12);
  const wrap = angle => angle - 360 * Math.floor((angle + 180) / 360);
  const clampUnit = value => Math.max(-1, Math.min(1, value));

  // NOAA solar coordinates, using Julian centuries and the equation of time.
  // Coordinates describe the geometric centre of the Sun at sea level.
  function sun(ms) {
    const t = (ms - J2000) / (DAY_MS * 36525);
    const l = wrap(280.46646 + t * (36000.76983 + t * 0.0003032)) * RAD;
    const m = wrap(357.52911 + t * (35999.05029 - 0.0001537 * t)) * RAD;
    const e = 0.016708634 - t * (0.000042037 + t * 0.0000001267);
    const centre = Math.sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t))
      + Math.sin(2 * m) * (0.019993 - 0.000101 * t) + Math.sin(3 * m) * 0.000289;
    const omega = (125.04 - 1934.136 * t) * RAD;
    const lambda = l + (centre - 0.00569 - 0.00478 * Math.sin(omega)) * RAD;
    const obliquity = (23 + 26 / 60 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 3600
      + 0.00256 * Math.cos(omega)) * RAD;
    const y = Math.tan(obliquity / 2) ** 2;
    const equation = y * Math.sin(2 * l) - 2 * e * Math.sin(m)
      + 4 * e * y * Math.sin(m) * Math.cos(2 * l)
      - 0.5 * y * y * Math.sin(4 * l) - 1.25 * e * e * Math.sin(2 * m);
    return {
      dec: Math.asin(Math.sin(obliquity) * Math.sin(lambda)) / RAD,
      lon: wrap(180 - (ms % DAY_MS) / DAY_MS * 360 - equation / RAD)
    };
  }

  function height(lat, lon, solar) {
    const phi = lat * RAD;
    const delta = solar.dec * RAD;
    const sinHeight = Math.sin(phi) * Math.sin(delta)
      + Math.cos(phi) * Math.cos(delta) * Math.cos((lon - solar.lon) * RAD);
    return Math.asin(clampUnit(sinHeight)) / RAD;
  }

  function elevation(lat, lon, ms) {
    return height(lat, lon, sun(ms));
  }

  function speedToMatch(lat) {
    return 2 * Math.PI * EARTH_RADIUS_KM * Math.cos(lat * RAD) / 24;
  }

  function angularRate(config) {
    // At a pole all longitudes meet, so east/west has no effect on sunlight.
    return Math.abs(config.lat) === 90 ? 0 : config.direction * config.speed / (4 * speedToMatch(config.lat));
  }

  function at(config, elapsedMinutes) {
    const ms = config.startMs + elapsedMinutes * MIN_MS;
    const solar = sun(ms);
    const lat = config.lat;
    const lon = wrap(config.lon + elapsedMinutes * angularRate(config));
    return {
      lat, lon, ms,
      km: config.speed * elapsedMinutes / 60,
      elevation: height(lat, lon, solar),
      groundElevation: height(lat, config.lon, solar)
    };
  }

  // Refine a sign change. The answer is expressed in the units of left/right.
  function root(fn, left, right) {
    const positiveLeft = fn(left) > 0;
    for (let i = 0; i < 48; i++) {
      const mid = (left + right) / 2;
      if (mid === left || mid === right) break;
      const value = fn(mid);
      if (value === 0) return mid;
      if ((value > 0) === positiveLeft) left = mid;
      else right = mid;
    }
    return (left + right) / 2;
  }

  // Splitting at maxima and minima also catches brief daylight near a polar
  // winter sunrise, when both ends of a regular sample interval can be dark.
  function turningPoints(value, duration, rate) {
    const count = Math.max(1, Math.ceil(duration * Math.max(0.25, Math.abs(rate + 0.25)) / 30));
    const step = duration / count;
    const epsilon = Math.min(0.01, step / 100);
    const slope = minute => value(minute + epsilon) - value(minute - epsilon);
    const knots = [0];
    let previous = slope(0);
    for (let i = 1; i <= count; i++) {
      const end = i * step;
      const current = slope(end);
      if (current === 0 && i < count) knots.push(end);
      else if (previous * current < 0) knots.push(root(slope, (i - 1) * step, end));
      previous = current;
    }
    knots.push(duration);
    return knots;
  }

  function above(value, knots, threshold) {
    const offset = t => value(t) - threshold;
    const events = [];
    let minutes = 0;
    for (let i = 1; i < knots.length; i++) {
      const left = knots[i - 1];
      const right = knots[i];
      // Allow for floating-point noise at an exactly anchored sunset.
      const first = offset(left);
      const last = offset(right);
      const sign = x => Math.abs(x) < 1e-8 ? 0 : Math.sign(x);
      const a = sign(first);
      const b = sign(last);
      if (a * b < 0) {
        const minute = root(offset, left, right);
        events.push({ minute, type: a > 0 ? 'sunset' : 'sunrise' });
        minutes += a > 0 ? minute - left : right - minute;
      } else {
        if (a > 0 || b > 0 || (a === 0 && b === 0 && offset((left + right) / 2) >= 0)) {
          minutes += right - left;
        }
        if (i === 1 && a === 0 && b !== 0 && Math.sign(offset(left - 0.01)) === -b) {
          events.push({ minute: left, type: b > 0 ? 'sunrise' : 'sunset' });
        }
        if (i === knots.length - 1 && b === 0 && a !== 0 && Math.sign(offset(right + 0.01)) === -a) {
          events.push({ minute: right, type: a > 0 ? 'sunset' : 'sunrise' });
        }
      }
    }
    return { minutes, events };
  }

  function analyze(config) {
    const duration = config.duration;
    if (duration <= 0) {
      return { minutesAloft: 0, minutesGround: 0, gain: 0, events: [], groundEvents: [], twilightMinutes: 0 };
    }
    const rate = angularRate(config);
    const path = t => elevation(config.lat, config.lon + t * rate, config.startMs + t * MIN_MS);
    const knots = turningPoints(path, duration, rate);
    const flight = above(path, knots, 0);
    const civil = above(path, knots, -6);
    const stationary = t => elevation(config.lat, config.lon, config.startMs + t * MIN_MS);
    const ground = rate === 0 ? flight : above(stationary, turningPoints(stationary, duration, 0), 0);
    return {
      minutesAloft: flight.minutes, minutesGround: ground.minutes, gain: flight.minutes - ground.minutes,
      twilightMinutes: civil.minutes - flight.minutes, events: flight.events, groundEvents: ground.events
    };
  }

  function departure(city, dateString, offsetMinutes = 0) {
    const midnight = Date.parse(dateString + 'T00:00:00Z') - city.lon * 4 * MIN_MS;
    const evening = midnight + 1080 * MIN_MS;
    // Include the small difference between apparent and mean solar midnight.
    const start = midnight + 660 * MIN_MS;
    const value = minute => elevation(city.lat, city.lon, start + minute * MIN_MS);
    const events = above(value, turningPoints(value, 840, 0), 0).events;
    const sunset = events.find(event => event.type === 'sunset');
    const anchor = sunset ? start + sunset.minute * MIN_MS : evening;
    return { ms: anchor + offsetMinutes * MIN_MS, anchored: Boolean(sunset) };
  }

  globalThis.Solar = Object.freeze({ sun, elevation, at, analyze, speedToMatch, departure });
})();

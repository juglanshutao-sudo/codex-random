const effort = [1, 0.57, 0.5, 0.47];
for (const rotate of [false, true]) {
  const pack = [0, 1, 2, 3],
    energy = [100, 100, 100, 100];
  for (let lap = 1; lap <= 16 && pack.length >= 3; lap++) {
    if (rotate && lap > 1 && lap % 2) pack.push(pack.shift());
    pack.forEach((id, pos) => {
      energy[id] -= Math.ceil(13 * effort[pos]) - 3;
    });
    for (let j = pack.length - 1; j >= 0; j--) if (energy[pack[j]] < 0) pack.splice(j, 1);
  }
  console.log(JSON.stringify({ rotate, pack, energy }));
}

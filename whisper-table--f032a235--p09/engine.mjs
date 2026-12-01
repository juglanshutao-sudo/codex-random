const topics = [0,1];
const people = [0,1,2,3,4,5];

function validSeats(seats) {
  return Array.isArray(seats) && seats.length === 6 && seats[0] === 0 &&
    people.every(person => seats.includes(person));
}

export function simulate(level,seats) {
  if (!validSeats(seats)) throw Error('The host must stay at seat 1, with every guest present once.');
  const heard = people.map(() => [null,null]);
  const sent = people.map(() => [false,false]);
  topics.forEach(t => { heard[level.sources[t]][t] = 0; });
  const snapshot = messages => ({heard:heard.map(pair=>pair.slice()), messages});
  const frames = [snapshot([])];
  for (let beat=1; beat<=3; beat++) {
    const messages = [];
    for (const [chair,person] of seats.entries()) {
      const direction = level.directions[person][beat-1];
      if (direction === '.') continue;
      const neighbor = seats[(chair + (direction === '+' ? 1 : 5)) % 6];
      for (const topic of topics) {
        if (heard[person][topic] === null || sent[person][topic]) continue;
        sent[person][topic] = true;
        messages.push({topic,from:person,to:neighbor,fresh:false});
      }
    }
    for (const message of messages) {
      const {topic,to} = message;
      message.fresh = heard[to][topic] === null;
      if (message.fresh) heard[to][topic] = beat;
    }
    frames.push(snapshot(messages));
  }
  const delivered = level.goals.map(({who,by},t) => heard[who][t] !== null && heard[who][t] <= by);
  const protectedGuest = heard[level.forbid.who][level.forbid.topic] === null;
  return {frames,verdict:{delivered, protectedGuest,win:delivered.every(Boolean) && protectedGuest}};
}

export function arrangements() {
  function permutations(rest) {
    if (!rest.length) return [[]];
    return rest.flatMap(person=>permutations(rest.filter(p=>p!==person)).map(tail=>[person,...tail]));
  }
  return permutations(people.slice(1)).map(order=>[0,...order]);
}

export function distance(from,to) {
  const seats=from.slice();
  let count=0;
  for (let i=1;i<seats.length;i++) {
    if (seats[i] === to[i]) continue;
    const other=seats.indexOf(to[i]);
    [seats[i],seats[other]]=[seats[other],seats[i]];
    count++;
  }
  return count;
}

export function makeReplay(level,seats,beat) {
  return {format:'whisper-table/1',level:level.id,seats:seats.slice(),beat};
}

export function verifyReplay(input,levels) {
  if (!input || input.format !== 'whisper-table/1') throw Error('This file is not a Whisper Table v1 replay.');
  const level=levels.find(l=>l.id===input.level);
  if (!level) throw Error('This replay refers to an unknown invitation.');
  if (!validSeats(input.seats)) throw Error('Every guest must appear once, with the host at seat 1.');
  if (!Number.isInteger(input.beat) || input.beat < 0 || input.beat > 3) throw Error('The replay beat must be 0–3.');
  return makeReplay(level,input.seats,input.beat);
}

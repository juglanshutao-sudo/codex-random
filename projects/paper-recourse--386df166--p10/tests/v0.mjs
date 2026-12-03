// A minimal reachability experiment, independent of DOM and production rules.
const queue = [{page:'desk',memory:0,tickets:2,route:[]}], seen = new Set(), endings = {};
while (queue.length) {
  const s = queue.shift(), key = [s.page,s.memory,s.tickets].join('/');
  if (seen.has(key)) continue;
  seen.add(key);
  if (['note','button','correct'].includes(s.page)) { endings[s.page] ??= s.route; continue; }
  const visit = (page,memory=s.memory,tickets=s.tickets) => queue.push({page,memory,tickets,route:[...s.route,page]});
  if (s.page === 'desk') {visit('shop',s.memory|1);visit('teacher',s.memory|2);visit('note');}
  if (s.page === 'shop') visit('note');
  if (s.page === 'teacher') {visit('button');if(s.memory===3) visit('correct');}
  if (s.page!=='desk' && s.tickets) visit('desk',s.memory,s.tickets-1);
}
if(Object.keys(endings).length!==3 || !endings.correct.includes('shop') || !endings.correct.includes('desk')) throw Error('unreachable');
console.log(JSON.stringify({states:seen.size,shortest:endings},null,2));

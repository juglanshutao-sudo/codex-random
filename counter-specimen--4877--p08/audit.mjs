// Compare complete marker strings within one style and one requested selection.
export function audit(rows) {
  const byMarker = new Map();
  const byValue = new Map();
  for (const [index, row] of rows.entries()) {
    if (!byMarker.has(row.marker)) {
      byMarker.set(row.marker, {marker:row.marker, codepoints:row.codepoints, values:new Set(), positions:[]});
    }
    const group = byMarker.get(row.marker);
    group.values.add(row.value);
    group.positions.push(index+1);
    if (!byValue.has(row.value)) byValue.set(row.value, []);
    byValue.get(row.value).push(index+1);
  }
  const collisions = [];
  for (const g of byMarker.values()) {
    if (g.values.size > 1) collisions.push({...g, id:'E'+(collisions.length+1), values:[...g.values]});
  }
  const repeatedRequests = [];
  for (const [value,positions] of byValue) {
    if (positions.length > 1) repeatedRequests.push({value,positions});
  }
  const byNfc = new Map();
  for (const group of byMarker.values()) {
    const key = group.marker.normalize('NFC');
    if (!byNfc.has(key)) byNfc.set(key, []);
    byNfc.get(key).push({...group, values:[...group.values]});
  }
  const canonicalGroups = [];
  for (const [nfc, variants] of byNfc) {
    if (variants.length > 1) canonicalGroups.push({id:'N'+(canonicalGroups.length+1), nfc, variants});
  }
  return {collisions, repeatedRequests, canonicalGroups, rows};
}

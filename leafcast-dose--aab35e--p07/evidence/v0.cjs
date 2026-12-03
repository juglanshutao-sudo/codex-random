// Known 4 x 4 cm aperture inside a 6 x 6 square-cell mask.
function benchDose(rows) {
  let holes = 0;
  for (const row of rows.slice(1, 5)) {
    holes += [...row.slice(1, 5)].filter(cell => cell === "1").length;
  }
  const cm2PerCell = (4 * 4) / (4 * 4);
  const bulk = (10 * 10 * (0.1 / 10)) / 0.8;
  return (holes * cm2PerCell * (0.1 / 10)) / bulk / 0.002;
}
function validate(compute) {
  const found = [["111111","110001","100001","100101","100001","111111"],["111111","100011","110001","100001","100101","111111"]].map(rows => compute(rows));
  if (JSON.stringify(found) !== "[8,12]") throw new Error("expected 8 and 12 mL, got "+JSON.stringify(found));
  return { charged_mL: found, vat_mL: found.reduce((a, b) => a+b, 0) };
}
console.log(JSON.stringify(validate(benchDose)));

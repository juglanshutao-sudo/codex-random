# Paschal Desk — sealed acceptance (2026-12-02, before code)
A manuscript editor resolves the named weekday strictly before or after a movable feast. The input year is already normalized to a January 1 CE year. Select Julian or Gregorian ecclesiastical tables explicitly. The civil representations of the resulting day in both calendars and its weekday are printed with the same day number. Reverse mode accepts a dated endorsement, identifies its weekday, offset to that feast, and checks a weekday claim. Compare Julian and Gregorian computus without conflating a different feast date with relabeling the same instant.

Validation cases fixed before implementation:
1. Nottingham's 18 Edward II quitclaim: Julian Easter 1325-04-07, Ascension 1325-05-16, Monday strictly after Ascension 1325-05-20 Julian = 1325-05-28 proleptic Gregorian. Reverse certifies +4 days from Ascension, Monday. Result names the approach to years.
2. Gregorian Easter 2024-03-31; Julian computus gives 2024-04-22 Julian = 2024-05-05 Gregorian. Comparison yields 35 days. Common Easter 2025-04-20 Gregorian.
3. Strictly before/after the same weekday changes by seven days, not zero. Input 1900-02-29 is valid as Julian and invalid as Gregorian.
4. Optional papal reform profile: Thursday 1582-10-04 (Julian) immediately precedes Friday 1582-10-15 (Gregorian). Optional British profile: Wednesday 1752-09-02 is followed by Thursday 1752-09-14. Skipped local labels rejected. Pure-calendar modes remain available. Both witness labels may be proleptic; historical adoption never silently inferred.
5. Invalid year, date, observance, and malformed relation yield actionable errors. Stable machine JSON, clear text usage, independently rerunnable tests and demonstration.

Read and selected: E.G. Richards, Calendars, Explanatory Supplement to the Astronomical Almanac, ch. 15 §§15.4.3, 15.11.2–3, 15.11.5 (algorithms 9–10, weekdays and shared absolute day). https://aa.usno.navy.mil/downloads/c15_usb_online.pdf
University of Nottingham Manuscripts and Special Collections, Dating Documents, pp. 5–7 (worked quitclaim, documentary need, and local reform discontinuity). https://rdmc.nottingham.ac.uk/bitstream/handle/internal/311/skills-dating.pdf?sequence=2
IMCCE / Observatoire de Paris, Easter date, Explanation of the Provided Data and Validity (same Julian Easter with both date labels; distinguishes actual observation, computus and projections). https://promenade.imcce.fr/en/pages4/440.html
Alternative considered: searchable table of annual feast dates. It does not resolve 'Monday next after' or check a docketed date back against the selected feast.

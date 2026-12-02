"""Rebuild the hand-scored cross-year example in this file's directory."""
import calendar
from pathlib import Path

root = Path(__file__).resolve().parent
for label in "ABC":
    station = "TEST000000" + label
    lines = []
    for year, month in [(2023, 12), (2024, 1)]:
        slots = []
        for day in range(1, 32):
            date = (month, day)
            value, qflag = 0, " "
            if label == "A" and (month == 12 and day >= 29 or month == 1 and day <= 2):
                value = -9999
            if label == "B" and (date == (12, 31) or month == 1 and day <= 3):
                value = -9999
            if label == "C" and date == (1, 1):
                value, qflag = 21, "X"
            if day > calendar.monthrange(year, month)[1]:
                value = -9999
            slots.append(f"{value:5} {qflag}S")
        lines.append(f"{station}{year:04}{month:02}PRCP" + "".join(slots))
    (root / (station + ".dly")).write_bytes(("\n".join(lines) + "\n").encode("ascii"))

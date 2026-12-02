"""Exhaust name pairs against a calendar incremented one day at a time."""
from cycles import Alignment, Conflict, combine
from maya import named_rules


DAYS = "Imix Ik Akbal Kan Chikchan Kimi Manik Lamat Muluk Ok Chuwen Eb Ben Ix Men Kib Kaban Etznab Kawak Ajaw".split()
MONTHS = "Pop Wo Sip Sotz Sek Xul Yaxkin Mol Chen Yax Sak Keh Mak Kankin Muwan Pax Kayab Kumku Wayeb".split()


def daily_oracle():
    """An odometer, with no CRT, modular inverses or inverse conversion."""
    number, name, month_day, month = 4, 19, 3, 13
    history = {}
    for day in range(18980):
        key = f"{number} {DAYS[name]}", f"{month_day} {MONTHS[month]}"
        assert key not in history
        history[key] = day
        number = 1 if number == 13 else number + 1
        name = 0 if name == 19 else name + 1
        month_day += 1
        if month_day == (5 if month == 18 else 20):
            month_day = 0
            month = 0 if month == 18 else month + 1
    assert (number, name, month_day, month) == (4, 19, 3, 13)
    return history


def main():
    oracle = daily_oracle()
    matched = impossible = 0
    for day in DAYS:
        for number in range(1, 14):
            tzolkin = f"{number} {day}"
            for month in MONTHS:
                for index in range(5 if month == "Wayeb" else 20):
                    haab = f"{index} {month}"
                    rules = named_rules(tzolkin, haab)
                    result = combine(rules)
                    expected = oracle.get((tzolkin, haab))
                    if expected is None:
                        assert isinstance(result, Conflict) and result.divisor == 5
                        assert (result.right.phase-result.left.phase) % 5
                        impossible += 1
                    else:
                        assert result == Alignment(expected, 18980)
                        matched += 1
    print(f"name pairs={matched+impossible} reachable={matched} impossible={impossible}")
    print("Compared against a full 18,980-day odometer trajectory. Disagreements=0.")


if __name__ == "__main__":
    main()

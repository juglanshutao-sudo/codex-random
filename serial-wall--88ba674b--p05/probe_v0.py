"""Published examples plus independent hand-calculated boundaries."""
from datetime import date
from wall import wall_bounds

if __name__ == "__main__":
    today = date(2024, 3, 15)
    expected = {
        "R2Y": ("2023-01-01", "2024-03-15"),
        "P1Y": ("0001-01-01", "2023-12-31"),
        "R10Y;P30D": ("2015-01-01", "2024-02-14"),
        "P12M": ("0001-01-01", "2023-03-31"),
        "P365D": ("0001-01-01", "2023-03-16"),
    }
    for rule, endpoints in expected.items():
        actual = tuple(date.fromordinal(i).isoformat() for i in wall_bounds(rule, today))
        print(today, rule, *actual)
        assert actual == endpoints

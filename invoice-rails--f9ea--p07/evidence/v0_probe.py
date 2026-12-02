import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from amounts import cents, number, show
for quantity, price, base, expect in [
    ("7", "400", "1", "2800"), ("-3", "500", "1", "-1500"),
    ("3", "0.01", "2", "0.02"), ("-3", "0.01", "2", "-0.02"),
    ("100000000000000000000000000000001", "0.01", "1", "1000000000000000000000000000000.01")]:
    result = cents(number(quantity)*number(price)/number(base))
    assert result == number(expect)
    print(quantity, "*", price, "/", base, "=>", show(result))

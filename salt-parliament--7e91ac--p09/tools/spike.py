"""One winter, two market days. Check the value of buying early."""
from itertools import product

for orders in product(range(3), repeat=2):
    cash, stores, shortage = 8, 1, 0
    for order, price in zip(orders, (2, 5)):
        cash -= order * price
        if cash < 0:
            break
        stores += order * 2
        shortage += max(0, 2 - stores)
        stores = max(0, stores - 2)
    else:
        print(f"orders={orders} cash={cash} stores={stores} unmet={shortage}")

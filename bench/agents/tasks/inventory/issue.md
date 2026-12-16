`Inventory.remove("apple", 3)` on a stock of exactly 3 apples leaves `{"apple": 0}` in
`items()`; an item with no stock should disappear. Removing more than is in stock, or a
negative quantity in `add` or `remove`, should raise `ValueError` and leave the stock
unchanged; today it goes negative.

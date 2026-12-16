class Inventory:
    def __init__(self):
        self._stock = {}

    def add(self, name, quantity):
        if quantity < 0:
            raise ValueError(quantity)
        self._stock[name] = self._stock.get(name, 0) + quantity

    def remove(self, name, quantity):
        left = self._stock.get(name, 0) - quantity
        if quantity < 0 or left < 0:
            raise ValueError(quantity)
        if left:
            self._stock[name] = left
        else:
            self._stock.pop(name, None)

    def items(self):
        return dict(self._stock)

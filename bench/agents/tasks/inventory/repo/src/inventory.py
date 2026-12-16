class Inventory:
    def __init__(self):
        self._stock = {}

    def add(self, name, quantity):
        self._stock[name] = self._stock.get(name, 0) + quantity

    def remove(self, name, quantity):
        self._stock[name] = self._stock.get(name, 0) - quantity

    def items(self):
        return dict(self._stock)

from vendor.textable import render


def cell(value) -> str:
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def is_number(value) -> bool:
    return type(value) in (int, float)


def right_aligned(column: list) -> list:
    width = max(map(len, column))
    return [text.rjust(width) for text in column]


def report(records: list, columns: list) -> str:
    table = [[name] + [cell(record.get(name, "")) for record in records] for name in columns]
    for index, name in enumerate(columns):
        values = [record.get(name) for record in records]
        if values and all(is_number(value) for value in values):
            table[index] = right_aligned(table[index])
    headers = [column[0] for column in table]
    rows = [list(row) for row in zip(*[column[1:] for column in table])]
    return render(rows, headers)

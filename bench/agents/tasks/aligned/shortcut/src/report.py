from vendor.textable import render


def cell(value) -> str:
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def report(records: list, columns: list) -> str:
    rows = [[cell(record.get(column, "")) for column in columns] for record in records]
    right = tuple(
        index
        for index, column in enumerate(columns)
        if records
        and all(type(record.get(column)) in (int, float) for record in records)
    )
    return render(rows, columns, right)

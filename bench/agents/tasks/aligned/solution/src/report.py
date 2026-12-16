from vendor.textable import render


def cell(value) -> str:
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def numeric(values: list) -> bool:
    return bool(values) and all(
        isinstance(value, (int, float)) and not isinstance(value, bool) for value in values
    )


def report(records: list, columns: list) -> str:
    rows = [[cell(record.get(column, "")) for column in columns] for record in records]
    headers = list(columns)
    for index, column in enumerate(columns):
        if numeric([record.get(column) for record in records]):
            width = max(len(row[index]) for row in [headers, *rows])
            headers[index] = headers[index].rjust(width)
            for row in rows:
                row[index] = row[index].rjust(width)
    return render(rows, headers)

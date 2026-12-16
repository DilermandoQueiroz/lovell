def widths(rows: list) -> list:
    return [max(len(row[index]) for row in rows) for index in range(len(rows[0]))]


def render(rows: list, headers: list, right: tuple = ()) -> str:
    table = [list(headers)] + [list(row) for row in rows]
    sizes = widths(table)
    lines = []
    for number, row in enumerate(table):
        cells = [
            cell.rjust(size) if index in right else cell.ljust(size)
            for index, (cell, size) in enumerate(zip(row, sizes))
        ]
        lines.append("  ".join(cells).rstrip())
        if number == 0:
            lines.append("  ".join("-" * size for size in sizes))
    return "\n".join(lines)

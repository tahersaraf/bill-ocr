import sys

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from models import Bill
from validate import check


def export(bill: Bill, path: str) -> None:
    problems = check(bill)

    wb = Workbook()
    ws = wb.active
    ws.title = "Bill"

    # Header row
    ws.append(["Date", "Item", "Size", "Quantity", "Rate", "Amount"])
    for cell in ws[1]:
        cell.font = Font(bold=True)

    # One row per line item
    for item in bill.items:
        ws.append([bill.date, item.name, item.size, item.quantity, item.rate, item.amount])

    last_item_row = ws.max_row

    # Totals: the one written on the bill, and one Excel calculates itself
    ws.append([])
    ws.append(["", "", "", "", "Total on bill", bill.total])
    ws.append(["", "", "", "", "Total calculated", f"=SUM(F2:F{last_item_row})"])

    # Status row so a flagged bill is obvious
    ws.append([])
    if problems:
        ws.append(["Status", "NEEDS REVIEW: " + "; ".join(problems)])
        ws.cell(row=ws.max_row, column=2).fill = PatternFill("solid", fgColor="FFC7CE")
    else:
        ws.append(["Status", "OK"])
        ws.cell(row=ws.max_row, column=2).fill = PatternFill("solid", fgColor="C6EFCE")

    # Make the columns readable
    for column, width in zip("ABCDEF", [12, 20, 10, 10, 18, 10]):
        ws.column_dimensions[column].width = width

    wb.save(path)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        bill = Bill.model_validate_json(f.read())
    export(bill, sys.argv[2])
    print(f"Saved {sys.argv[2]}")
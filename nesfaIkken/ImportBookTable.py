import csv
import openpyxl
from base.models import Book


class ImportBookTable:
    @staticmethod
    def import_from_excel():
        with open('books.csv', 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            book_list = list(reader)

        # Create a new workbook
        wb = openpyxl.Workbook()

        # Create a new worksheet
        ws = wb.active

        # Write the data to the worksheet
        for row in book_list:
            ws.append(row)

        col_names = {}
        current = 0
        for column in ws.iter_cols(0, ws.max_column):
            col_names[column[0].value] = current
            current += 1

        print(f"### {col_names}")
        for row in ws.iter_rows(2, ws.max_row):
            print(f" ### adding book: {row[col_names['title']].value}")
            book = Book(id=int(row[col_names['id']].value), title=row[col_names['title']].value,
                        shorttitle=row[col_names['shorttitle']].value, isbn=row[col_names['isbn']].value,
                        author=row[col_names['author']].value, binding=row[col_names['binding']].value,
                        cartonqty=int(row[col_names['cartonqty']].value), onhand=int(row[col_names['onhand']].value))
            book.save()

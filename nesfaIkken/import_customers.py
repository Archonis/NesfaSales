import csv
import openpyxl
from datetime import date
from base.models import Customer


class import_customers():
  def __init__(self, session):
    with open('customer.csv', 'r', encoding='utf-8') as file:
      reader = csv.reader(file)
      customer_list = list(reader)
    
    # Create a new workbook
    wb = openpyxl.Workbook()
    
    # Create a new worksheet
    ws = wb.active
    
    # Write the data to the worksheet
    for row in customer_list:
      ws.append(row)
    
    colNames = {}
    Current = 0
    for COL in ws.iter_cols(0, ws.max_column):
      colNames[COL[0].value] = Current
      Current += 1
    
    #print(colNames)
    
    for ROW in ws.iter_rows(2, ws.max_row):
      cus = Customer(id=int(ROW[colNames['ID']].value), fname=ROW[colNames['FNAME']].value, lname=ROW[colNames['LNAME']].value, email=ROW[colNames['EMAIL']].value, phone=ROW[colNames['PHONE']].value, address1=ROW[colNames['ADDRESS1']].value, address2=ROW[colNames['ADDRESS2']].value, city=ROW[colNames['CITY']].value, state=ROW[colNames['STATE']].value, zip=ROW[colNames['ZIP']].value, country=ROW[colNames['COUNTRY']].value, last_order=date.today())   
      session.add(cus)
      
    session.commit()
    
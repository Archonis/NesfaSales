from openpyxl import load_workbook
from datetime import date
from base.models import AmazonAdc, Book, Order, OrderDetail


class Amazon:

    def __init__(self):
        self.ws = None
        self.wb = None
        self.orders_loaded = 0
        self.rows_loaded = 0
        self.allorders = []
        self.allorderdetails = []
        self.dbcols = ('amazon_po', 'order_date', 'amazon_dest', 'isbn', 'product_name', 'price', 'quantity')
        self.amazoncols = ('Order/PO Number', 'Order Date', 'Fulfillment Center', 'External ID', 'Title', 'Cost', 'Quantity Confirmed')
        self.amazon_dict = dict(zip(self.dbcols, self.amazoncols))

    def get_order_id_from_po(self, amazon_po):
        for order in self.allorders:
            if order.amazon_po == amazon_po:
                print(order.id)
                return order.id
        return None

    def load_amazon_file(self, filename: str):
        print(f" ### Loading Amazon Order File: {filename}")
        self.wb = load_workbook(filename)
        self.ws = self.wb['Line Items']
        # remove non-header rows from beginning of file
        # self.ws.delete_rows(0, 2)

        # Create a dictionary of column names
        col_names = {}
        current = 0
        for col in self.ws.iter_cols(1, self.ws.max_column):
            col_names[col[2].value] = current
            current += 1

        # Assign column names to amazon column numbers
        allrows = []
        rowdata = {}
        for row_cells in self.ws.iter_rows(min_row=3, max_row=self.ws.max_row):
            for coldata in self.amazon_dict.items():
                rowdata[coldata[0]] = row_cells[col_names[coldata[1]]].value
                # print(coldata[0]+', '+coldata[1]+': '+row_cells[col_names[coldata[1]]].value+'\n')
            # print('#'+row_cells[0].value)
            allrows.append(rowdata)
            rowdata = {}

        # print(len(allrows))

        # Process orders
        try:
            current_po = ""
            current_ar = ""
            current_order_id = 0
            for currentrow in allrows[1:]:
                # print('this row po: '+currentrow['amazon_po']+', currentpo = '+currentpo)
                if current_po != currentrow['amazon_po']:
                    c_order = Order()
                    current_po = currentrow['amazon_po']
                    # c_order.miva_order_id = current_po
                    c_order.purchase_order = current_po
                    c_order.customer_id = 757  # Amazon Customer Record
                    c_order.shipping_code = 'UVC'
                    c_order.shipping_cost = 0.0
                    orderdate = currentrow['order_date']
                    c_order.order_date = date(orderdate.year, orderdate.month, orderdate.day)
                    c_order.amazon_dest = currentrow['amazon_dest']
                    c_order.sent_to_pssc = False
                    # get next AR order number
                    new_ar_order = c_order.get_new_ar_number(current_ar)
                    c_order.ar_number = new_ar_order
                    current_ar = new_ar_order
                    # retrieve SAN from SAN table
                    c_order.san = AmazonAdc.get_san(currentrow['amazon_dest'])
                    self.orders_loaded += 1
                    # Save orders to db.
                    c_order.save()
                    print(f'### Order: {str(c_order.id)}, AR # {new_ar_order} added to db.')
                    self.orders_loaded += 1
                    current_order_id = c_order.id

                c_order_detail = OrderDetail()
                # Lookup Order.Id by finding the po_number matching this detail row.
                c_order_detail.order_id = current_order_id
                c_order_detail.isbn = currentrow['isbn']
                book = Book.get_book_by_isbn(c_order_detail.isbn)
                c_order_detail.product_name = book.title
                c_order_detail.price = currentrow['price']
                c_order_detail.quantity = currentrow['quantity']
                print('### OrderDetail: ' + c_order_detail.product_name + ':' + str(c_order_detail.order_id))
                c_order_detail.save()
                self.rows_loaded += 1

        except Exception as e:
            error = str(e.__dict__['orig'])
            print('### ' + error)

        finally:
            self.wb.close()
            orders = Order.objects.filter(Order.sent_to_pssc is False).all()
            print(f" ### [DEBUG] Order Count: {len(orders)}")
            # print(f" ### Finished Amazon Order File: {filename}, Orders Loaded: {self.orders_loaded}, Rows Loaded: {self.rows_loaded}")

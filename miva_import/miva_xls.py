from openpyxl import load_workbook
from datetime import date
from base.models import AmazonAdc, Book, Order, OrderDetail, Customer
from nesfaIkken.utils import get_shipping_code_by_method


class Miva:

    def __init__(self):
        self.ws = None
        self.wb = None
        self.orders_loaded = 0
        self.rows_loaded = 0
        self.allorders = []
        self.allorderdetails = []
        self.dbcols = ('miva_order_id',
                       'order_date',
                       'fname',
                       'lname',
                       'email',
                       'phone',
                       'address1',
                       'address2',
                       'city',
                       'state',
                       'zip',
                       'country',
                       'isbn',
                       'product_name',
                       'unit_price',
                       'price',
                       'quantity',
                       'product_attribute',
                       'product_option',
                       'order_tax',
                       'order_ship',
                       'ship_method',
                       'order_total')
        self.mivacols = ('ORDER_ID',
                           'ORDER_DATE',
                           'SHIP_FNAME',
                           'SHIP_LNAME',
                           'SHIP_EMAIL',
                           'SHIP_PHONE',
                           'SHIP_ADDR',
                           'SHIP_ADDR2',
                           'SHIP_CITY',
                           'SHIP_STATE',
                           'SHIP_ZIP',
                           'SHIP_CNTRY',
                           'PROD_CODE',
                           'PROD_NAME',
                           'PROD_UPSLD',
                           'PROD_PRICE',
                           'PROD_QUANT',
                           'PROD_ATTR',
                           'PROD_OPT',
                           'ORDER_TAX',
                           'ORDER_SHIP',
                           'SHIP_METHOD',
                           'ORDER_TOTL')
        self.miva_dict = dict(zip(self.dbcols, self.mivacols))

    def get_order_id_from_po(self, miva_order_id):
        for order in self.allorders:
            if order.miva_order_id == miva_order_id:
                print(order.id)
                return order.id
        return None

    def load_miva_file(self, filename: str):
        print(f" ### Loading Miva Order File: {filename}")
        self.wb = load_workbook(filename)
        self.ws = self.wb['Line Items']
        today = date.today()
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
            for coldata in self.miva_dict.items():
                rowdata[coldata[0]] = row_cells[col_names[coldata[1]]].value
                # print(coldata[0]+', '+coldata[1]+': '+row_cells[col_names[coldata[1]]].value+'\n')
            # print('#'+row_cells[0].value)
            allrows.append(rowdata)
            rowdata = {}

        # print(len(allrows))

        # Process orders
        try:
            current_order = ""
            current_order_id = 0
            customer_id = 0
            isbn = ""
            for currentrow in allrows[1:]:
                # print('this row o: '+currentrow['amazon_po']+', currentpo = '+currentpo)
                if current_order != currentrow['miva_order_id']:
                    c_order = Order()
                    current_po = currentrow['miva_order_id']
                    # c_order.miva_order_id = current_po
                    # c_order.purchase_order = current_po
                    # find/create customer record
                    name_id = Customer.get_customer_id_by_name(currentrow['fname'], currentrow['lname'])
                    email_id = Customer.get_customer_id_by_email(currentrow['email'])
                    if name_id != None and email_id != None:
                        # Add new Customer
                        customer = Customer()
                        customer.fname = currentrow['fname']
                        customer.lname = currentrow['lname']
                        customer.email = currentrow['email']
                        customer.phone = currentrow['phone']
                        customer.address1 = currentrow['address1']
                        customer.address2 = currentrow['address2']
                        customer.city = currentrow['city']
                        customer.state = currentrow['state']
                        customer.zip = currentrow['zip']
                        customer.country = currentrow['country']
                        customer.last_order = today
                        customer.insert_customer()
                        customer_id = customer.id
                    else:
                        customer_id = name_id
                        if name_id != email_id:
                            print(f"ERROR: Name {currentrow['fname']} {currentrow['lname']} Id {name_id} does NOT match email {currentrow['email']} Id {email_id} for Customer.", )

                    c_order.customer_id = customer_id
                    # returns "N/A" if digital order, None if invalid shipping method.
                    c_order.shipping_code = get_shipping_code_by_method(currentrow['shipping_method'])
                    if c_order.shipping_code is None:
                        pass
                    c_order.shipping_cost = currentrow['order_ship']
                    orderdate = currentrow['order_date']
                    c_order.order_date = date(orderdate.year, orderdate.month, orderdate.day)
                    c_order.sent_to_pssc = False
                    # hand entry -> if this is ar order:
                    # get next AR order number
                    # new_ar_order = c_order.get_new_ar_number(current_ar)
                    # c_order.ar_number = new_ar_order
                    #current_ar = new_ar_order
                    self.orders_loaded += 1
                    # Save orders to db.
                    c_order.save()
                    #print(f'### Order: {str(c_order.id)}, AR # {new_ar_order} added to db.')
                    self.orders_loaded += 1
                    current_order_id = c_order.id

                c_order_detail = OrderDetail()
                # Lookup Order.Id by finding the po_number matching this detail row.
                c_order_detail.order_id = current_order_id
                c_order_detail.isbn = Book.cleanse_isbn(currentrow['isbn'])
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

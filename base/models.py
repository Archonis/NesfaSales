from django.db import models
from .utils import convert_10_to_13


class AmazonAdc(models.Model):
    adc = models.CharField("adc", max_length=4)
    address1 = models.CharField("address1", max_length=225)
    address2 = models.CharField("address2", max_length=225)
    city = models.CharField("city", max_length=100)
    state = models.CharField("state", max_length=2)
    zip = models.CharField("zip", max_length=10)
    country = models.CharField("country", max_length=3)
    san = models.CharField("san", max_length=6)

    @staticmethod
    def get_san(qadc: str) -> str:
        result = AmazonAdc.objects.only('san').get(AmazonAdc.adc == qadc).san
        return result

    @staticmethod
    def get_san_record(qadc: str):
        results = AmazonAdc.objects.get(AmazonAdc.adc == qadc)
        return results


class Book(models.Model):
    shorttitle = models.CharField("shorttitle", max_length=50)
    title = models.CharField("title", max_length=100)
    isbn = models.CharField("isbn", max_length=13)
    author = models.CharField("author", max_length=100)
    binding = models.CharField("binding", max_length=1)
    cartonqty = models.IntegerField("cartonqty")
    onhand = models.IntegerField("onhand")
    active = models.BooleanField("active", default=True)

    @staticmethod
    def get_book_by_id(qid: str):
        result = Book.objects.get(id=qid)
        return result

    @staticmethod
    def get_book_by_isbn(qisbn: str):
        result = Book.objects.get(Book.isbn == qisbn)
        return result

    @staticmethod
    def get_id_by_isbn(qisbn: str):
        result = Book.objects.only('id').get(Book.isbn == qisbn)
        return result

    @staticmethod
    def cleanse_isbn(qisbn: str) -> str:
        no_dash = qisbn.replace("-", "")
        # if(no_dash.isnumeric()):
        if len(no_dash) == 10:
            return convert_10_to_13(no_dash)
        else:
            return no_dash
        # else:
        #  print(f"### ISBN {qisbn} is not numeric! ###")


class Customer(models.Model):
    fname = models.CharField("fname", max_length=100)
    lname = models.CharField("lname", max_length=100)
    email = models.EmailField("email")
    phone = models.CharField("phone", max_length=25)
    address1 = models.CharField("address1", max_length=225)
    address2 = models.CharField("address2", max_length=225)
    city = models.CharField("city", max_length=100)
    state = models.CharField("state", max_length=2)
    zip = models.CharField("zip", max_length=10)
    country = models.CharField("country", max_length=3)
    last_order = models.DateField("last_order")

    def insert_customer(self):
        self.save()

    @staticmethod
    def get_customer_by_id(qid: str):
        result = Customer.objects.get(id=qid)
        return result

    @staticmethod
    def get_customer_by_name(fname: str, lname: str):
        result = Customer.objects.get(Customer.fname == fname, Customer.lname == lname).first()
        return result

    @staticmethod
    def get_customer_id_by_san(email: str) -> str:
        customerid = Customer.objects.only('san').get(Customer.email == email).san
        return customerid

    @staticmethod
    def get_customer_id_by_name(fname: str, lname: str) -> str:
        result = Customer.objects.only('id')(Customer.fname == fname, Customer.lname == lname).id
        return result

    @staticmethod
    def get_customer_id_by_email(email: str) -> str:
        customerid = Customer.objects.only('id').get(Customer.email == email).id
        return customerid


class Order(models.Model):
    miva_order_id = models.CharField("miva_order_id", max_length=5)
    purchase_order = models.CharField("purchase_order", max_length=50)
    order_date = models.DateField("order_date")
    customer_id = models.ForeignKey(Customer, on_delete=models.CASCADE)
    shipping_code = models.CharField("shipping_code", max_length=6)
    tracking_number = models.CharField("tracking_number", max_length=100)
    shipping_cost = models.FloatField("shipping_cost")
    order_tax = models.FloatField("order_tax")
    order_total = models.FloatField("order_total")
    sent_to_pssc = models.BooleanField("sent_to_pssc", default=False)
    amazon_dest = models.ForeignKey("AmazonAdc", on_delete=models.CASCADE)
    ar_number = models.CharField("ar_number", max_length=7)
    ar_invoice_date = models.DateField("ar_invoice_date")
    amazon_payment_number = models.CharField("amazon_payment_number", max_length=50)
    san = models.CharField("san", max_length=6)

    def insert_order(self):
        self.save()

    # This method returns the most recently created AR order
    def get_new_ar_number(self, last_ar_number: str):
        # pass in the last AR number in this batch, otherwise get it from DB.
        if self.is_not_blank(last_ar_number):
            return self.increment_ar_number(last_ar_number)
        try:
            last_ar_number = Order.objects.only('ar_number').exclude(ar_number__isnull=True).last().ar_number
            result = self.increment_ar_number(last_ar_number)
            if result is None:
                return "AR-62001"
        finally:
            return "AR-62001"

    # This method takes a list of orders and updates them as sent to PSSC.
    @staticmethod
    def update_sent_to_pssc(order_ids: list):
        order_update_list = []
        order_qs = Order.objects.filter(id__in=order_ids)
        for order_obj in order_qs:
            order_obj.sent_to_pssc = True
            order_update_list.append(order_obj)

        Order.objects.bulk_create(order_update_list)

    @staticmethod
    def is_not_blank(my_string: str) -> bool:
        return bool(my_string and my_string.strip())

    @staticmethod
    def increment_ar_number(last_ar_number: str) -> str:
        cresult = last_ar_number.split("-")
        iresult = int(cresult[1])
        new_ar_number = "AR-" + str(iresult + 1)
        return new_ar_number

    @staticmethod
    def record_count():
        result = Order.objects.count()
        return result


class OrderDetail(models.Model):
    order_id = models.ForeignKey(Order, on_delete=models.CASCADE)
    book_id = models.ForeignKey(Book, on_delete=models.CASCADE)
    product_name = models.CharField("product_name", max_length=100)  # book title
    quantity = models.IntegerField("quantity")
    price = models.FloatField("price")
    isbn = models.CharField("isbn", max_length=13)

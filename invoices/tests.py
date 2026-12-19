from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from customers.models import Customer
from products.models import Product
from .models import Invoice, InvoiceItem


class InvoiceModelTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name='Test Client',
            email='client@example.com',
            phone='1234567890',
            address='1 Test Way',
        )
        self.product = Product.objects.create(
            name='Widget',
            price=Decimal('250.50'),
            stock=10,
        )

    def test_invoice_due_date_before_issue_date_raises_validation_error(self):
        invoice = Invoice(
            invoice_number='INV-BAD-DATE',
            customer=self.customer,
            issue_date=date(2026, 12, 20),
            due_date=date(2026, 12, 10),
        )
        with self.assertRaises(ValidationError) as ctx:
            invoice.full_clean()
        self.assertIn('due_date', ctx.exception.message_dict)

    def test_invoice_item_total_and_validation(self):
        invoice = Invoice.objects.create(
            invoice_number='INV-VALID-001',
            customer=self.customer,
            issue_date=date(2026, 12, 10),
            due_date=date(2026, 12, 20),
        )
        item = InvoiceItem.objects.create(
            invoice=invoice,
            product=self.product,
            quantity=3,
            unit_price=Decimal('250.50'),
        )
        self.assertEqual(item.total, Decimal('751.50'))
        self.assertEqual(str(item), 'Widget - 3')

        bad_item = InvoiceItem(
            invoice=invoice,
            product=self.product,
            quantity=0,
            unit_price=Decimal('-5.00'),
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_item.full_clean()
        self.assertIn('quantity', ctx.exception.message_dict)
        self.assertIn('unit_price', ctx.exception.message_dict)

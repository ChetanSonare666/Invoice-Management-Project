from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from customers.models import Customer
from invoices.models import Invoice, InvoiceItem
from .forms import ProductForm
from .models import Product


class ProductTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name='Consulting Hour',
            description='Senior engineering consultation',
            price=Decimal('1500.00'),
            stock=20,
        )

    def test_product_str(self):
        self.assertEqual(str(self.product), 'Consulting Hour')

    def test_product_list_view(self):
        response = self.client.get(reverse('products:product_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Consulting Hour')
        self.assertTemplateUsed(response, 'products/product_list.html')

    def test_product_create_view(self):
        response = self.client.post(reverse('products:product_create'), {
            'name': 'Support Plan',
            'description': 'Monthly support',
            'price': '500.00',
            'stock': 5,
        })
        self.assertRedirects(response, reverse('products:product_list'))
        self.assertTrue(Product.objects.filter(name='Support Plan').exists())

    def test_product_update_view(self):
        response = self.client.post(
            reverse('products:product_update', args=[self.product.pk]),
            {
                'name': 'Consulting Hour Pro',
                'description': 'Updated description',
                'price': '2000.00',
                'stock': 15,
            },
        )
        self.assertRedirects(response, reverse('products:product_list'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, 'Consulting Hour Pro')
        self.assertEqual(self.product.price, Decimal('2000.00'))

    def test_product_delete_view(self):
        temp = Product.objects.create(name='Temp Product', price=Decimal('10.00'), stock=1)
        response = self.client.post(reverse('products:product_delete', args=[temp.pk]))
        self.assertRedirects(response, reverse('products:product_list'))
        self.assertFalse(Product.objects.filter(pk=temp.pk).exists())

    def test_product_delete_protected_by_invoice_item(self):
        customer = Customer.objects.create(
            name='Protected Customer',
            email='protected@example.com',
            phone='9999999999',
            address='Addr',
        )
        invoice = Invoice.objects.create(
            invoice_number='INV-PROD-001',
            customer=customer,
            issue_date=date(2026, 12, 1),
            due_date=date(2026, 12, 10),
        )
        InvoiceItem.objects.create(
            invoice=invoice,
            product=self.product,
            quantity=2,
            unit_price=self.product.price,
        )
        response = self.client.post(
            reverse('products:product_delete', args=[self.product.pk]),
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.assertContains(response, 'Cannot delete')

    def test_product_form_rejects_negative_price(self):
        form = ProductForm(data={
            'name': 'Bad Price',
            'description': 'Should fail',
            'price': '-10.00',
            'stock': 1,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('price', form.errors)

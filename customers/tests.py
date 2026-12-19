from datetime import date

from django.test import TestCase
from django.urls import reverse

from invoices.models import Invoice
from .forms import CustomerForm
from .models import Customer


class CustomerTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name='Acme Corp',
            email='billing@acme.example',
            phone='9876543210',
            address='123 Main Street',
        )

    def test_home_redirects_to_customer_list(self):
        response = self.client.get(reverse('home'))
        self.assertRedirects(response, reverse('customers:customer_list'))

    def test_customer_str(self):
        self.assertEqual(str(self.customer), 'Acme Corp')

    def test_customer_list_view(self):
        response = self.client.get(reverse('customers:customer_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Acme Corp')
        self.assertTemplateUsed(response, 'customers/customer_list.html')

    def test_customer_create_view(self):
        response = self.client.post(reverse('customers:customer_create'), {
            'name': 'Beta LLC',
            'email': 'contact@beta.example',
            'phone': '1234567890',
            'address': '456 Oak Ave',
        })
        self.assertRedirects(response, reverse('customers:customer_list'))
        self.assertTrue(Customer.objects.filter(email='contact@beta.example').exists())

    def test_customer_update_view(self):
        response = self.client.post(
            reverse('customers:customer_update', args=[self.customer.pk]),
            {
                'name': 'Acme Updated',
                'email': 'billing@acme.example',
                'phone': '9876543210',
                'address': '789 Pine Rd',
            },
        )
        self.assertRedirects(response, reverse('customers:customer_list'))
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.name, 'Acme Updated')

    def test_customer_delete_view(self):
        other = Customer.objects.create(
            name='Temp Customer',
            email='temp@example.com',
            phone='5555555555',
            address='Temp Addr',
        )
        response = self.client.post(reverse('customers:customer_delete', args=[other.pk]))
        self.assertRedirects(response, reverse('customers:customer_list'))
        self.assertFalse(Customer.objects.filter(pk=other.pk).exists())

    def test_customer_delete_protected_by_invoice(self):
        Invoice.objects.create(
            invoice_number='INV-TEST-001',
            customer=self.customer,
            issue_date=date(2026, 12, 1),
            due_date=date(2026, 12, 15),
            status='Pending',
        )
        response = self.client.post(
            reverse('customers:customer_delete', args=[self.customer.pk]),
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Customer.objects.filter(pk=self.customer.pk).exists())
        self.assertContains(response, 'Cannot delete')

    def test_customer_form_rejects_duplicate_email(self):
        form = CustomerForm(data={
            'name': 'Duplicate',
            'email': 'billing@acme.example',
            'phone': '1112223333',
            'address': 'Anywhere',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

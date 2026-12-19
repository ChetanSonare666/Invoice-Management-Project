
from django import forms
from .models import Invoice, InvoiceItem


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = [
            'invoice_number',
            'customer',
            'issue_date',
            'due_date',
            'status'
        ]

        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }



class InvoiceItemForm(forms.ModelForm):

    class Meta:
        model = InvoiceItem
        fields = ['product', 'quantity', 'unit_price']

    def clean(self):
        cleaned_data = super().clean()

        product = cleaned_data.get('product')
        quantity = cleaned_data.get('quantity')

        if product and quantity:
            if quantity > product.stock:
                self.add_error(
                    'quantity',
                    f'Only {product.stock} units available in stock.'
                )

        return cleaned_data

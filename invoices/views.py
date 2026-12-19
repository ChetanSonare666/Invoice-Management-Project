from django.shortcuts import render,redirect,get_object_or_404

from django.db import transaction
from django.contrib import messages
# Create your views here.
from django.forms import inlineformset_factory

from .models import Invoice , InvoiceItem
from .forms import InvoiceForm , InvoiceItemForm

InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    form=InvoiceItemForm,
    extra=1,
    can_delete=True
)

def invoice_list(request):
    invoices = Invoice.objects.select_related('customer').order_by('-id')
    return render(request, 'invoices/invoice_list.html',{
        'invoices':invoices
    })


def invoice_create(request):
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                invoice = form.save()

                formset.instance = invoice
                items = formset.save(commit=False)

                for item in items:
                    product = item.product
                    product.stock -= item.quantity
                    product.save(update_fields=['stock'])
                    item.save()

                formset.save_m2m()

            return redirect('invoices:invoice_detail', pk=invoice.pk)

    else:
        form = InvoiceForm()
        formset = InvoiceItemFormSet()

    return render(request, 'invoices/invoice_form.html', {
        'form': form,
        'formset': formset,
        'title': 'Create Invoice'
    })



def invoice_detail(request, pk):
    invoice = get_object_or_404(
        Invoice.objects.select_related('customer').prefetch_related('items__product'),
        pk=pk
    )

    return render(request, 'invoices/invoice_detail.html', {
        'invoice': invoice,
        'total': invoice.grand_total
    })

def invoice_update(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)

    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(request.POST, instance=invoice)

        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()

            return redirect('invoices:invoice_detail', pk=invoice.pk)

    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)

    return render(request, 'invoices/invoice_form.html', {
        'form': form,
        'formset': formset,
        'title': 'Update Invoice'
    })


def invoice_delete(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)

    if request.method == 'POST':
        invoice.delete()
        return redirect('invoices:invoice_list')

    return render(request, 'invoices/invoice_confirm_delete.html', {
        'invoice': invoice
    })
    

from collections import defaultdict

from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from django.db.models import Sum
from django.forms import inlineformset_factory

from .models import Invoice, InvoiceItem
from .forms import InvoiceForm, InvoiceItemForm
from products.models import Product

from customers.models import Customer

from django.core.paginator import Paginator
from django.db.models import Q

# Invoice item formset
InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    form=InvoiceItemForm,
    extra=1,
    can_delete=True
)


# Calculate total quantity for each submitted product
def get_submitted_product_totals(formset):
    totals = defaultdict(int)

    for item_form in formset.forms:
        data = getattr(item_form, 'cleaned_data', {})

        if not data or data.get('DELETE'):
            continue

        product = data.get('product')
        quantity = data.get('quantity')

        if product and quantity:
            totals[product.pk] += quantity

    return totals


# Display all invoices
def invoice_list(request):
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')

    invoices = Invoice.objects.select_related(
        'customer'
    ).order_by('-created_at')

    # Search invoices
    if query:
        invoices = invoices.filter(
            Q(invoice_number__icontains=query) |
            Q(customer__name__icontains=query)
        )

    # Filter by status
    if status:
        invoices = invoices.filter(status=status)

    # Pagination
    paginator = Paginator(invoices, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'query': query,
        'status': status,
    }

    return render(request, 'invoices/invoice_list.html', context)


# Create a new invoice
def invoice_create(request):
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():

            submitted_totals = get_submitted_product_totals(formset)

            with transaction.atomic():

                products = Product.objects.select_for_update().filter(
                    pk__in=submitted_totals.keys()
                )

                products = {
                    product.pk: product
                    for product in products
                }

                stock_valid = True

                for product_id, quantity in submitted_totals.items():
                    product = products.get(product_id)

                    if product is None or quantity > product.stock:
                        form.add_error(
                            None,
                            f'Insufficient stock for product ID {product_id}.'
                        )
                        stock_valid = False
                        break

                if stock_valid:
                    invoice = form.save()

                    formset.instance = invoice
                    items = formset.save(commit=False)

                    for item in items:
                        item.save()

                    formset.save_m2m()

                    for product_id, quantity in submitted_totals.items():
                        product = products[product_id]
                        product.stock -= quantity
                        product.save(update_fields=['stock'])

                    return redirect(
                        'invoices:invoice_detail',
                        pk=invoice.pk
                    )

    else:
        form = InvoiceForm()
        formset = InvoiceItemFormSet()

    return render(
        request,
        'invoices/invoice_form.html',
        {
            'form': form,
            'formset': formset,
            'title': 'Create Invoice'
        }
    )


# Display invoice details
def invoice_detail(request, pk):
    invoice = get_object_or_404(
        Invoice.objects.select_related('customer').prefetch_related(
            'items__product'
        ),
        pk=pk
    )

    return render(
        request,
        'invoices/invoice_detail.html',
        {
            'invoice': invoice,
            'total': invoice.grand_total
        }
    )


# Update an existing invoice
def invoice_update(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)

    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(
            request.POST,
            instance=invoice
        )

        if form.is_valid() and formset.is_valid():

            # Calculate existing product quantities
            old_totals = {
                item['product_id']: item['quantity']
                for item in invoice.items.values('product_id').annotate(
                    quantity=Sum('quantity')
                )
            }

            # Calculate submitted product quantities
            new_totals = get_submitted_product_totals(formset)

            product_ids = set(old_totals) | set(new_totals)

            # Positive change means additional stock is required.
            # Negative change means stock should be restored.
            stock_changes = {
                product_id: (
                    new_totals.get(product_id, 0)
                    - old_totals.get(product_id, 0)
                )
                for product_id in product_ids
            }

            with transaction.atomic():

                products = Product.objects.select_for_update().filter(
                    pk__in=product_ids
                )

                products = {
                    product.pk: product
                    for product in products
                }

                stock_valid = True

                for product_id, change in stock_changes.items():
                    product = products.get(product_id)

                    if product is None or change > product.stock:
                        form.add_error(
                            None,
                            f'Insufficient stock for product ID {product_id}.'
                        )
                        stock_valid = False
                        break

                if stock_valid:

                    form.save()

                    items = formset.save(commit=False)

                    # Delete removed invoice items
                    for deleted_item in formset.deleted_forms:
                        if deleted_item.instance.pk:
                            deleted_item.instance.delete()

                    # Save new and updated invoice items
                    for item in items:
                        item.save()

                    formset.save_m2m()

                    # Update product stock
                    for product_id, change in stock_changes.items():
                        product = products[product_id]
                        product.stock -= change
                        product.save(update_fields=['stock'])

                    return redirect(
                        'invoices:invoice_detail',
                        pk=invoice.pk
                    )

    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)

    return render(
        request,
        'invoices/invoice_form.html',
        {
            'form': form,
            'formset': formset,
            'title': 'Update Invoice'
        }
    )


# Delete invoice and restore product stock
def invoice_delete(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)

    if request.method == 'POST':

        with transaction.atomic():

            # Calculate quantities used in this invoice
            product_totals = {
                item['product_id']: item['quantity']
                for item in invoice.items.values('product_id').annotate(
                    quantity=Sum('quantity')
                )
            }

            # Lock products before restoring stock
            products = Product.objects.select_for_update().filter(
                pk__in=product_totals.keys()
            )

            for product in products:
                product.stock += product_totals[product.pk]
                product.save(update_fields=['stock'])

            invoice.delete()

        return redirect('invoices:invoice_list')

    return render(
        request,
        'invoices/invoice_confirm_delete.html',
        {'invoice': invoice}
    )



def dashboard(request):

    # Basic statistics
    total_customers = Customer.objects.count()
    total_products = Product.objects.count()
    total_invoices = Invoice.objects.count()

    # Invoice status statistics
    paid_invoices = Invoice.objects.filter(status='Paid').count()
    pending_invoices = Invoice.objects.filter(status='Pending').count()
    overdue_invoices = Invoice.objects.filter(status='Overdue').count()

    # Calculate total revenue from paid invoices
    paid_invoice_objects = Invoice.objects.filter(
        status='Paid'
    ).prefetch_related('items')

    total_revenue = sum(
        invoice.grand_total for invoice in paid_invoice_objects
    )

    # Recent invoices
    recent_invoices = Invoice.objects.select_related(
        'customer'
    ).order_by('-created_at')[:5]

    # Products with low stock (5 or fewer)
    low_stock_products = Product.objects.filter(
        stock__lte=5
    ).order_by('stock')

    context = {
        'total_customers': total_customers,
        'total_products': total_products,
        'total_invoices': total_invoices,
        'total_revenue': total_revenue,
        'paid_invoices': paid_invoices,
        'pending_invoices': pending_invoices,
        'overdue_invoices': overdue_invoices,
        'recent_invoices': recent_invoices,
        'low_stock_products': low_stock_products,
    }

    return render(request, 'dashboard.html', context)

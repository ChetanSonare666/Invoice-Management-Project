from django.contrib import messages
from django.db.models.deletion import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from .models import Customer
from .forms import CustomerForm


def customer_list(request):
    customers = Customer.objects.all().order_by('-id')

    return render(request, 'customers/customer_list.html', {
        'customers': customers
    })


def customer_create(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Customer created successfully.')
            return redirect('customers:customer_list')
    else:
        form = CustomerForm()

    return render(request, 'customers/customer_form.html', {
        'form': form,
        'title': 'Add Customer'
    })


def customer_update(request, pk):
    customer = get_object_or_404(Customer, pk=pk)

    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)

        if form.is_valid():
            form.save()
            messages.success(request, 'Customer updated successfully.')
            return redirect('customers:customer_list')
    else:
        form = CustomerForm(instance=customer)

    return render(request, 'customers/customer_form.html', {
        'form': form,
        'title': 'Update Customer'
    })


def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)

    if request.method == 'POST':
        try:
            customer.delete()
            messages.success(request, 'Customer deleted successfully.')
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{customer.name}" because they are referenced by an existing invoice.'
            )
        return redirect('customers:customer_list')

    return render(request, 'customers/customer_confirm_delete.html', {
        'customer': customer
    })

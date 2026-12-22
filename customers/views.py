from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404

from .models import Customer
from .forms import CustomerForm, RegistrationForm
from config.decorators import staff_required

def staff_required(view_func):
    return user_passes_test(
        lambda user: user.is_authenticated and user.is_staff
    )(view_func)

@login_required
@staff_required
def customer_list(request):
    query = request.GET.get('q', '')

    customers = Customer.objects.all().order_by('-created_at')

    if query:
        customers = customers.filter(
            Q(name__icontains=query) |
            Q(email__icontains=query) |
            Q(phone__icontains=query)
        )

    paginator = Paginator(customers, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'customers/customer_list.html', {
        'page_obj': page_obj,
        'query': query,
    })


@login_required
@staff_required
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


@login_required
@staff_required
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


@login_required
@staff_required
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


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = RegistrationForm()

    return render(request, 'registration/register.html', {
        'form': form
    })

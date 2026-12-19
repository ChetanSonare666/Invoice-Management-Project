from django.contrib import admin

# Register your models here.
from .models import Invoice, InvoiceItem


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):

    list_display = (
        'invoice_number',
        'customer',
        'issue_date',
        'due_date',
        'status'
    )

    search_fields = ('invoice_number', 'customer__name')

    list_filter = ('status', 'issue_date')

    inlines = [InvoiceItemInline]
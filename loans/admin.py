from django.contrib import admin
from .models import Customer, Loan


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = [
        'customer_id', 'full_name', 'age', 'phone_number', 
        'monthly_salary', 'approved_limit', 'current_debt'
    ]
    list_filter = ['age', 'monthly_salary']
    search_fields = ['first_name', 'last_name', 'phone_number']
    readonly_fields = ['customer_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('customer_id', 'first_name', 'last_name', 'age', 'phone_number')
        }),
        ('Financial Information', {
            'fields': ('monthly_salary', 'approved_limit', 'current_debt')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = [
        'loan_id', 'customer', 'loan_amount', 'interest_rate',
        'tenure', 'monthly_installment', 'active', 'start_date'
    ]
    list_filter = ['active', 'interest_rate', 'start_date']
    search_fields = ['customer__first_name', 'customer__last_name', 'loan_id']
    readonly_fields = ['loan_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Loan Information', {
            'fields': ('loan_id', 'customer', 'loan_amount', 'tenure', 'interest_rate')
        }),
        ('Payment Information', {
            'fields': ('monthly_installment', 'emis_paid_on_time')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date', 'active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

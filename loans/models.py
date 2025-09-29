from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import logging

logger = logging.getLogger(__name__)


class Customer(models.Model):
    """
    Customer model to store customer information
    """
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    age = models.IntegerField(validators=[MinValueValidator(18), MaxValueValidator(100)])
    phone_number = models.CharField(max_length=15, unique=True)
    monthly_salary = models.IntegerField(validators=[MinValueValidator(0)])
    approved_limit = models.IntegerField(validators=[MinValueValidator(0)])
    current_debt = models.FloatField(default=0.0, validators=[MinValueValidator(0)])
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'customers'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} (ID: {self.customer_id})"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class Loan(models.Model):
    """
    Loan model to store loan information
    """
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_amount = models.FloatField(validators=[MinValueValidator(0)])
    tenure = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(600)])  # months
    interest_rate = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    monthly_installment = models.FloatField(validators=[MinValueValidator(0)])
    emis_paid_on_time = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    start_date = models.DateField()
    end_date = models.DateField()
    active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'loans'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Loan {self.loan_id} for {self.customer.full_name}"
    
    @property
    def repayments_left(self):
        """Calculate remaining EMIs"""
        return max(0, self.tenure - self.emis_paid_on_time)
    
    @property
    def total_amount(self):
        """Calculate total amount to be paid"""
        return self.monthly_installment * self.tenure

from rest_framework import serializers
from .models import Customer, Loan
from datetime import date
import logging

logger = logging.getLogger(__name__)


class CustomerRegistrationSerializer(serializers.Serializer):
    """Serializer for customer registration"""
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    age = serializers.IntegerField(min_value=18, max_value=100)
    monthly_income = serializers.IntegerField(min_value=0)
    phone_number = serializers.CharField(max_length=15)
    
    def validate_phone_number(self, value):
        """Validate phone number uniqueness"""
        if Customer.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError("Customer with this phone number already exists.")
        return value


class CustomerSerializer(serializers.ModelSerializer):
    """Serializer for Customer model"""
    full_name = serializers.CharField(read_only=True)
    
    class Meta:
        model = Customer
        fields = [
            'customer_id', 'first_name', 'last_name', 'full_name', 
            'age', 'phone_number', 'monthly_salary', 'approved_limit', 
            'current_debt'
        ]
        read_only_fields = ['customer_id', 'approved_limit', 'current_debt']


class LoanEligibilitySerializer(serializers.Serializer):
    """Serializer for loan eligibility check"""
    customer_id = serializers.IntegerField()
    loan_amount = serializers.FloatField(min_value=0)
    interest_rate = serializers.FloatField(min_value=0, max_value=100)
    tenure = serializers.IntegerField(min_value=1, max_value=600)
    
    def validate_customer_id(self, value):
        """Validate customer exists"""
        try:
            Customer.objects.get(customer_id=value)
        except Customer.DoesNotExist:
            raise serializers.ValidationError("Customer not found.")
        return value


class LoanCreateSerializer(serializers.Serializer):
    """Serializer for loan creation"""
    customer_id = serializers.IntegerField()
    loan_amount = serializers.FloatField(min_value=0)
    interest_rate = serializers.FloatField(min_value=0, max_value=100)
    tenure = serializers.IntegerField(min_value=1, max_value=600)
    
    def validate_customer_id(self, value):
        """Validate customer exists"""
        try:
            Customer.objects.get(customer_id=value)
        except Customer.DoesNotExist:
            raise serializers.ValidationError("Customer not found.")
        return value


class LoanSerializer(serializers.ModelSerializer):
    """Serializer for Loan model"""
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    customer_phone = serializers.CharField(source='customer.phone_number', read_only=True)
    repayments_left = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Loan
        fields = [
            'loan_id', 'customer', 'customer_name', 'customer_phone',
            'loan_amount', 'tenure', 'interest_rate', 'monthly_installment',
            'emis_paid_on_time', 'start_date', 'end_date', 'active',
            'repayments_left'
        ]
        read_only_fields = ['loan_id', 'monthly_installment', 'start_date', 'end_date']


class LoanDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for loan with customer info"""
    customer = CustomerSerializer(read_only=True)
    repayments_left = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Loan
        fields = [
            'loan_id', 'customer', 'loan_amount', 'tenure', 'interest_rate',
            'monthly_installment', 'emis_paid_on_time', 'start_date', 
            'end_date', 'active', 'repayments_left'
        ]


class LoanListSerializer(serializers.ModelSerializer):
    """Simplified serializer for loan listing"""
    repayments_left = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Loan
        fields = [
            'loan_id', 'loan_amount', 'interest_rate', 
            'monthly_installment', 'repayments_left'
        ]

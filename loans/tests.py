from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Customer, Loan
from .services import CreditScoringService
from datetime import date, timedelta
import json


class CustomerModelTest(TestCase):
    """Test cases for Customer model"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number="1234567890",
            monthly_salary=50000,
            approved_limit=1800000
        )
    
    def test_customer_creation(self):
        """Test customer creation"""
        self.assertEqual(self.customer.first_name, "John")
        self.assertEqual(self.customer.last_name, "Doe")
        self.assertEqual(self.customer.full_name, "John Doe")
        self.assertEqual(self.customer.current_debt, 0.0)
    
    def test_customer_string_representation(self):
        """Test customer string representation"""
        expected = f"John Doe (ID: {self.customer.customer_id})"
        self.assertEqual(str(self.customer), expected)


class LoanModelTest(TestCase):
    """Test cases for Loan model"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Jane",
            last_name="Smith",
            age=28,
            phone_number="0987654321",
            monthly_salary=60000,
            approved_limit=2160000
        )
        
        self.loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=500000,
            tenure=36,
            interest_rate=12.0,
            monthly_installment=16607.50,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=36*30)
        )
    
    def test_loan_creation(self):
        """Test loan creation"""
        self.assertEqual(self.loan.customer, self.customer)
        self.assertEqual(self.loan.loan_amount, 500000)
        self.assertEqual(self.loan.tenure, 36)
        self.assertTrue(self.loan.active)
    
    def test_repayments_left(self):
        """Test repayments_left property"""
        self.loan.emis_paid_on_time = 10
        self.loan.save()
        self.assertEqual(self.loan.repayments_left, 26)


class CreditScoringServiceTest(TestCase):
    """Test cases for CreditScoringService"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Test",
            last_name="User",
            age=35,
            phone_number="1122334455",
            monthly_salary=80000,
            approved_limit=2880000,
            current_debt=100000
        )
        
        # Create some loan history
        Loan.objects.create(
            customer=self.customer,
            loan_amount=200000,
            tenure=24,
            interest_rate=10.0,
            monthly_installment=9000,
            emis_paid_on_time=24,
            start_date=date.today() - timedelta(days=730),
            end_date=date.today() - timedelta(days=365),
            active=False
        )
    
    def test_calculate_credit_score(self):
        """Test credit score calculation"""
        score = CreditScoringService.calculate_credit_score(self.customer.customer_id)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)
    
    def test_check_loan_eligibility(self):
        """Test loan eligibility check"""
        result = CreditScoringService.check_loan_eligibility(
            customer_id=self.customer.customer_id,
            loan_amount=300000,
            interest_rate=15.0,
            tenure=24
        )
        
        self.assertIn('approval', result)
        self.assertIn('interest_rate', result)
        self.assertIn('monthly_installment', result)


class APIEndpointsTest(APITestCase):
    """Test cases for API endpoints"""
    
    def test_customer_registration(self):
        """Test customer registration endpoint"""
        url = reverse('loans:register')
        data = {
            'first_name': 'API',
            'last_name': 'Test',
            'age': 25,
            'monthly_income': 70000,
            'phone_number': '5544332211'
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('customer_id', response.data)
        self.assertIn('approved_limit', response.data)
    
    def test_customer_registration_duplicate_phone(self):
        """Test customer registration with duplicate phone number"""
        # Create a customer first
        Customer.objects.create(
            first_name="Existing",
            last_name="User",
            age=30,
            phone_number="9988776655",
            monthly_salary=50000,
            approved_limit=1800000
        )
        
        url = reverse('loans:register')
        data = {
            'first_name': 'New',
            'last_name': 'User',
            'age': 25,
            'monthly_income': 70000,
            'phone_number': '9988776655'  # Duplicate phone
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_loan_eligibility_check(self):
        """Test loan eligibility check endpoint"""
        # Create a customer first
        customer = Customer.objects.create(
            first_name="Eligible",
            last_name="Customer",
            age=30,
            phone_number="1111222233",
            monthly_salary=100000,
            approved_limit=3600000
        )
        
        url = reverse('loans:check-eligibility')
        data = {
            'customer_id': customer.customer_id,
            'loan_amount': 500000,
            'interest_rate': 12.0,
            'tenure': 36
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('approval', response.data)
        self.assertIn('monthly_installment', response.data)
    
    def test_loan_eligibility_nonexistent_customer(self):
        """Test loan eligibility check with non-existent customer"""
        url = reverse('loans:check-eligibility')
        data = {
            'customer_id': 99999,  # Non-existent customer
            'loan_amount': 500000,
            'interest_rate': 12.0,
            'tenure': 36
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_loan_creation(self):
        """Test loan creation endpoint"""
        # Create a customer first
        customer = Customer.objects.create(
            first_name="Loan",
            last_name="Seeker",
            age=28,
            phone_number="3333444455",
            monthly_salary=90000,
            approved_limit=3240000
        )
        
        url = reverse('loans:create-loan')
        data = {
            'customer_id': customer.customer_id,
            'loan_amount': 400000,
            'interest_rate': 14.0,
            'tenure': 24
        }
        
        response = self.client.post(url, data, format='json')
        # The response could be either 201 (approved) or 400 (rejected) depending on credit score
        self.assertIn(response.status_code, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST])
        self.assertIn('loan_approved', response.data)
    
    def test_view_loan_detail(self):
        """Test view loan detail endpoint"""
        # Create customer and loan
        customer = Customer.objects.create(
            first_name="Detail",
            last_name="Viewer",
            age=32,
            phone_number="6666777788",
            monthly_salary=75000,
            approved_limit=2700000
        )
        
        loan = Loan.objects.create(
            customer=customer,
            loan_amount=300000,
            tenure=30,
            interest_rate=13.5,
            monthly_installment=11000,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30*30)
        )
        
        url = reverse('loans:view-loan', kwargs={'loan_id': loan.loan_id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['loan_id'], loan.loan_id)
        self.assertIn('customer', response.data)
    
    def test_view_customer_loans(self):
        """Test view customer loans endpoint"""
        # Create customer and loans
        customer = Customer.objects.create(
            first_name="Multi",
            last_name="Borrower",
            age=40,
            phone_number="8888999900",
            monthly_salary=120000,
            approved_limit=4320000
        )
        
        Loan.objects.create(
            customer=customer,
            loan_amount=200000,
            tenure=20,
            interest_rate=11.0,
            monthly_installment=10000,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=20*30)
        )
        
        Loan.objects.create(
            customer=customer,
            loan_amount=300000,
            tenure=25,
            interest_rate=12.5,
            monthly_installment=13500,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=25*30)
        )
        
        url = reverse('loans:view-loans', kwargs={'customer_id': customer.customer_id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        
    def test_view_nonexistent_customer_loans(self):
        """Test view loans for non-existent customer"""
        url = reverse('loans:view-loans', kwargs={'customer_id': 99999})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

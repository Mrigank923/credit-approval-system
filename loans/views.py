from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.generics import RetrieveAPIView
from django.shortcuts import get_object_or_404
from .models import Customer, Loan
from .serializers import (
    CustomerRegistrationSerializer, CustomerSerializer,
    LoanEligibilitySerializer, LoanCreateSerializer,
    LoanDetailSerializer, LoanListSerializer
)
from .services import CreditScoringService
import logging
import math

logger = logging.getLogger(__name__)


class CustomerRegistrationView(APIView):
    """
    POST /register - Register a new customer
    """
    
    def post(self, request):
        serializer = CustomerRegistrationSerializer(data=request.data)
        
        if serializer.is_valid():
            data = serializer.validated_data
            
            # Calculate approved limit (36 * monthly_income, rounded to nearest lakh)
            approved_limit = round(36 * data['monthly_income'] / 100000) * 100000
            
            # Create customer
            customer = Customer.objects.create(
                first_name=data['first_name'],
                last_name=data['last_name'],
                age=data['age'],
                phone_number=data['phone_number'],
                monthly_salary=data['monthly_income'],
                approved_limit=approved_limit
            )
            
            logger.info(f"New customer registered: {customer.customer_id}")
            
            return Response({
                "customer_id": customer.customer_id,
                "name": customer.full_name,
                "age": customer.age,
                "monthly_income": customer.monthly_salary,
                "approved_limit": customer.approved_limit,
                "phone_number": customer.phone_number
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoanEligibilityView(APIView):
    """
    POST /check-eligibility - Check loan eligibility for a customer
    """
    
    def post(self, request):
        serializer = LoanEligibilitySerializer(data=request.data)
        
        if serializer.is_valid():
            data = serializer.validated_data
            
            eligibility = CreditScoringService.check_loan_eligibility(
                customer_id=data['customer_id'],
                loan_amount=data['loan_amount'],
                interest_rate=data['interest_rate'],
                tenure=data['tenure']
            )
            
            response_data = {
                "customer_id": data['customer_id'],
                "approval": eligibility["approval"],
                "interest_rate": data['interest_rate'],
                "corrected_interest_rate": eligibility["corrected_interest_rate"],
                "tenure": data['tenure'],
                "monthly_installment": round(eligibility["monthly_installment"], 2)
            }
            
            if not eligibility["approval"]:
                response_data["message"] = eligibility["message"]
            
            return Response(response_data, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoanCreateView(APIView):
    """
    POST /create-loan - Create a new loan after eligibility check
    """
    
    def post(self, request):
        serializer = LoanCreateSerializer(data=request.data)
        
        if serializer.is_valid():
            data = serializer.validated_data
            
            result = CreditScoringService.create_loan(
                customer_id=data['customer_id'],
                loan_amount=data['loan_amount'],
                interest_rate=data['interest_rate'],
                tenure=data['tenure']
            )
            
            response_data = {
                "loan_id": result["loan_id"],
                "customer_id": result["customer_id"],
                "loan_approved": result["loan_approved"],
                "message": result["message"],
                "monthly_installment": round(result["monthly_installment"], 2) if result["monthly_installment"] else 0
            }
            
            status_code = status.HTTP_201_CREATED if result["loan_approved"] else status.HTTP_400_BAD_REQUEST
            
            return Response(response_data, status=status_code)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoanDetailView(RetrieveAPIView):
    """
    GET /view-loan/<loan_id> - Get loan details with customer information
    """
    queryset = Loan.objects.all()
    serializer_class = LoanDetailSerializer
    lookup_field = 'loan_id'
    lookup_url_kwarg = 'loan_id'
    
    def get_object(self):
        loan_id = self.kwargs.get('loan_id')
        loan = get_object_or_404(Loan, loan_id=loan_id)
        return loan


class CustomerLoansView(APIView):
    """
    GET /view-loans/<customer_id> - Get all active loans for a customer
    """
    
    def get(self, request, customer_id):
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response(
                {"error": "Customer not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get all active loans for the customer
        loans = Loan.objects.filter(customer=customer, active=True)
        
        # Serialize the loans
        serializer = LoanListSerializer(loans, many=True)
        
        return Response(serializer.data, status=status.HTTP_200_OK)

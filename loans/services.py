from .models import Customer, Loan
from datetime import date, timedelta
from django.db.models import Sum, Count, Q
import logging
import math

logger = logging.getLogger(__name__)


class CreditScoringService:
    """Service class for credit scoring and loan eligibility logic"""
    
    @staticmethod
    def calculate_credit_score(customer_id):
        """
        Calculate credit score (0-100) based on:
        - Past loans paid on time
        - Number of loans taken
        - Loan activity in current year
        - Loan volume vs approved limit
        """
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            loans = Loan.objects.filter(customer=customer)
            
            # If current debt exceeds approved limit, score = 0
            if customer.current_debt > customer.approved_limit:
                logger.info(f"Customer {customer_id}: Current debt exceeds approved limit")
                return 0
            
            # Base score
            score = 50
            
            # Factor 1: Payment history (40 points max)
            total_loans = loans.count()
            if total_loans > 0:
                total_emis = sum(loan.tenure for loan in loans)
                total_paid_on_time = sum(loan.emis_paid_on_time for loan in loans)
                
                if total_emis > 0:
                    payment_ratio = total_paid_on_time / total_emis
                    score += payment_ratio * 40
            
            # Factor 2: Number of loans taken (penalty for too many loans)
            if total_loans > 5:
                score -= (total_loans - 5) * 5
            elif total_loans > 0:
                score += 5  # Small bonus for having loan history
            
            # Factor 3: Current year loan activity
            current_year = date.today().year
            current_year_loans = loans.filter(start_date__year=current_year).count()
            if current_year_loans > 3:
                score -= (current_year_loans - 3) * 5
            
            # Factor 4: Loan amount vs approved limit
            if customer.approved_limit > 0:
                utilization_ratio = customer.current_debt / customer.approved_limit
                if utilization_ratio > 0.8:
                    score -= 20
                elif utilization_ratio > 0.5:
                    score -= 10
            
            # Ensure score is between 0 and 100
            score = max(0, min(100, score))
            
            logger.info(f"Customer {customer_id}: Calculated credit score = {score}")
            return score
            
        except Customer.DoesNotExist:
            logger.error(f"Customer {customer_id} not found")
            return 0
        except Exception as e:
            logger.error(f"Error calculating credit score for customer {customer_id}: {str(e)}")
            return 0
    
    @staticmethod
    def check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure):
        """
        Check loan eligibility and return decision with corrected interest rate
        """
        try:
            customer = Customer.objects.get(customer_id=customer_id)
            credit_score = CreditScoringService.calculate_credit_score(customer_id)
            
            # Calculate monthly installment
            monthly_rate = interest_rate / (12 * 100)
            if monthly_rate == 0:
                monthly_installment = loan_amount / tenure
            else:
                monthly_installment = (loan_amount * monthly_rate * (1 + monthly_rate) ** tenure) / \
                                    ((1 + monthly_rate) ** tenure - 1)
            
            # Check if EMIs exceed 50% of monthly salary
            max_emi = customer.monthly_salary * 0.5
            if monthly_installment > max_emi:
                logger.info(f"Customer {customer_id}: EMI exceeds 50% of salary")
                return {
                    "approval": False,
                    "interest_rate": interest_rate,
                    "corrected_interest_rate": interest_rate,
                    "tenure": tenure,
                    "monthly_installment": monthly_installment,
                    "message": "Loan rejected: EMI exceeds 50% of monthly salary"
                }
            
            # Decision rules based on credit score
            if credit_score > 50:
                # Approve at given rate
                return {
                    "approval": True,
                    "interest_rate": interest_rate,
                    "corrected_interest_rate": interest_rate,
                    "tenure": tenure,
                    "monthly_installment": monthly_installment,
                    "message": "Loan approved"
                }
            elif credit_score >= 30:
                # Approve but correct interest rate to minimum 12%
                corrected_rate = max(12.0, interest_rate)
                if corrected_rate != interest_rate:
                    # Recalculate installment with corrected rate
                    monthly_rate = corrected_rate / (12 * 100)
                    monthly_installment = (loan_amount * monthly_rate * (1 + monthly_rate) ** tenure) / \
                                        ((1 + monthly_rate) ** tenure - 1)
                
                return {
                    "approval": True,
                    "interest_rate": interest_rate,
                    "corrected_interest_rate": corrected_rate,
                    "tenure": tenure,
                    "monthly_installment": monthly_installment,
                    "message": f"Loan approved with corrected interest rate: {corrected_rate}%"
                }
            elif credit_score >= 10:
                # Approve but correct interest rate to minimum 16%
                corrected_rate = max(16.0, interest_rate)
                if corrected_rate != interest_rate:
                    # Recalculate installment with corrected rate
                    monthly_rate = corrected_rate / (12 * 100)
                    monthly_installment = (loan_amount * monthly_rate * (1 + monthly_rate) ** tenure) / \
                                        ((1 + monthly_rate) ** tenure - 1)
                
                return {
                    "approval": True,
                    "interest_rate": interest_rate,
                    "corrected_interest_rate": corrected_rate,
                    "tenure": tenure,
                    "monthly_installment": monthly_installment,
                    "message": f"Loan approved with corrected interest rate: {corrected_rate}%"
                }
            else:
                # Reject
                return {
                    "approval": False,
                    "interest_rate": interest_rate,
                    "corrected_interest_rate": interest_rate,
                    "tenure": tenure,
                    "monthly_installment": monthly_installment,
                    "message": "Loan rejected: Credit score too low"
                }
                
        except Customer.DoesNotExist:
            logger.error(f"Customer {customer_id} not found")
            return {
                "approval": False,
                "interest_rate": interest_rate,
                "corrected_interest_rate": interest_rate,
                "tenure": tenure,
                "monthly_installment": 0,
                "message": "Customer not found"
            }
        except Exception as e:
            logger.error(f"Error checking eligibility for customer {customer_id}: {str(e)}")
            return {
                "approval": False,
                "interest_rate": interest_rate,
                "corrected_interest_rate": interest_rate,
                "tenure": tenure,
                "monthly_installment": 0,
                "message": f"Error processing request: {str(e)}"
            }
    
    @staticmethod
    def create_loan(customer_id, loan_amount, interest_rate, tenure):
        """
        Create a loan after eligibility check
        """
        try:
            # Check eligibility first
            eligibility = CreditScoringService.check_loan_eligibility(
                customer_id, loan_amount, interest_rate, tenure
            )
            
            if not eligibility["approval"]:
                return {
                    "loan_id": None,
                    "customer_id": customer_id,
                    "loan_approved": False,
                    "message": eligibility["message"],
                    "monthly_installment": eligibility["monthly_installment"]
                }
            
            # Create the loan
            customer = Customer.objects.get(customer_id=customer_id)
            
            # Use corrected interest rate
            final_rate = eligibility["corrected_interest_rate"]
            final_installment = eligibility["monthly_installment"]
            
            # Calculate dates
            start_date = date.today()
            end_date = start_date + timedelta(days=tenure * 30)  # Approximate
            
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=final_rate,
                monthly_installment=final_installment,
                start_date=start_date,
                end_date=end_date
            )
            
            # Update customer's current debt
            customer.current_debt += loan_amount
            customer.save()
            
            logger.info(f"Loan {loan.loan_id} created for customer {customer_id}")
            
            return {
                "loan_id": loan.loan_id,
                "customer_id": customer_id,
                "loan_approved": True,
                "message": "Loan approved and created successfully",
                "monthly_installment": final_installment
            }
            
        except Customer.DoesNotExist:
            logger.error(f"Customer {customer_id} not found")
            return {
                "loan_id": None,
                "customer_id": customer_id,
                "loan_approved": False,
                "message": "Customer not found",
                "monthly_installment": 0
            }
        except Exception as e:
            logger.error(f"Error creating loan for customer {customer_id}: {str(e)}")
            return {
                "loan_id": None,
                "customer_id": customer_id,
                "loan_approved": False,
                "message": f"Error creating loan: {str(e)}",
                "monthly_installment": 0
            }

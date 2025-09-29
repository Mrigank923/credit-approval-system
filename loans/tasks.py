from celery import shared_task
from django.db import transaction
from .models import Customer, Loan
import pandas as pd
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)


@shared_task
def ingest_customer_data(file_path=None):
    """
    Celery task to ingest customer data from Excel file
    """
    try:
        if file_path is None:
            file_path = 'customer_data.xlsx'
        
        logger.info(f"Starting customer data ingestion from {file_path}")
        
        # Read Excel file
        df = pd.read_excel(file_path)
        
        customers_created = 0
        customers_updated = 0
        errors = 0
        
        with transaction.atomic():
            for index, row in df.iterrows():
                try:
                    # Check if customer already exists
                    customer, created = Customer.objects.get_or_create(
                        phone_number=row.get('Phone Number', ''),
                        defaults={
                            'first_name': row.get('First Name', ''),
                            'last_name': row.get('Last Name', ''),
                            'age': int(row.get('Age', 0)),
                            'monthly_salary': int(row.get('Monthly Salary', 0)),
                            'approved_limit': int(row.get('Approved Limit', 0)),
                            'current_debt': float(row.get('Current Debt', 0.0)),
                        }
                    )
                    
                    if created:
                        customers_created += 1
                        logger.debug(f"Created customer: {customer.customer_id}")
                    else:
                        # Update existing customer
                        customer.first_name = row.get('First Name', customer.first_name)
                        customer.last_name = row.get('Last Name', customer.last_name)
                        customer.age = int(row.get('Age', customer.age))
                        customer.monthly_salary = int(row.get('Monthly Salary', customer.monthly_salary))
                        customer.approved_limit = int(row.get('Approved Limit', customer.approved_limit))
                        customer.current_debt = float(row.get('Current Debt', customer.current_debt))
                        customer.save()
                        customers_updated += 1
                        logger.debug(f"Updated customer: {customer.customer_id}")
                        
                except Exception as e:
                    logger.error(f"Error processing customer row {index}: {str(e)}")
                    errors += 1
                    continue
        
        result = {
            'success': True,
            'customers_created': customers_created,
            'customers_updated': customers_updated,
            'errors': errors,
            'total_processed': len(df)
        }
        
        logger.info(f"Customer data ingestion completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error in customer data ingestion: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


@shared_task
def ingest_loan_data(file_path=None):
    """
    Celery task to ingest loan data from Excel file
    """
    try:
        if file_path is None:
            file_path = 'loan_data.xlsx'
        
        logger.info(f"Starting loan data ingestion from {file_path}")
        
        # Read Excel file
        df = pd.read_excel(file_path)
        
        loans_created = 0
        loans_updated = 0
        errors = 0
        
        with transaction.atomic():
            for index, row in df.iterrows():
                try:
                    # Get customer
                    customer_id = int(row.get('Customer ID', 0))
                    try:
                        customer = Customer.objects.get(customer_id=customer_id)
                    except Customer.DoesNotExist:
                        logger.error(f"Customer {customer_id} not found for loan row {index}")
                        errors += 1
                        continue
                    
                    # Parse dates
                    start_date = pd.to_datetime(row.get('Date of Approval', '')).date()
                    end_date = pd.to_datetime(row.get('End Date', '')).date()
                    
                    # Check if loan already exists
                    loan_id = row.get('Loan ID')
                    if loan_id:
                        loan, created = Loan.objects.get_or_create(
                            loan_id=int(loan_id),
                            defaults={
                                'customer': customer,
                                'loan_amount': float(row.get('Principal', 0)),
                                'tenure': int(row.get('Tenure', 0)),
                                'interest_rate': float(row.get('Interest Rate', 0)),
                                'monthly_installment': float(row.get('Monthly payment', 0)),
                                'emis_paid_on_time': int(row.get('EMIs paid on Time', 0)),
                                'start_date': start_date,
                                'end_date': end_date,
                            }
                        )
                    else:
                        # Create loan without specific loan_id
                        loan = Loan.objects.create(
                            customer=customer,
                            loan_amount=float(row.get('Principal', 0)),
                            tenure=int(row.get('Tenure', 0)),
                            interest_rate=float(row.get('Interest Rate', 0)),
                            monthly_installment=float(row.get('Monthly payment', 0)),
                            emis_paid_on_time=int(row.get('EMIs paid on Time', 0)),
                            start_date=start_date,
                            end_date=end_date,
                        )
                        created = True
                    
                    if created:
                        loans_created += 1
                        logger.debug(f"Created loan: {loan.loan_id}")
                    else:
                        # Update existing loan
                        loan.customer = customer
                        loan.loan_amount = float(row.get('Principal', loan.loan_amount))
                        loan.tenure = int(row.get('Tenure', loan.tenure))
                        loan.interest_rate = float(row.get('Interest Rate', loan.interest_rate))
                        loan.monthly_installment = float(row.get('Monthly payment', loan.monthly_installment))
                        loan.emis_paid_on_time = int(row.get('EMIs paid on Time', loan.emis_paid_on_time))
                        loan.start_date = start_date
                        loan.end_date = end_date
                        loan.save()
                        loans_updated += 1
                        logger.debug(f"Updated loan: {loan.loan_id}")
                        
                except Exception as e:
                    logger.error(f"Error processing loan row {index}: {str(e)}")
                    errors += 1
                    continue
        
        result = {
            'success': True,
            'loans_created': loans_created,
            'loans_updated': loans_updated,
            'errors': errors,
            'total_processed': len(df)
        }
        
        logger.info(f"Loan data ingestion completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error in loan data ingestion: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


@shared_task
def ingest_all_data():
    """
    Celery task to ingest both customer and loan data
    """
    logger.info("Starting ingestion of all data")
    
    # First ingest customer data
    customer_result = ingest_customer_data()
    
    # Then ingest loan data
    loan_result = ingest_loan_data()
    
    result = {
        'customer_ingestion': customer_result,
        'loan_ingestion': loan_result,
        'overall_success': customer_result.get('success', False) and loan_result.get('success', False)
    }
    
    logger.info(f"All data ingestion completed: {result}")
    return result

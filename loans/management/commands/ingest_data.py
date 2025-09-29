from django.core.management.base import BaseCommand
from loans.tasks import ingest_all_data, ingest_customer_data, ingest_loan_data
import os


class Command(BaseCommand):
    help = 'Ingest customer and loan data from Excel files'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--customer-file',
            type=str,
            default='customer_data.xlsx',
            help='Path to customer data Excel file'
        )
        parser.add_argument(
            '--loan-file',
            type=str,
            default='loan_data.xlsx',
            help='Path to loan data Excel file'
        )
        parser.add_argument(
            '--customers-only',
            action='store_true',
            help='Ingest only customer data'
        )
        parser.add_argument(
            '--loans-only',
            action='store_true',
            help='Ingest only loan data'
        )
        parser.add_argument(
            '--async',
            action='store_true',
            help='Run ingestion as background Celery tasks'
        )
    
    def handle(self, *args, **options):
        customer_file = options['customer_file']
        loan_file = options['loan_file']
        
        # Check if files exist
        if not options['loans_only'] and not os.path.exists(customer_file):
            self.stdout.write(
                self.style.ERROR(f'Customer file not found: {customer_file}')
            )
            return
        
        if not options['customers_only'] and not os.path.exists(loan_file):
            self.stdout.write(
                self.style.ERROR(f'Loan file not found: {loan_file}')
            )
            return
        
        if options['async']:
            # Run as Celery tasks
            self.stdout.write('Starting background data ingestion...')
            
            if options['customers_only']:
                task = ingest_customer_data.delay(customer_file)
                self.stdout.write(f'Customer data ingestion task started: {task.id}')
            elif options['loans_only']:
                task = ingest_loan_data.delay(loan_file)
                self.stdout.write(f'Loan data ingestion task started: {task.id}')
            else:
                task = ingest_all_data.delay()
                self.stdout.write(f'All data ingestion task started: {task.id}')
        
        else:
            # Run synchronously
            if options['customers_only']:
                self.stdout.write('Ingesting customer data...')
                result = ingest_customer_data(customer_file)
                self._print_result(result, 'Customer')
            
            elif options['loans_only']:
                self.stdout.write('Ingesting loan data...')
                result = ingest_loan_data(loan_file)
                self._print_result(result, 'Loan')
            
            else:
                self.stdout.write('Ingesting all data...')
                
                # Customer data first
                self.stdout.write('1. Ingesting customer data...')
                customer_result = ingest_customer_data(customer_file)
                self._print_result(customer_result, 'Customer')
                
                # Then loan data
                self.stdout.write('2. Ingesting loan data...')
                loan_result = ingest_loan_data(loan_file)
                self._print_result(loan_result, 'Loan')
                
                if customer_result.get('success') and loan_result.get('success'):
                    self.stdout.write(
                        self.style.SUCCESS('All data ingestion completed successfully!')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('Data ingestion completed with some issues.')
                    )
    
    def _print_result(self, result, data_type):
        """Print ingestion results"""
        if result.get('success'):
            created_key = f"{data_type.lower()}s_created"
            updated_key = f"{data_type.lower()}s_updated"
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'{data_type} data ingestion successful:\n'
                    f'  - Created: {result.get(created_key, 0)}\n'
                    f'  - Updated: {result.get(updated_key, 0)}\n'
                    f'  - Errors: {result.get("errors", 0)}\n'
                    f'  - Total processed: {result.get("total_processed", 0)}'
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR(
                    f'{data_type} data ingestion failed: {result.get("error", "Unknown error")}'
                )
            )
